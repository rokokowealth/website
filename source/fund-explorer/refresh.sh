#!/bin/bash
# Refresh Rokoko Fund Explorer data: downloads NAVs from api.mfapi.in (newest days from AMFI when mfapi is behind), recomputes metrics.
# Output: /home/user/site/{index.html,logo-dark.svg,funds.json,nav.json} ready to publish.
set -euo pipefail
P=/mnt/project-files/fund-explorer
mkdir -p /home/user/mf/raw /home/user/mf/hist /home/user/site /home/user/scripts
rm -f /home/user/mf/hist/*.json
cp $P/scripts/*.py /home/user/scripts/
cp $P/site/index.html $P/site/logo-dark.svg /home/user/site/
curl -sf -m 120 https://api.mfapi.in/mf -o /home/user/mf/raw/all.json
pip install -q openpyxl >/dev/null 2>&1 || true
python3 - <<'PY'
import json,re
d=json.load(open('/home/user/mf/raw/all.json'))
d=list({x['schemeCode']:x for x in d}.values())  # mfapi sometimes lists every scheme more than once
ex=re.compile(r'idcw|dividend|bonus|direct|liquid|overnight|bond|gilt|credit|duration|money market|fmp|fixed (term|maturity)|interval|floater|floating|corporate|series|capital protection|institutional|retail|annual|quarterly|monthly|weekly|daily|payout|reinvest|segregated|etf|fund of fund|fof|sdl|target maturity|crisil|g-sec|treasury|half yearly',re.I)
c=[x for x in d if re.search('growth',x['schemeName'],re.I) and not ex.search(x['schemeName']) and x['schemeCode']>=100000]
json.dump(c,open('/home/user/mf/raw/cand.json','w'));print('candidates',len(c))
PY
python3 -I /home/user/scripts/latest.py
python3 -I /home/user/scripts/amfi.py latest || echo 'AMFI latest NAVs not available; using mfapi dates'
python3 -I /home/user/scripts/hist.py
curl -sf -m 120 "https://api.mfapi.in/mf/100868?startDate=$(date -d "11 years ago" +%Y-%m-01)&endDate=2099-12-31" -o /home/user/mf/raw/liquid.json
python3 -I /home/user/scripts/amfi.py hist || echo 'AMFI NAV history not available; using mfapi NAVs'
python3 -I /home/user/scripts/meta.py || echo 'meta fetch failed; page shows funds without background data'
python3 -I /home/user/scripts/compute.py
# The public website rokokowealth.in is now refreshed and published by GitHub Actions in rokokowealth/website (not from here).
