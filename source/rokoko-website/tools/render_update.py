"""Put the Market Update (market-update.txt) into a built page.
Usage: python3 render_update.py market-update.txt page.html en|mr
Replaces the <!--MARKET_UPDATE--> marker. If the file is missing or empty,
the marker is simply removed, so the site still builds."""
import sys, html, re
src, page, lang = sys.argv[1], sys.argv[2], sys.argv[3]
s = open(page, encoding='utf-8').read()
try:
    lines = open(src, encoding='utf-8').read().splitlines()
except FileNotFoundError:
    lines = []
meta, sec, items = {}, None, {'EN': [], 'MR': [], 'SOURCES': []}
for ln in lines:
    t = ln.strip()
    if not t or t.startswith('#'):
        continue
    if t.rstrip(':') in items and t.endswith(':'):
        sec = t.rstrip(':'); continue
    if t.startswith('- ') and sec:
        items[sec].append(t[2:].strip()); continue
    m = re.match(r'([A-Z_]+):\s*(.*)', t)
    if m:
        meta[m.group(1)] = m.group(2); sec = None
L = 'MR' if lang == 'mr' else 'EN'
pts = items[L]
if not pts:
    s = s.replace('<!--MARKET_UPDATE-->', '')
else:
    def point(p):
        if ':' in p:
            a, b = p.split(':', 1)
            if len(a) <= 30:
                return f'<li><b>{html.escape(a.strip())}:</b> {html.escape(b.strip())}</li>'
        return f'<li>{html.escape(p)}</li>'
    srcs = []
    for x in items['SOURCES']:
        name, _, url = x.partition('|')
        name, url = html.escape(name.strip()), url.strip()
        srcs.append(f'<a href="{html.escape(url)}" rel="noopener" target="_blank">{name}</a>' if url.startswith(('http', '/')) else name)
    by = 'इंद्रनील सदलगे' if lang == 'mr' else 'Indraneel Sadalge'
    k = 'मार्केट अपडेट' if lang == 'mr' else 'Market Update'
    srcl = 'स्रोत' if lang == 'mr' else 'Sources'
    risk = ('ही माहिती फक्त शिक्षणासाठी आहे, हा गुंतवणुकीचा सल्ला नाही. म्युच्युअल फंड गुंतवणूक बाजारातील जोखमींच्या अधीन आहे, योजनेशी संबंधित सर्व कागदपत्रे काळजीपूर्वक वाचा.'
            if lang == 'mr' else 'For information only; not investment advice. Mutual Fund investments are subject to market risks, read all scheme related documents carefully. Past performance may or may not be sustained in future.')
    title = html.escape(meta.get('TITLE_' + L, k)); date = html.escape(meta.get('DATE_' + L, ''))
    block = f'''<section class="band" id="update"><div class="wrap">
 <div class="upd-card">
  <div class="upd-head"><span class="k">{k}</span><h2>{title}</h2><p class="by">{by}{' · ' + date if date else ''}</p></div>
  <ul class="upd-list">{''.join(point(p) for p in pts)}</ul>
  <p class="upd-src"><b>{srcl}:</b> {' · '.join(srcs)}</p>
  <p class="upd-note">{risk}</p>
 </div>
</div></section>'''
    s = s.replace('<!--MARKET_UPDATE-->', block)
open(page, 'w', encoding='utf-8').write(s)
