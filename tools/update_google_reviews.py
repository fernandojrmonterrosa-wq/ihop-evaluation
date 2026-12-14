#!/usr/bin/env python3
"""Refresh the data embedded in google-reviews.html.

The page reads everything from one inline line:
    <script>window.__DASH_DATA__ = {"reviews_q4": [...], "monthly_ratings": [...], "reports": [...]};</script>
This script swaps in new data from the weekly STARS run and updates the
"data as of" footer. It changes nothing else in the page.

Usage (from the repo root):
    python3 tools/update_google_reviews.py \
        --reviews reviews_q4.json --ratings monthly_ratings.json \
        [--report-json '{"week": "2026-12-07", "label": "...", "prepared": "2026-12-14", "url": "...", "doc": "..."}'] \
        --as-of 2026-12-14

Push the result to main: the GitHub Action deploys it to Firebase Hosting.
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

PAGE = Path(__file__).resolve().parent.parent / "google-reviews.html"
DATA_RE = re.compile(r"^<script>window\.__DASH_DATA__ = (.*);</script>$")
FOOTER_RE = re.compile(r"(?:This file is a saved copy: )?[Dd]ata as of the [A-Z][a-z]{2} \d{1,2}, \d{4} STARS refresh(, exported [A-Z][a-z]{2} \d{1,2}, \d{4})?")
DOC_URL = re.compile(r"^https://docs\.google\.com/document/d/[A-Za-z0-9_-]+/(export\?format=pdf|edit)$")
REVIEW_KEYS = {"store", "stars", "site", "date", "replied", "comment"}
RATING_KEYS = {"store", "month", "reviews", "monthly_avg", "all_time_avg", "all_time_reviews"}


def fail(msg):
    sys.exit("ERROR: " + msg)


def load_list(path, keys, name):
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        fail(f"{name}: expected a non-empty JSON array")
    for i, r in enumerate(rows):
        missing = keys - set(r)
        if missing:
            fail(f"{name} row {i}: missing {sorted(missing)}")
        if not re.fullmatch(r"#\d{3,4}", str(r["store"])):
            fail(f"{name} row {i}: bad store {r['store']!r} (use '#496', no leading zero)")
    return [{k: r[k] for k in r if k in keys} for r in rows]


def fmt(d):
    return d.strftime("%b ") + str(d.day) + d.strftime(", %Y")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reviews", required=True)
    ap.add_argument("--ratings", required=True)
    ap.add_argument("--report-json", help="one new PDF entry; replaces any entry with the same week")
    ap.add_argument("--as-of", required=True, help="date of the STARS pull, YYYY-MM-DD")
    ap.add_argument("--plans", help="plans.json from the weekly follow-up; adds its training actions to the tracker")
    ap.add_argument("--week", help="Monday (YYYY-MM-DD) of the week the plans are for; required with --plans")
    a = ap.parse_args()

    as_of = dt.date.fromisoformat(a.as_of)
    reviews = load_list(a.reviews, REVIEW_KEYS, "reviews")
    for i, r in enumerate(reviews):
        dt.date.fromisoformat(r["date"])
        if int(r["stars"]) not in range(1, 6):
            fail(f"reviews row {i}: bad stars {r['stars']!r}")
    ratings = load_list(a.ratings, RATING_KEYS, "ratings")

    lines = PAGE.read_text(encoding="utf-8").split("\n")
    idx = [i for i, l in enumerate(lines) if DATA_RE.match(l)]
    if len(idx) != 1:
        fail(f"expected one __DASH_DATA__ line in {PAGE.name}, found {len(idx)}")
    data = json.loads(DATA_RE.match(lines[idx[0]]).group(1))
    old_n = len(data.get("reviews_q4", []))

    reports = data.get("reports", [])
    if a.report_json:
        rep = json.loads(a.report_json)
        for k in ("week", "label", "prepared", "url", "doc"):
            if not rep.get(k):
                fail(f"report: missing {k}")
        if not (DOC_URL.match(rep["url"]) and DOC_URL.match(rep["doc"])):
            fail("report: url/doc must be Google Docs export/edit links")
        reports = [r for r in reports if r.get("week") != rep["week"]] + [rep]
        reports.sort(key=lambda r: r["week"])

    actions = data.get("actions", [])
    if a.plans:
        if not a.week:
            fail("--week is required with --plans")
        dt.date.fromisoformat(a.week)
        plans = json.loads(Path(a.plans).read_text(encoding="utf-8"))
        new = []
        for p in plans:
            for k in ("store", "level", "why", "root", "do", "verify", "done_when"):
                if k not in p:
                    fail(f"plans: {p.get('store', '?')} missing {k}")
            for i, row in enumerate(p["do"], 1):
                if len(row) != 3:
                    fail(f"plans: {p['store']} action {i} must be [task, who, by]")
                new.append({"id": f"{a.week}_{p['store'].lstrip('#')}_{i}", "week": a.week, "store": p["store"],
                            "level": p["level"], "why": p["why"], "root": p["root"], "task": row[0], "who": row[1],
                            "by": row[2], "verify": p["verify"], "done_when": p["done_when"]})
        actions = [x for x in actions if x.get("week") != a.week] + new

    data = {"reviews_q4": reviews, "monthly_ratings": ratings, "reports": reports, "actions": actions}
    lines[idx[0]] = "<script>window.__DASH_DATA__ = " + json.dumps(data, ensure_ascii=False) + ";</script>"
    html = "\n".join(lines)

    new_footer = f"Data as of the {fmt(as_of)} STARS refresh"
    html, n = FOOTER_RE.subn(new_footer, html)
    if n != 1:
        fail(f"footer 'data as of' text: expected 1 match, found {n}")

    PAGE.write_text(html, encoding="utf-8")
    latest = max(r["date"] for r in reviews)
    print(f"OK: reviews {old_n} -> {len(reviews)} (latest {latest}), ratings {len(ratings)}, reports {len(reports)}, actions {len(actions)}, as of {as_of}")


if __name__ == "__main__":
    main()
