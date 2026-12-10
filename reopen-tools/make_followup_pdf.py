#!/usr/bin/env python3
"""Reference generator for Reopen follow-up PDFs (matches the live forms/ format).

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
      "questions": ["Was this an ezCater order adjusted to the \"Caterer Total Due\"? Send the ezCater print."]
    }
  ]
}

Each check gets four fillable text fields: c{n}_explanation, c{n}_documentation,
c{n}_corrective, c{n}_answered_by. Keep this layout — the website and GMs rely on it.
Requires: reportlab (pip install reportlab).
"""
import json
import sys

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

W, H = LETTER
LEFT = 0.75 * inch
RIGHT = W - 0.75 * inch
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


def draw_field(c, name, x, y_top, w, h, label):
    c.setFont("Helvetica-Bold", 9)
    c.drawString(x, y_top, label)
    c.acroForm.textfield(
        name=name, x=x, y=y_top - h - 4, width=w, height=h,
        fontName="Helvetica", fontSize=9, borderWidth=0.7,
        fieldFlags="multiline",
    )
    return y_top - h - 14


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 1
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]
    c = canvas.Canvas(out, pagesize=LETTER)
    width = RIGHT - LEFT

    def new_page(first=False):
        y = H - 0.75 * inch
        c.setFont("Helvetica-Bold", 16)
        c.drawString(LEFT, y, f"IHOP #{spec['store']}")
        y -= 20
        c.setFont("Helvetica", 11)
        c.drawString(LEFT, y, f"{spec['day_label']} follow-up: explanation form · {spec['week_label']}")
        y -= 16
        c.setFont("Helvetica", 9.5)
        c.drawString(LEFT, y, f"Please answer every box below for each check. Due: {spec['due']}.")
        return y - 22

    y = new_page(first=True)
    for i, chk in enumerate(spec["checks"], start=1):
        block_h = 150 + 14 * len(chk.get("questions", []))
        if y - block_h < 0.9 * inch:
            c.showPage()
            y = new_page()
        c.setFont("Helvetica-Bold", 11)
        c.drawString(LEFT, y, f"{i}. {chk['kind']} · Check {chk['check']} · {chk['amount_line']} · Risk: {chk['risk']}")
        y -= LINE + 2
        c.setFont("Helvetica", 9.5)
        c.drawString(LEFT, y, chk["when"])
        y -= LINE
        for line in chk.get("detail_lines", []):
            for ln in wrap(line, "Helvetica", 9.5, width, c):
                c.drawString(LEFT, y, ln)
                y -= LINE
        for ln in wrap(f"Finding: {chk['finding']}", "Helvetica", 9.5, width, c):
            c.drawString(LEFT, y, ln)
            y -= LINE
        if chk.get("questions"):
            c.drawString(LEFT, y, "Questions:")
            y -= LINE
            for q in chk["questions"]:
                for ln in wrap(f"- {q}", "Helvetica", 9.5, width - 10, c):
                    c.drawString(LEFT + 10, y, ln)
                    y -= LINE
        y -= 4
        for suffix, label in [
            ("explanation", "Explanation (what happened):"),
            ("documentation", "Documentation attached (receipt / ID / approval):"),
            ("corrective", "Corrective action taken:"),
            ("answered_by", "Answered by (name / title / date):"),
        ]:
            h = 34 if suffix != "answered_by" else 16
            y = draw_field(c, f"c{i}_{suffix}", LEFT, y, width, h, label)
        y -= 10
    c.save()
    print(f"Wrote {out} with {len(spec['checks'])} check block(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
