#!/usr/bin/env python3
"""Regenerate reopen-forms.js from forms/*.pdf and validate the Reopen data files.

Run from the repo root:  python3 reopen-tools/build_forms.py
- Reads every PDF in forms/, base64-encodes it into window.__FORMS with keys "forms/<name>".
- Validates reopen-data.js parses as JSON after the window.REPORTS = assignment.
- Fails loudly if a PDF is not a real PDF or the data does not parse.
"""
import base64
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORMS_DIR = os.path.join(ROOT, "forms")
FORMS_JS = os.path.join(ROOT, "reopen-forms.js")
DATA_JS = os.path.join(ROOT, "reopen-data.js")


def main() -> int:
    if not os.path.isdir(FORMS_DIR):
        print(f"ERROR: {FORMS_DIR} not found — run from the repo root.")
        return 1

    forms = {}
    for name in sorted(os.listdir(FORMS_DIR)):
        if not name.lower().endswith(".pdf"):
            continue
        path = os.path.join(FORMS_DIR, name)
        with open(path, "rb") as fh:
            raw = fh.read()
        if not raw.startswith(b"%PDF-"):
            print(f"ERROR: {name} is not a PDF (missing %PDF- header).")
            return 1
        forms[f"forms/{name}"] = base64.b64encode(raw).decode("ascii")

    with open(FORMS_JS, "w", encoding="utf-8") as fh:
        fh.write("window.__FORMS = ")
        json.dump(forms, fh)
        fh.write(";\n")
    print(f"reopen-forms.js regenerated: {len(forms)} PDFs, {os.path.getsize(FORMS_JS)} bytes")

    with open(DATA_JS, encoding="utf-8") as fh:
        data = fh.read()
    m = re.search(r"window\.REPORTS\s*=\s*(\[.*\]);?\s*$", data, re.S)
    if not m:
        print("ERROR: window.REPORTS assignment not found in reopen-data.js")
        return 1
    reports = json.loads(m.group(1))
    print(f"reopen-data.js OK: {len(reports)} weeks, newest = {reports[0].get('label')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
