import json, os, datetime as D
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch

BLUE = colors.HexColor('#0D3B85'); RED = colors.HexColor('#C8102E'); AMBER = colors.HexColor('#B7791F')
GREEN = colors.HexColor('#2F7D32'); LIGHT = colors.HexColor('#EEF2F8'); GRID = colors.HexColor('#C9D1DE')

R = json.load(open('reviews_q4.json'))
M = json.load(open('monthly_ratings.json'))
pub = [x for x in R if x['site'] != 'Feedback']
wk = lambda d: (D.date.fromisoformat(d) - D.timedelta(days=D.date.fromisoformat(d).weekday())).isoformat()
avg = lambda g: round(sum(x['stars'] for x in g) / len(g), 2) if g else None
latest = max(x['date'] for x in pub)
cur_w = wk(latest)
weeks = sorted({wk(x['date']) for x in pub})
full = [w for w in weeks if w != cur_w]
LW, PW = full[-1], full[-2]
fw = lambda w: D.date.fromisoformat(w).strftime('%b %-d')

at = {}
for m in M:
    if m['store'] not in at or m['month'] > at[m['store']]['month']: at[m['store']] = m

JOSE = {'#496', '#580', '#2010', '#3129', '#3281', '#3616', '#3929'}
sup = lambda s: 'Jose' if s in JOSE else 'Maria'
stores = []
for s in at:
    g = [x for x in pub if x['store'] == s]
    lw = [x for x in g if wk(x['date']) == LW]
    q, l = avg(g), avg(lw)
    ul = sum(x['stars'] <= 3 and x['replied'] == 'No' for x in g)
    ua = sum(x['replied'] == 'No' for x in g)
    st = 'ACTION' if (q is not None and q < 4) or (l is not None and l < 4) or ul > 0 else ('REPLY' if ua else 'OK')
    stores.append(dict(store=s, q=q, n=len(g), l=l, low=sum(x['stars'] <= 2 for x in g), ul=ul, ua=ua, at=at[s]['all_time_avg'], st=st))
order = {'ACTION': 0, 'REPLY': 1, 'OK': 2}
stores.sort(key=lambda r: (order[r['st']], r['q'] or 9))

ss = getSampleStyleSheet()
H1 = ParagraphStyle('h1', parent=ss['Title'], rightIndent=1.2 * inch, fontName='Helvetica-Bold', fontSize=20, textColor=BLUE, alignment=0, spaceAfter=2)
SUB = ParagraphStyle('sub', parent=ss['Normal'], rightIndent=1.2 * inch, fontSize=9.5, textColor=colors.HexColor('#555555'), spaceAfter=26)
H2 = ParagraphStyle('h2', parent=ss['Heading2'], fontName='Helvetica-Bold', fontSize=13, textColor=BLUE, spaceBefore=10, spaceAfter=6)
H3 = ParagraphStyle('h3', parent=ss['Heading3'], fontName='Helvetica-Bold', fontSize=11, textColor=colors.black, spaceBefore=6, spaceAfter=3)
B = ParagraphStyle('b', parent=ss['Normal'], fontSize=9.5, leading=12.5)
SM = ParagraphStyle('sm', parent=B, fontSize=8, leading=10)
SMW = ParagraphStyle('smw', parent=SM, textColor=colors.white, fontName='Helvetica-Bold')
BUL = ParagraphStyle('bul', parent=B, leftIndent=12, bulletIndent=2)

def tbl(data, widths, head=BLUE, zebra=True, extra=()):
    t = Table(data, colWidths=widths, repeatRows=1)
    sty = [('BACKGROUND', (0, 0), (-1, 0), head), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
           ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'), ('FONTSIZE', (0, 0), (-1, -1), 8.5),
           ('GRID', (0, 0), (-1, -1), 0.4, GRID), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
           ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3)]
    if zebra:
        for i in range(1, len(data)):
            if i % 2 == 0: sty.append(('BACKGROUND', (0, i), (-1, i), LIGHT))
    t.setStyle(TableStyle(sty + list(extra)))
    return t

BADGE = os.environ.get('BADGE', 'badge.jpg'); SMILE = os.environ.get('SMILE', 'smile.png')
def footer(c, doc):
    c.saveState()
    W, H = letter
    if doc.page == 1:
        if os.path.exists(BADGE): c.drawImage(BADGE, W - 0.6 * inch - 1.05 * inch, H - 0.45 * inch - 1.05 * inch, 1.05 * inch, 1.05 * inch, mask='auto')
    else:
        if os.path.exists(BADGE): c.drawImage(BADGE, W - 0.6 * inch - 0.55 * inch, H - 0.35 * inch - 0.55 * inch, 0.55 * inch, 0.55 * inch, mask='auto')
    c.setStrokeColor(BLUE); c.setLineWidth(1.2); c.line(0.6 * inch, 0.58 * inch, W - 0.6 * inch, 0.58 * inch)
    if os.path.exists(SMILE): c.drawImage(SMILE, W / 2 - 0.25 * inch, 0.62 * inch, 0.5 * inch, 0.2 * inch, mask='auto')
    c.setFont('Helvetica', 7.5); c.setFillColor(colors.HexColor('#777777'))
    c.drawString(0.6 * inch, 0.4 * inch, 'Internal — KMG IHOP | Google Reviews Follow-Up | Source: STARS (Merchant Centric)')
    c.drawRightString(W - 0.6 * inch, 0.4 * inch, f'Page {doc.page}')
    c.restoreState()


# ---- simple, directive layout (v2) ----
PLANS = json.load(open(os.environ.get('PLANS', 'plans.json')))
story = []
story += [Paragraph('Google Reviews — GM Follow-Up', H1),
          Paragraph(f'Week of {fw(LW)} – {(D.date.fromisoformat(LW) + D.timedelta(days=6)).strftime("%b %-d")} | Q4 to date: Sep 28 – {D.date.fromisoformat(latest).strftime("%b %-d, %Y")} | {len(stores)} stores | Source: STARS (Google + Yelp)', SUB)]
lw_g = [x for x in pub if wk(x['date']) == LW]; pw_g = [x for x in pub if wk(x['date']) == PW]
ul_all = sum(x['stars'] <= 3 and x['replied'] == 'No' for x in pub)
kp = [[Paragraph(t, SMW) for t in ['Q4 avg', f'Last week ({fw(LW)})', 'Stores needing action', 'Unanswered 1–3 star']],
      [Paragraph(f'<b>{v}</b>', ParagraphStyle('kv', parent=B, fontSize=18, leading=22, textColor=BLUE)) for v in
       [f'{avg(pub):.2f}', f'{avg(lw_g):.2f}', sum(r["st"] == "ACTION" for r in stores), ul_all]],
      [Paragraph(t, SM) for t in [f'{len(pub)} reviews', f'{avg(lw_g)-avg(pw_g):+.2f} vs prior week', 'see training plans', 'Target: 0']]]
story.append(tbl(kp, [1.7 * inch] * 4, zebra=False, extra=[('BACKGROUND', (0, 1), (-1, -1), LIGHT)]))

story.append(Paragraph('Bottom line', H2))
for t in json.load(open(os.environ.get('BOTTOM_LINE', 'bottom_line.json'))):
    story.append(Paragraph(t, BUL, bulletText='•'))

story.append(Paragraph('Store scorecard', H2))
sd = [['Store', 'Area', 'Status', 'Q4 avg', 'Last wk', 'Unanswered']]
ex = []
for i, r in enumerate(stores, 1):
    sd.append([r['store'], sup(r['store']), r['st'] if r['st'] != 'REPLY' else 'OK', f"{r['q']:.2f}", f"{r['l']:.2f}" if r['l'] is not None else '—', r['ul']])
    ex += [('TEXTCOLOR', (2, i), (2, i), RED if r['st'] == 'ACTION' else GREEN), ('FONTNAME', (2, i), (2, i), 'Helvetica-Bold')]
    if r['q'] < 4: ex.append(('TEXTCOLOR', (3, i), (3, i), RED))
    if r['l'] is not None and r['l'] < 4: ex.append(('TEXTCOLOR', (4, i), (4, i), RED))
    if r['ul']: ex.append(('TEXTCOLOR', (5, i), (5, i), RED))
story.append(tbl(sd, [0.9 * inch, 0.9 * inch, 1.0 * inch, 0.9 * inch, 0.9 * inch, 1.0 * inch], extra=ex))
story.append(Paragraph('ACTION = Q4 or last-week avg under 4.0, or any unanswered 1–3 star review.', SM))

for p in PLANS:
    story.append(PageBreak())
    story.append(Paragraph(f'{p["store"]} — training plan', H2))
    srow = [r for r in stores if r['store'] == p['store']]
    if srow:
        r = srow[0]
        story.append(Paragraph(f"Q4 avg {r['q']:.2f} · last week {r['l']:.2f}" if r['l'] is not None else f"Q4 avg {r['q']:.2f} · no reviews last week", SM))
    col = RED if p['level'] == 'red' else AMBER
    rows = [['#', 'Train / fix', 'Who trains', 'By']] + [[str(i), Paragraph(a[0], SM), Paragraph(a[1], SM), Paragraph(a[2], SM)] for i, a in enumerate(p['do'], 1)]
    story.append(KeepTogether([
        Paragraph(f'<font color="{col.hexval().replace("0x", "#")}">■</font> {p["store"]} — {p["why"]}', H3),
        Paragraph(f'<b>Root problem:</b> {p["root"]}', SM), Spacer(1, 3),
        tbl(rows, [0.3 * inch, 4.6 * inch, 1.2 * inch, 1.1 * inch], head=col),
        Paragraph(f'<b>GM verifies:</b> {p["verify"]}', SM),
        Paragraph(f'<b>Done when:</b> {p["done_when"]}', SM), Spacer(1, 6)]))
    cut14 = (D.date.fromisoformat(latest) - D.timedelta(days=14)).isoformat()
    mine = sorted([x for x in R if x['store'] == p['store'] and x['stars'] <= 3 and x['date'] >= cut14 and x['comment']], key=lambda x: x['date'], reverse=True)
    if mine:
        story.append(Paragraph('Complaints behind this plan — last 14 days', H3))
        story.append(tbl([['Date', 'Stars', 'Source', 'Guest said']] + [[D.date.fromisoformat(x['date']).strftime('%b %-d'), x['stars'], x['site'] if x['site'] != 'Feedback' else 'Survey', Paragraph(x['comment'][:140], SM)] for x in mine], [w * inch for w in [0.6, 0.5, 0.7, 5.4]]))
    story.append(Paragraph('Track status and the GM verification note on the Follow-up tab: ihop-stores-evalautions.web.app/google-reviews.html', SM))
story.append(Spacer(1, 10))
ok = [r['store'] for r in stores if r['st'] != 'ACTION' and r['store'] not in [p['store'] for p in PLANS]]
if ok: story.append(Paragraph(f'<b>On track:</b> {", ".join(ok)}. Keep the current standards.', B))

story.append(Spacer(1, 10))
story.append(Paragraph('Standards', H3))
for t in ['Every complaint is traced to a shift and a position.', 'Retrain within 48 hours; the GM verifies on the floor.', 'Any store under 4.0 for a full week sends its training plan by Monday.']:
    story.append(Paragraph(t, BUL, bulletText='•'))
story.append(Spacer(1, 12))
story.append(Paragraph('Atentamente y respetuosamente,<br/><b>Jose Monterrosa | Area Supervisor</b>', B))

OUT = os.environ.get('OUT', f'Google_Reviews_FollowUp_week_of_{LW}.pdf')
doc = SimpleDocTemplate(OUT, pagesize=letter, leftMargin=0.6 * inch, rightMargin=0.6 * inch, topMargin=0.6 * inch, bottomMargin=0.8 * inch,
                        title='Google Reviews — GM Follow-Up (Q4 2026)', author='Jose Monterrosa')
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(OUT)
