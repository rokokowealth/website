# Fetch fund background data: AMFI (AUM, benchmark, riskometer, benchmark returns, TER),
# Kuvera (fund manager, objective, min SIP), mfapi (launch date = first regular NAV).
# Writes /home/user/mf/meta.json keyed by mfapi scheme code. Caches slow parts in the project folder.
import json, os, re, io, time, datetime as dt, urllib.request, concurrent.futures as cf
CACHE = '/mnt/project-files/fund-explorer/cache'
os.makedirs(CACHE, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0'}
TODAY = dt.date.today()

def req(url, ref=None, data=None, timeout=90, tries=3):
    h = dict(UA)
    if ref: h['Referer'] = 'https://www.amfiindia.com/' + ref
    if data is not None: h['Content-Type'] = 'application/json'
    for i in range(tries):
        try:
            r = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None, headers=h)
            with urllib.request.urlopen(r, timeout=timeout) as x: return x.read()
        except Exception as e:
            err = e; time.sleep(2 + 3 * i)
    raise err

keep = json.load(open('/home/user/mf/raw/keep.json'))
latest = json.load(open('/home/user/mf/raw/latest.json'))
allx = json.load(open('/home/user/mf/raw/all.json'))
codes = [k[0] for k in keep]

# ---------- 1. AMFI fund performance (AUM, benchmark, riskometer, benchmark returns) ----------
PB = 'https://www.amfiindia.com/gateway/pollingsebi/api/amfi/'
def perf_for(day):
    out = []
    for cat in (1, 3, 4, 5):
        subs = json.loads(req(PB + 'getsubcategory', 'otherdata/fund-performance', {'category': cat}))['data']
        for s in subs:
            if cat == 5 and s['id'] != 38: continue
            d = json.loads(req(PB + 'fundperformance', 'otherdata/fund-performance',
                               {'maturityType': 1, 'category': cat, 'subCategory': s['id'], 'mfid': 0, 'reportDate': day.strftime('%d-%b-%Y')}))
            out += d.get('data') or []
    return out
perf, pday = [], TODAY
for back in range(0, 8):
    pday = TODAY - dt.timedelta(days=back)
    if pday.weekday() > 4: continue
    try: perf = perf_for(pday)
    except Exception as e: print('perf fail', pday, e); perf = []
    if len(perf) > 500: break
print('amfi perf', pday, len(perf))
# match by regular NAV on navDate
navidx = {}
for p in perf:
    if p.get('navRegular') and p.get('navDate'):
        navidx.setdefault((p['navDate'], round(float(p['navRegular']), 4)), []).append(p)

def hist_nav(code, day):
    try:
        j = json.load(open(f'/home/user/mf/hist/{code}.json'))
        for r in j['data']:
            if r['date'] == day: return round(float(r['nav']), 4)
    except Exception: pass

# ---------- 2. AMFI TER (regular plan, latest date per scheme) ----------
ter = {}
import openpyxl
for mback in range(0, 3):
    m = (TODAY.replace(day=1) - dt.timedelta(days=31 * mback)).strftime('%m-%Y')
    try:
        b = req(f'https://www.amfiindia.com/api/populate-te-rdata-revised?MF_ID=All&Month={m}&strCat=-1&strType=Open%20Ended&excel=true', 'ter-of-mf-schemes', timeout=240)
        ws = openpyxl.load_workbook(io.BytesIO(b), read_only=True).active
        for r in ws.iter_rows(min_row=2, values_only=True):
            if not r[1] or r[9] is None: continue
            k = r[1].strip().lower()
            if k not in ter or r[4] > ter[k][1]: ter[k] = (float(r[9]), r[4])
    except Exception as e: print('ter fail', m, e)
    if len(ter) > 1000: break
print('ter schemes', len(ter))

# ---------- 3. Launch date (first regular NAV), cached forever ----------
lpath = f'{CACHE}/launch.json'
launch = json.load(open(lpath)) if os.path.exists(lpath) else {}
def first_nav(code):
    if str(code) in launch: return code, launch[str(code)]
    try:
        j = json.load(open(f'/home/user/mf/hist/{code}.json'))
        first = min(dt.datetime.strptime(r['date'], '%d-%m-%Y').date() for r in j['data'])
        if first > TODAY.replace(year=TODAY.year - 11) + dt.timedelta(days=40):
            return code, first.isoformat()
        j = json.loads(req(f'https://api.mfapi.in/mf/{code}'))
        first = min(dt.datetime.strptime(r['date'], '%d-%m-%Y').date() for r in j['data'])
        return code, first.isoformat()
    except Exception: return code, None
with cf.ThreadPoolExecutor(6) as ex:
    for c, d in ex.map(first_nav, codes):
        if d: launch[str(c)] = d
json.dump(launch, open(lpath, 'w'))
print('launch', len(launch))

# ---------- 4. Kuvera (via direct-plan ISIN), cached 7 days ----------
kpath = f'{CACHE}/kuvera.json'
kuv = json.load(open(kpath)) if os.path.exists(kpath) else {}
def nm(s):
    s = s.lower().replace('&', ' and ')
    s = re.sub(r'\(.*?\)', ' ', s)
    s = re.sub(r'\b(regular|direct|plan|growth|option|reg|dir|gr|fund|the)\b', ' ', s)
    return re.sub(r'[^a-z0-9]+', '', s)
direct = {}
for x in allx:
    n = x['schemeName']
    if re.search('direct', n, re.I) and re.search('growth', n, re.I) and not re.search('idcw|dividend|bonus', n, re.I) and x.get('isinGrowth'):
        direct.setdefault(nm(n), x['isinGrowth'])
def kfetch(code):
    c = str(code); old = kuv.get(c)
    if old and old.get('t', '') >= (TODAY - dt.timedelta(days=7)).isoformat(): return c, old
    name = (latest.get(c, {}).get('meta') or {}).get('scheme_name', '')
    isin = direct.get(nm(name))
    if not isin: return c, {'t': TODAY.isoformat(), 'miss': 1}
    try:
        b = req(f'https://mf.captnemo.in/kuvera/{isin}', timeout=40)
        d = json.loads(b); d = d[0] if isinstance(d, list) else d
        if 'error' in d: return c, {'t': TODAY.isoformat(), 'miss': 1}
        keepk = {k: d.get(k) for k in ('fund_manager', 'investment_objective', 'sip_min', 'lump_min', 'lock_in_period', 'crisil_rating', 'portfolio_turnover', 'name')}
        keepk['t'] = TODAY.isoformat(); return c, keepk
    except Exception as e:
        return c, old or {'t': '2000-01-01', 'miss': 1}
with cf.ThreadPoolExecutor(6) as ex:
    for c, d in ex.map(kfetch, codes): kuv[c] = d
json.dump(kuv, open(kpath, 'w'))
print('kuvera ok', sum(1 for v in kuv.values() if v.get('fund_manager')))

# ---------- merge ----------
meta = {}
nomatch = 0
navdates = sorted({k[0] for k in navidx}, key=lambda s: dt.datetime.strptime(s, '%d-%b-%Y'), reverse=True)
print('navdates', navdates[:5])
for code, cat, amc, name in keep:
    c = str(code); m = {}
    cand = None
    for day in navdates:
        hn = hist_nav(code, dt.datetime.strptime(day, '%d-%b-%Y').strftime('%d-%m-%Y'))
        cand = navidx.get((day, hn)) if hn else None
        if cand: break
    if cand:
        if len(cand) > 1:
            cand = [p for p in cand if nm(p['schemeName'])[:8] in nm(name)] or cand
        p = cand[0]
        m.update(an=p['schemeName'], aum=p.get('dailyAUM'), bm=p.get('benchmark'), risk=p.get('riskometerScheme'),
                 bmr={y: p.get(f'return{y}YearBenchmark') for y in (1, 3, 5, 10)},
                 amfr={y: p.get(f'return{y}YearRegular') for y in (1, 3, 5, 10)})
        t = ter.get(p['schemeName'].strip().lower())
        if t: m['ter'] = t[0]; m['terd'] = t[1].date().isoformat()
    else: nomatch += 1
    if c in launch: m['launch'] = launch[c]
    k = kuv.get(c) or {}
    if k.get('fund_manager'):
        m['mgr'] = k['fund_manager']; m['obj'] = (k.get('investment_objective') or '')[:600]
        m['sipmin'] = k.get('sip_min'); m['lumpmin'] = k.get('lump_min'); m['lock'] = k.get('lock_in_period')
        if not m.get('risk') and k.get('crisil_rating'): m['risk'] = k['crisil_rating'].replace(' Risk', '')
    meta[c] = m
json.dump({'perfDate': pday.isoformat(), 'meta': meta}, open('/home/user/mf/meta.json', 'w'))
print('meta', len(meta), 'no amfi match', nomatch, 'ter', sum(1 for m in meta.values() if 'ter' in m), 'mgr', sum(1 for m in meta.values() if 'mgr' in m))
