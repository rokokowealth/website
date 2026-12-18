import json, os, re, math, datetime as dt, statistics as st
H = '/home/user/mf/hist'
keep = json.load(open('/home/user/mf/raw/keep.json'))
RF = 0.065
BENCH = {100822: 'Nifty 50', 147626: 'Nifty 500'}

def parse(p):
    j = json.load(open(p))
    s = []
    for r in j['data']:
        try:
            v = float(r['nav'])
        except Exception:
            continue
        if v <= 0: continue
        d = dt.datetime.strptime(r['date'], '%d-%m-%Y').date()
        s.append((d, v))
    s.sort()
    # drop duplicates
    out = []
    for d, v in s:
        if out and out[-1][0] == d: out[-1] = (d, v)
        else: out.append((d, v))
    return out

def nav_on(s, d):
    lo, hi = 0, len(s) - 1
    if d < s[0][0]: return None
    while lo < hi:
        m = (lo + hi + 1) // 2
        if s[m][0] <= d: lo = m
        else: hi = m - 1
    return s[lo]

def back(d, y=0, m=0):
    mm = d.month - m - 12 * y
    yy = d.year + (mm - 1) // 12
    mm = (mm - 1) % 12 + 1
    day = min(d.day, 28 if mm == 2 else 30 if mm in (4, 6, 9, 11) else 31)
    return dt.date(yy, mm, day)

def cagr(s, years):
    end = s[-1]
    sd = back(end[0], years)
    if s[0][0] > sd + dt.timedelta(days=7): return None
    st0 = nav_on(s, sd) or s[0]
    if not st0: return None
    t = (end[0] - st0[0]).days / 365.25
    if years < 1: return end[1] / st0[1] - 1
    return (end[1] / st0[1]) ** (1 / t) - 1

def xirr(cfs):
    def f(r):
        t0 = cfs[0][0]
        return sum(a / (1 + r) ** ((d - t0).days / 365.25) for d, a in cfs)
    lo, hi = -0.99, 5
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0: return None
    for _ in range(100):
        m = (lo + hi) / 2
        fm = f(m)
        if fm * flo > 0: lo, flo = m, fm
        else: hi = m
    return (lo + hi) / 2

def sip(s, years):
    end = s[-1]
    sd = back(end[0], years)
    if s[0][0] > sd + dt.timedelta(days=7): return None
    units = 0; cfs = []
    for i in range(years * 12):
        d = back(end[0], 0, years * 12 - i)
        p = nav_on(s, d) or s[0]
        units += 1000 / p[1]; cfs.append((d, -1000))
    cfs.append((end[0], units * end[1]))
    r = xirr(cfs)
    return r

def daily_rets(s, since):
    r = []
    for i in range(1, len(s)):
        if s[i][0] >= since:
            r.append((s[i][0], s[i][1] / s[i - 1][1] - 1))
    return r

def maxdd(s, since):
    peak = None; mdd = 0; pk_d = tr_d = None; cur_pk_d = None
    for d, v in s:
        if d < since: continue
        if peak is None or v > peak: peak, cur_pk_d = v, d
        dd = v / peak - 1
        if dd < mdd: mdd, pk_d, tr_d = dd, cur_pk_d, d
    # recovery
    rec = None
    if pk_d:
        pv = nav_on(s, pk_d)[1]
        for d, v in s:
            if d > tr_d and v >= pv: rec = d; break
    return mdd, pk_d, tr_d, rec

def monthly(s):
    out = []
    for i, (d, v) in enumerate(s):
        if i + 1 == len(s) or s[i + 1][0].month != d.month:
            out.append((d, v))
    return out

def short(n):
    n = re.sub(r'\s*\(formerly[^)]*\)', '', n, flags=re.I)
    n = re.sub(r'[\s\-–]*(regular plan|regular|growth option|growth plan|growth|option|plan|reg)\b[\s\-–]*', ' ', n, flags=re.I)
    n = re.sub(r'\s+-\s*$|\s{2,}', ' ', n).strip(' -')
    return re.sub(r'\s+', ' ', n)

def catname(c):
    c = c.split(' - ', 1)[-1]
    c = c.replace('Index Funds', 'Index')
    return c.replace(' Fund', '').replace('Dynamic Asset Allocation or Balanced Advantage', 'Balanced Advantage').replace('Sectoral/ Thematic', 'Sectoral / Thematic').strip()

series = {}
funds = []
bench_s = {k: parse(f'{H}/{k}.json') for k in BENCH}
N50 = dict(bench_s[100822])
for code, cat, amc, name in keep:
    p = f'{H}/{code}.json'
    if not os.path.exists(p): continue
    try: s = parse(p)
    except Exception: continue
    if len(s) < 130: continue  # < ~6 months
    end = s[-1][0]
    if (dt.date.today() - end).days > 20: continue
    f = {'c': code, 'n': short(name), 'a': amc.replace(' Mutual Fund', '').replace(' Mahindra', ''), 'k': catname(cat),
         'nav': round(s[-1][1], 4), 'd': end.isoformat(), 's0': s[0][0].isoformat()}
    for y in (1, 3, 5, 10):
        v = cagr(s, y); f[f'r{y}'] = None if v is None else round(v * 100, 2)
    for y in (3, 5, 10):
        v = sip(s, y); f[f'x{y}'] = None if v is None else round(v * 100, 2)
    since3 = back(end, 3)
    if s[0][0] <= since3 + dt.timedelta(days=7):
        dr = daily_rets(s, since3)
        rs = [x for _, x in dr]
        vol = st.pstdev(rs) * math.sqrt(250)
        neg = [min(0, x) for x in rs]
        dd = math.sqrt(sum(x * x for x in neg) / len(neg)) * math.sqrt(250)
        f['vol'] = round(vol * 100, 2)
        f['sh'] = round((f['r3'] / 100 - RF) / vol, 2) if vol else None
        f['so'] = round((f['r3'] / 100 - RF) / dd, 2) if dd else None
        # beta vs nifty 50
        pairs = []
        prev = None
        for d, v in s:
            if d < since3 or d not in N50: continue
            if prev: pairs.append((v / prev[1] - 1, N50[d] / N50[prev[0]] - 1))
            prev = (d, v)
        if len(pairs) > 200:
            mx = st.mean(b for _, b in pairs); my = st.mean(a for a, _ in pairs)
            cov = sum((a - my) * (b - mx) for a, b in pairs); var = sum((b - mx) ** 2 for _, b in pairs)
            f['be'] = round(cov / var, 2)
    since5 = max(back(end, 5), s[0][0])
    m, pk, tr, rec = maxdd(s, since5)
    f['dd'] = round(m * 100, 1); f['ddp'] = pk and pk.isoformat(); f['ddt'] = tr and tr.isoformat(); f['ddr'] = rec and rec.isoformat()
    # calendar years
    cy = {}
    for y in range(dt.date.today().year - 10, dt.date.today().year + 1):
        a = nav_on(s, dt.date(y - 1, 12, 31)); b = nav_on(s, dt.date(y, 12, 31))
        if a and b and s[0][0] <= dt.date(y - 1, 12, 31) + dt.timedelta(days=5):
            cy[y] = round((b[1] / a[1] - 1) * 100, 1)
    f['cy'] = cy
    mo = monthly(s)
    # rolling 3y from monthly
    roll = {}
    for i in range(36, len(mo)):
        roll[mo[i][0].strftime('%Y-%m')] = (mo[i][1] / mo[i - 36][1]) ** (1 / 3) - 1
    f['_roll'] = roll
    if roll:
        vals = list(roll.values())
        f['rmin'] = round(min(vals) * 100, 1); f['rmax'] = round(max(vals) * 100, 1)
        f['rmed'] = round(st.median(vals) * 100, 1)
        f['rpos'] = round(sum(1 for v in vals if v > 0) / len(vals) * 100)
        f['rgt'] = round(sum(1 for v in vals if v > 0.10) / len(vals) * 100)
        f['rn'] = len(vals)
    funds.append(f)
    series[code] = [mo[0][0].strftime('%Y-%m'), [float(f'{v:.5g}') for _, v in mo]]

# category stats
from collections import defaultdict
bycat = defaultdict(list)
for f in funds: bycat[f['k']].append(f)
cats = {}
for k, L in bycat.items():
    c = {'n': len(L)}
    for key in ('r1', 'r3', 'r5', 'r10', 'x3', 'x5', 'vol', 'sh', 'dd'):
        vals = sorted(f[key] for f in L if f.get(key) is not None)
        if vals: c[key] = round(st.median(vals), 2)
        # ranks (higher better except vol, dd where dd less negative better)
        rev = key not in ('vol',)
        ranked = sorted([f for f in L if f.get(key) is not None], key=lambda f: f[key], reverse=rev)
        for i, f in enumerate(ranked):
            f.setdefault('rk', {})[key] = [i + 1, len(ranked)]
    # rolling vs category median
    months = defaultdict(list)
    for f in L:
        for m, v in f['_roll'].items(): months[m].append(v)
    med = {m: st.median(v) for m, v in months.items() if len(v) >= 3}
    for f in L:
        cmp = [(v > med[m]) for m, v in f['_roll'].items() if m in med]
        if len(cmp) >= 12: f['rbeat'] = round(sum(cmp) / len(cmp) * 100)
    # category average growth line (median monthly index) skipped
    cats[k] = c
for f in funds: del f['_roll']
try:
    MJ = json.load(open('/home/user/mf/meta.json'))
    for f in funds:
        m = MJ['meta'].get(str(f['c']))
        if m: f['m'] = m
    perf_date = MJ.get('perfDate')
except Exception as e:
    print('no meta', e); perf_date = None
from collections import Counter
cn = Counter(f['n'] for f in funds)
for f in funds:
    if cn[f['n']] > 1: f['n'] += f" (code {f['c']})"
liq = parse('/home/user/mf/raw/liquid.json')
lm = monthly(liq)
series['liquid'] = [lm[0][0].strftime('%Y-%m'), [float(f'{v:.6g}') for _, v in lm]]
out = {'asof': max(f['d'] for f in funds), 'metaDate': perf_date, 'rf': RF * 100, 'bench': {str(k): v for k, v in BENCH.items()},
       'liquid': 'HDFC Liquid Fund (Regular, Growth)', 'cats': cats, 'funds': funds}
os.makedirs('/home/user/site', exist_ok=True)
json.dump(out, open('/home/user/site/funds.json', 'w'), separators=(',', ':'))
json.dump(series, open('/home/user/site/nav.json', 'w'), separators=(',', ':'))
print(len(funds), len(cats), out['asof'])
for k, c in sorted(cats.items(), key=lambda x: -x[1]['n']): print(c['n'], k)
