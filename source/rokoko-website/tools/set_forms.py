"""Put the onboarding Google Form links into the Onboarding pages.
Usage: set_forms.py RESIDENT_URL NRI_URL page.html [page.html ...]
A missing link hides that form button (the page still works)."""
import re, sys, html
res, nri, pages = sys.argv[1], sys.argv[2], sys.argv[3:]
for p in pages:
    s = open(p, encoding='utf-8').read()
    for ph, url in (('__FORM_RES__', res), ('__FORM_NRI__', nri)):
        if url.startswith('https://'):
            s = s.replace(ph, html.escape(url))
        else:
            s = re.sub(r'<!--FORM-->\s*<a [^>]*href="' + ph + r'".*?<!--/FORM-->', '', s, flags=re.S)
    s = s.replace('<!--FORM-->', '').replace('<!--/FORM-->', '')
    open(p, 'w', encoding='utf-8').write(s)
