#!/bin/bash
# Build the public Rokoko Wealth Partners website into an output folder.
# Usage: SITE_URL=https://www.example.in ./build.sh <fund-data-dir> <out-dir>
#   <fund-data-dir> holds funds.json and nav.json (made by fund-explorer/refresh.sh into /home/user/site)
#   SITE_URL: the site's final address, no trailing slash (used for canonical links, sitemap, share image)
set -euo pipefail
HERE=/mnt/project-files/rokoko-website
FE=/mnt/project-files/fund-explorer/site
DATA=${1:?fund data dir}; OUT=${2:?out dir}; SITE_URL=${SITE_URL:-}
rm -rf "$OUT"; mkdir -p "$OUT/fund-explorer"
cp -r "$HERE/src/." "$OUT/"
mkdir -p "$OUT/mr"; python3 -I "$HERE/tools/make_mr.py" "$HERE/src/index.html" "$OUT/mr/index.html"
# Market Update: the owner edits market-update.txt at the top of the repository
UPD="${UPDATE_FILE:-$HERE/../../market-update.txt}"
python3 -I "$HERE/tools/render_update.py" "$UPD" "$OUT/index.html" en
python3 -I "$HERE/tools/render_update.py" "$UPD" "$OUT/mr/index.html" mr
# Onboarding form links: the owner keeps them in form-link.txt at the top of the repository
# (lines "RESIDENT: https://..." and "NRI: https://...").
FL="${FORM_FILE:-$HERE/../../form-link.txt}"
RES="$(grep -i '^ *RESIDENT' "$FL" 2>/dev/null | grep -m1 -o 'https://[^[:space:]]*' || true)"
NRI="$(grep -i '^ *NRI' "$FL" 2>/dev/null | grep -m1 -o 'https://[^[:space:]]*' || true)"
python3 -I "$HERE/tools/set_forms.py" "$RES" "$NRI" "$OUT/onboarding/index.html" "$OUT/mr/onboarding/index.html"
cp "$DATA/funds.json" "$DATA/nav.json" "$OUT/fund-explorer/"
cp "$FE/logo-dark.svg" "$HERE/vendor/jspdf.umd.min.js" "$OUT/fund-explorer/"
python3 -I - "$FE/index.html" "$OUT/fund-explorer/index.html" <<'PY'
import re,sys
s=open(sys.argv[1]).read()
s=re.sub(r'<meta name="claude:search"[^>]*>',
 '<meta name="description" content="Free mutual fund explorer by Rokoko Wealth Partners, Pune (ARN-341642): returns, risk, fund managers and riskometer for any equity or hybrid fund, fund comparison, and SIP, lumpsum, STP and SWP calculators on real NAVs.">\n'
 '<link rel="canonical" href="__SITE_URL__/fund-explorer/">\n<meta property="og:title" content="Rokoko Fund Explorer">\n'
 '<meta property="og:image" content="__SITE_URL__/assets/og-image.png">\n<link rel="icon" href="/assets/icon.svg" type="image/svg+xml">\n<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">',s,1)
s=s.replace('<title>Rokoko Fund Explorer</title>','<title>Rokoko Fund Explorer | Mutual fund analysis and SIP calculators</title>',1)
a='<img src="logo-dark.svg" alt="Rokoko Wealth Partners">'
lock='<img class="mark" src="/assets/icon.svg" alt="" width="52" height="52"><span class="wm"><span class="w1">ROKOKO</span><span class="w2">WEALTH PARTNERS</span><span class="w3">GROWING WEALTH, TOGETHER.</span></span>'
assert s.count(a)==1; s=s.replace(a,'<a class="brand" href="/" aria-label="Rokoko Wealth Partners home">'+lock+'</a>')
css='.brand{display:flex;align-items:center;gap:12px;text-decoration:none}.brand .mark{height:52px!important;width:auto}.brand .wm{display:flex;flex-direction:column;line-height:1}.brand .w1{font-size:27px;font-weight:600;letter-spacing:.05em;color:#FAF7F0}.brand .w2{font-size:12.5px;font-weight:600;letter-spacing:.27em;color:#D4BE7E;margin-top:5px}.brand .w3{font-size:10px;font-weight:500;letter-spacing:.12em;color:#E8E1CF;margin-top:5px}@media(max-width:600px){.brand .mark{height:42px!important}.brand .w1{font-size:22px}.brand .w2{font-size:10.5px}.brand .w3{font-size:9px}}'
assert s.count('</style>')==1; s=s.replace('</style>',css+'</style>')
t='<div class="wrap" id="tabs">'
assert s.count(t)==1; s=s.replace(t,t+'<a href="/" style="opacity:.8">&larr; Home</a>')
c='https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js'
assert s.count(c)==1; s=s.replace(c,'jspdf.umd.min.js')
f='</div></footer>'
assert s.count(f)==1; s=s.replace(f,'<p><a href="/">Rokoko Wealth Partners home</a> · <a href="/disclosures/">Disclosures</a> · <a href="/disclosures/#grievance">Grievance redressal</a></p>'+f)
open(sys.argv[2],'w').write(s)
PY
cat > "$OUT/robots.txt" <<EOF
User-agent: *
Allow: /
Sitemap: ${SITE_URL}/sitemap.xml
EOF
D=$(date +%F)
cat > "$OUT/sitemap.xml" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>${SITE_URL}/</loc><lastmod>$D</lastmod></url>
<url><loc>${SITE_URL}/mr/</loc><lastmod>$D</lastmod></url>
<url><loc>${SITE_URL}/fund-explorer/</loc><lastmod>$D</lastmod></url>
<url><loc>${SITE_URL}/disclosures/</loc><lastmod>$D</lastmod></url>
<url><loc>${SITE_URL}/learn/</loc><lastmod>$D</lastmod></url>
<url><loc>${SITE_URL}/mr/learn/</loc><lastmod>$D</lastmod></url>
<url><loc>${SITE_URL}/onboarding/</loc><lastmod>$D</lastmod></url>
<url><loc>${SITE_URL}/mr/onboarding/</loc><lastmod>$D</lastmod></url>
</urlset>
EOF
grep -rl '__SITE_URL__' "$OUT" | xargs sed -i "s#__SITE_URL__#${SITE_URL}#g"
# Cache-busting: add a content hash to the stylesheet link so phones load the new CSS at once
V=$(md5sum "$OUT/assets/site.css" | cut -c1-8)
grep -rl '/assets/site.css"' "$OUT" --include=*.html | xargs sed -i "s#/assets/site.css\"#/assets/site.css?v=$V\"#g"
echo "Built $OUT ($(du -sh "$OUT" | cut -f1))"
