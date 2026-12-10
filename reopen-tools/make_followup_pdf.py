#!/usr/bin/env python3
"""Generator for Reopen follow-up PDFs — matches the live forms/ format exactly.

Usage:
  python3 reopen-tools/make_followup_pdf.py spec.json forms/IHOP_3129_Wednesday_Dec9_Follow-up.pdf

spec.json:
{
  "store": "3129",
  "day_label": "Wed Dec 9",
  "week_label": "Q4 Week 11",
  "due": "end of day Friday, December 11, 2026",
  "checks": [
    {
      "kind": "Discount over $20",          // or "Reopen" / "Void"
      "check": "343671308",
      "amount_line": "$45.21 off",
      "risk": "High",
      "when": "Wed Dec 9 09:37",
      "detail_lines": ["Discount: Coupon Open", "Used by: Fernando Haro · Approved by: Fernando Haro",
                       "Items: Catering order: chicken strips, OJ/apple juice gallons, ham, sausage, fruit bowl, boxed coffee"],
      "finding": "Coupon Open $45.21 on a catering order, keyed and approved by Fernando Haro himself.",
      "questions": ["Was this an ezCater order adjusted to the \\"Caterer Total Due\\"? Send the ezCater print."]
    }
  ]
}

Live layout (do not change — GMs and the website rely on it):
- Letter page, x margin 50pt, content width 512pt. Header on every page.
- Each check = 2 pages. Page A: heading, when, detail lines, finding, questions,
  then "Explanation (write as much as you need)" with a large multiline box filling
  the rest of the page. Page B: heading + "(continued)", "Documentation (what you
  have on file)" box (190pt), "Corrective action" box (190pt),
  "Answered by (name, position)" single-line field (280x20).
- Fields per check: c{n}_explanation, c{n}_documentation, c{n}_corrective, c{n}_answered_by.
- Last check's page B adds "GM sign-off" with fields gm_gm, gm_signature, gm_date,
  then "Atentamente y respetuosamente, / Jose Monterrosa | Area Supervisor".
Requires: reportlab (pip install reportlab).
"""
import json
import sys

from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

W, H = LETTER  # 612 x 792
X = 50
WIDTH = 512
LINE = 13


def wrap(text, font, size, width, c):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if c.stringWidth(trial, font, size) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def header(c, spec, first_page=False):
    y = H - 50
    c.setFont("Helvetica-Bold", 16)
    c.drawString(X, y, f"IHOP #{spec['store']}")
    y -= 20
    c.setFont("Helvetica", 11)
    c.drawString(X, y, f"{spec['day_label']} follow-up: explanation form · {spec['week_label']}")
    y -= 16
    if first_page:
        c.setFont("Helvetica", 9.5)
        c.drawString(X, y, f"Please answer every box below for each check. Due: {spec['due']}.")
        y -= 16
    return y


def field(c, name, x, y, w, h, multiline=True):
    c.acroForm.textfield(
        name=name, x=x, y=y, width=w, height=h,
        fontName="Helvetica", fontSize=10, borderWidth=0.7,
        fieldFlags="multiline" if multiline else "",
    )


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 1
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]
    c = canvas.Canvas(out, pagesize=LETTER)
    checks = spec["checks"]

    for i, chk in enumerate(checks, start=1):
        # ---- Page A ----
        y = header(c, spec, first_page=(i == 1))
        y -= 8
        c.setFont("Helvetica-Bold", 11)
        c.drawString(X, y, f"{i}. {chk['kind']} · Check {chk['check']} · {chk['amount_line']} Risk: {chk['risk']}")
        y -= LINE + 2
        c.setFont("Helvetica", 9.5)
        c.drawString(X, y, chk["when"])
        y -= LINE
        for line in chk.get("detail_lines", []):
            for ln in wrap(line, "Helvetica", 9.5, WIDTH, c):
                c.drawString(X, y, ln)
                y -= LINE
        for ln in wrap(f"Finding: {chk['finding']}", "Helvetica", 9.5, WIDTH, c):
            c.drawString(X, y, ln)
            y -= LINE
        if chk.get("questions"):
            c.drawString(X, y, "Questions:")
            y -= LINE
            for q in chk["questions"]:
                for ln in wrap(f"- {q}", "Helvetica", 9.5, WIDTH - 10, c):
                    c.drawString(X + 10, y, ln)
                    y -= LINE
        y -= 6
        c.setFont("Helvetica-Bold", 9.5)
        c.drawString(X, y, "Explanation (write as much as you need)")
        box_top = y - 6
        field(c, f"c{i}_explanation", X, 40, WIDTH, box_top - 40)
        c.showPage()

        # ---- Page B ----
        y = header(c, spec)
        y -= 8
        c.setFont("Helvetica-Bold", 11)
        c.drawString(X, y, f"{i}. {chk['kind']} · Check {chk['check']} · {chk['amount_line']} (continued)")
        y -= 26
        c.setFont("Helvetica-Bold", 9.5)
        c.drawString(X, y, "Documentation (what you have on file)")
        field(c, f"c{i}_documentation", X, 478, WIDTH, 190)
        c.drawString(X, 462, "Corrective action")
        field(c, f"c{i}_corrective", X, 266, WIDTH, 190)
        c.drawString(X, 250, "Answered by (name, position)")
        field(c, f"c{i}_answered_by", X, 224, 280, 20, multiline=False)

        if i == len(checks):
            c.setFont("Helvetica-Bold", 11)
            c.drawString(X, 205, "GM sign-off")
            c.setFont("Helvetica", 9.5)
            c.drawString(X, 188, "GM name")
            c.drawString(265, 188, "Signature")
            c.drawString(460, 188, "Date")
            field(c, "gm_gm", 50, 160, 200, 22, multiline=False)
            field(c, "gm_signature", 265, 160, 180, 22, multiline=False)
            field(c, "gm_date", 460, 160, 102, 22, multiline=False)
            c.drawString(X, 135, "Atentamente y respetuosamente,")
            c.drawString(X, 121, "Jose Monterrosa | Area Supervisor")
        c.showPage()

    c.save()
    print(f"Wrote {out}: {len(checks)} check(s), {2 * len(checks)} pages.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
