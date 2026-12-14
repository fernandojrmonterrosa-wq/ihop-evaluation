import json, os, datetime as D, html
R = json.load(open('reviews_q4.json')); M = json.load(open('monthly_ratings.json'))
PL = json.load(open('plans.json')); BL = json.load(open('bottom_line.json'))
pub = [x for x in R if x['site'] != 'Feedback']
wk = lambda d: (D.date.fromisoformat(d) - D.timedelta(days=D.date.fromisoformat(d).weekday())).isoformat()
avg = lambda g: round(sum(x['stars'] for x in g)/len(g), 2) if g else None
latest = max(x['date'] for x in pub); cur = wk(latest)
weeks = sorted({wk(x['date']) for x in pub}); full = [w for w in weeks if w != cur]; LW, PW = full[-1], full[-2]
fw = lambda w: D.date.fromisoformat(w).strftime('%b %-d')
at = {}
for m in M:
    if m['store'] not in at or m['month'] > at[m['store']]['month']: at[m['store']] = m
S = []
for s in at:
    g = [x for x in pub if x['store'] == s]; l = avg([x for x in g if wk(x['date']) == LW]); q = avg(g)
    ul = sum(x['stars'] <= 3 and x['replied'] == 'No' for x in g); ua = sum(x['replied'] == 'No' for x in g)
    st = 'ACTION' if (q and q < 4) or (l and l < 4) or ul else ('REPLY' if ua else 'OK')
    S.append((s, st, q, len(g), l, sum(x['stars'] <= 2 for x in g), ul, at[s]['all_time_avg']))
S.sort(key=lambda r: ({'ACTION':0,'REPLY':1,'OK':2}[r[1]], r[2] or 9))
JOSE = {'#496', '#580', '#2010', '#3129', '#3281', '#3616', '#3929'}
sup = lambda s: 'Jose' if s in JOSE else 'Maria'
B, RD, AM, GR = '#0D3B85', '#C8102E', '#B7791F', '#2F7D32'
th = lambda cols: '<tr>' + ''.join(f'<th style="background:#0D3B85;color:#fff">{c}</th>' for c in cols) + '</tr>'
td = lambda v, c='#000': f'<td>{v}</td>' if c == '#000' else f'<td style="color:{c}">{v}</td>'
T = lambda rows: '<table border="1" cellpadding="4" style="border-collapse:collapse;width:100%">' + rows + '</table>'
import base64
def img(path, mime, w):
    return f'<img src="data:{mime};base64,{base64.b64encode(open(path,"rb").read()).decode()}" width="{w}">' if os.path.exists(path) else ''
# ---- simple, directive layout (v2) ----
o = [f'<table style="width:100%;border:none"><tr><td style="border:none"><h1 style="color:{B}">Google Reviews — GM Follow-Up</h1>' + img('smile.png', 'image/png', 60) + f'</td><td style="border:none;text-align:right">' + img('badge.jpg', 'image/jpeg', 110) + '</td></tr></table>',
     f'<p style="color:#555">Week of {fw(LW)} – {(D.date.fromisoformat(LW) + D.timedelta(days=6)).strftime("%b %-d")} | Q4 to date: Sep 28 – {D.date.fromisoformat(latest).strftime("%b %-d, %Y")} | {len(S)} stores | Source: STARS (Google + Yelp)</p>']
lw = [x for x in pub if wk(x['date']) == LW]; pw = [x for x in pub if wk(x['date']) == PW]
ul = sum(x['stars'] <= 3 and x['replied'] == 'No' for x in pub)
o.append(T(th(['Q4 avg', f'Last week ({fw(LW)})', 'Stores needing action', 'Unanswered 1–3 star']) + '<tr>' +
  ''.join(td(f'<b style="font-size:16pt;color:{B}">{v}</b><br>{s}') for v, s in [(f'{avg(pub):.2f}', f'{len(pub)} reviews'), (f'{avg(lw):.2f}', f'{avg(lw)-avg(pw):+.2f} vs prior week'), (sum(r[1]=="ACTION" for r in S), 'see training plans'), (ul, 'Target: 0')]) + '</tr>'))
o.append(f'<h2 style="color:{B}">Bottom line</h2><ul>' + ''.join(f'<li>{t}</li>' for t in BL) + '</ul>')
o.append(f'<h2 style="color:{B}">Store scorecard</h2>')
o.append(T(th(['Store', 'Area', 'Status', 'Q4 avg', 'Last wk', 'Unanswered']) + ''.join('<tr>' + td(s) + td(sup(s)) + td(f'<b>{st if st != "REPLY" else "OK"}</b>', RD if st == 'ACTION' else GR) + td(f'{q:.2f}', RD if q < 4 else '#000') + td(f'{l:.2f}' if l is not None else '—', RD if l is not None and l < 4 else '#000') + td(u, RD if u else '#000') + '</tr>' for s, st, q, n, l, lo, u, a in S)))
o.append('<p style="font-size:8pt">ACTION = Q4 or last-week avg under 4.0, or any unanswered 1–3 star review.</p>')
for p in PL:
    c = RD if p['level'] == 'red' else AM
    o.append(f'<h2 style="color:{B};page-break-before:always">{html.escape(p["store"])} — training plan</h2>')
    o.append(f'<h3><span style="color:{c}">■</span> {html.escape(p["store"])} — {html.escape(p["why"])}</h3>')
    o.append(f'<p><b>Root problem:</b> {html.escape(p["root"])}</p>')
    o.append(T(th(['#', 'Train / fix', 'Who trains', 'By']) + ''.join(f'<tr>{td(i)}{td(html.escape(a[0]))}{td(html.escape(a[1]))}{td(html.escape(a[2]))}</tr>' for i, a in enumerate(p['do'], 1))))
    o.append(f'<p><b>GM verifies:</b> {html.escape(p["verify"])}<br><b>Done when:</b> {html.escape(p["done_when"])}</p>')
    c14 = (D.date.fromisoformat(latest) - D.timedelta(days=14)).isoformat()
    mine = sorted([x for x in R if x['store'] == p['store'] and x['stars'] <= 3 and x['date'] >= c14 and x['comment']], key=lambda x: x['date'], reverse=True)
    if mine:
        o.append('<h3>Complaints behind this plan — last 14 days</h3>' + T(th(['Date', 'Stars', 'Source', 'Guest said']) + ''.join('<tr>' + td(D.date.fromisoformat(x['date']).strftime('%b %-d')) + td(x['stars']) + td(x['site'] if x['site'] != 'Feedback' else 'Survey') + td(html.escape(x['comment'][:140])) + '</tr>' for x in mine)))
    o.append('<p style="font-size:8pt">Track status and the GM verification note on the Follow-up tab: ihop-stores-evalautions.web.app/google-reviews.html</p>')
okst = [s for s, st, *_ in S if st != 'ACTION' and s not in [p['store'] for p in PL]]
if okst: o.append(f'<p><b>On track:</b> {", ".join(okst)}. Keep the current standards.</p>')
o.append('<h3>Standards</h3><ul><li>Every complaint is traced to a shift and a position.</li><li>Retrain within 48 hours; the GM verifies on the floor.</li><li>Any store under 4.0 for a full week sends its training plan by Monday.</li></ul><p>Atentamente y respetuosamente,<br><b>Jose Monterrosa | Area Supervisor</b></p>')
out = f'followup_{LW}.html'
open(out, 'w').write('<html><body style="font-family:Arial;font-size:10pt">' + '\n'.join(o) + '</body></html>')
print(out, len(open(out).read()))
