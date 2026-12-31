# Fill in the newest NAVs from AMFI when mfapi.in is behind. Funds are matched by AMFI scheme code.
#   amfi.py latest : after latest.py, updates each scheme's last NAV date in latest.json
#   amfi.py hist   : after hist.py, adds the missing days to hist/*.json and liquid.json
# If AMFI cannot be reached the refresh simply carries on with mfapi data.
import json, os, sys, time, datetime as dt, urllib.request
RAW, HIST = '/home/user/mf/raw', '/home/user/mf/hist'
BASE = 'https://portal.amfiindia.com/'
TODAY = dt.date.today()

def rows(path):
    for i in range(3):
        try:
            r = urllib.request.Request(BASE + path, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(r, timeout=120) as x: text = x.read().decode('utf-8', 'replace')
            break
        except Exception:
            if i == 2: raise
            time.sleep(5)
    # AMFI changes the columns now and then, so find them by name
    lines = [l.strip().split(';') for l in text.splitlines() if ';' in l]
    head = [h.strip().lower() for h in lines[0]]
    ic, iv, idt = head.index('scheme code'), head.index('net asset value'), head.index('date')
    for p in lines[1:]:
        try:
            code, nav, day = int(p[ic]), float(p[iv].replace(',', '')), dt.datetime.strptime(p[idt].strip(), '%d-%b-%Y').date()
        except (ValueError, IndexError): continue
        if nav > 0 and day <= TODAY: yield code, day, p[iv].strip().replace(',', '')

def pd(s): return dt.datetime.strptime(s, '%d-%m-%Y').date()
def newest():
    out = {c: (d, n) for c, d, n in rows('spages/NAVAll.txt')}
    if len(out) < 5000: raise SystemExit(f'AMFI NAV file looks incomplete: {len(out)} schemes')
    return out

def latest():
    p = f'{RAW}/latest.json'; j = json.load(open(p)); n = 0
    for c, (d, nav) in newest().items():
        v = j.get(str(c))
        if not v or not v.get('meta') or not (v.get('last') or {}).get('date'): continue
        if d > pd(v['last']['date']): v['last'] = {'date': d.strftime('%d-%m-%Y'), 'nav': nav}; n += 1
    json.dump(j, open(p, 'w')); print('amfi newer than mfapi for', n, 'schemes')

def hist():
    new = newest(); need = {}
    files = {k[0]: f'{HIST}/{k[0]}.json' for k in json.load(open(f'{RAW}/keep.json'))}
    files[100868] = f'{RAW}/liquid.json'
    for c, p in files.items():
        try: j = json.load(open(p)); last = max(j['data'], key=lambda r: pd(r['date']))
        except Exception: continue
        if c in new and new[c][0] > pd(last['date']): need[c] = (p, j, pd(last['date']), float(last['nav']))
    print('funds behind AMFI', len(need))
    if not need: return
    a = max(min(v[2] for v in need.values()), TODAY - dt.timedelta(days=90)); got = {}
    while a <= TODAY:
        b = min(a + dt.timedelta(days=9), TODAY)
        for c, d, nav in rows(f'DownloadNAVHistoryReport_Po.aspx?tp=1&frmdt={a:%d-%b-%Y}&todt={b:%d-%b-%Y}'):
            if c in need: got.setdefault(c, {})[d] = nav
        a = b + dt.timedelta(days=1)
    done = bad = 0
    for c, (p, j, last, nav) in need.items():
        g = got.get(c, {})
        # both sources must agree on the last common day, or the fund is left as it is
        if last not in g or abs(float(g[last]) / nav - 1) > 0.0005: bad += 1; continue
        add = [{'date': d.strftime('%d-%m-%Y'), 'nav': g[d]} for d in sorted(g, reverse=True) if d > last]
        j['data'] = add + j['data']
        json.dump(j, open(p + '.tmp', 'w')); os.replace(p + '.tmp', p); done += 1
    print('filled from AMFI', done, 'left as is', bad, 'newest', max(v[0] for v in new.values()))

{'latest': latest, 'hist': hist}[sys.argv[1]]()
