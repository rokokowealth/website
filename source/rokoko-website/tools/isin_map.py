# Map every mutual fund ISIN (Regular or Direct, Growth or IDCW) to the Regular Growth
# scheme code the Fund Explorer data uses, for the Portfolio Health Check page.
# Usage: python3 -I isin_map.py <funds.json> <out isin.json> [mfapi list json]
# Output: {"funds": {ISIN: [code, "R"|"D", "G"|"I"]}, "other": {ISIN: [scheme name, "R"|"D"]}}
#   "other" holds ISINs of schemes the explorer does not cover (debt, ETF, FoF...), so the page can still name them.
import json, re, sys, urllib.request

funds_p, out_p = sys.argv[1], sys.argv[2]
if len(sys.argv) > 3:
    allf = json.load(open(sys.argv[3]))
else:
    with urllib.request.urlopen('https://api.mfapi.in/mf', timeout=120) as r:
        allf = json.load(r)
codes = {f['c'] for f in json.load(open(funds_p))['funds']}

DROP = re.compile(r'\b(direct|regular|plan|growth|option|options|idcw|dividend|payout|pay ?out|re-?investment|reinvest|'
                  r'transfer|of|income|distribution|cum|capital|withdrawal|fund|scheme|the|and|div|gr|dir|reg|g|re|investment|'
                  r'monthly|quarterly|quaterly|half|yearly|annual|bonus|frequency|regular|normal)\b')

def base(n):
    n = n.lower()
    n = re.sub(r'\(formerly[^)]*\)|\(erstwhile[^)]*\)', ' ', n)
    n = n.replace('&', ' and ')
    n = re.sub(r'[^a-z0-9 ]', ' ', n)
    return ' '.join(DROP.sub(' ', n).split())

def plan(n):
    return 'D' if re.search(r'\bdirect\b', n, re.I) else 'R'

reg_by_base = {}
for x in allf:
    if x['schemeCode'] in codes:
        reg_by_base.setdefault(base(x['schemeName']), x['schemeCode'])

out, other = {}, {}
for x in allf:
    name = x['schemeName']
    b = base(name)
    code = x['schemeCode'] if x['schemeCode'] in codes else reg_by_base.get(b)
    for key, opt in (('isinGrowth', 'G'), ('isinDivReinvestment', 'I')):
        isin = (x.get(key) or '').strip().upper()
        if not re.fullmatch(r'INF[A-Z0-9]{9}', isin):
            continue
        if code:
            out[isin] = [code, plan(name), 'G' if opt == 'G' and not re.search(r'idcw|dividend', name, re.I) else 'I']
        else:
            other[isin] = [re.sub(r'\s+', ' ', name).strip(), plan(name)]
json.dump({'funds': out, 'other': other}, open(out_p, 'w'), separators=(',', ':'))
print(f'isin map: {len(out)} ISINs on {len(set(v[0] for v in out.values()))} of {len(codes)} explorer funds; {len(other)} other')
