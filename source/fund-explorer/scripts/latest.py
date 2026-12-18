import json,urllib.request,concurrent.futures as cf,sys,time
c=json.load(open('/home/user/mf/raw/cand.json'))
def get(code):
    for i in range(3):
        try:
            with urllib.request.urlopen(f'https://api.mfapi.in/mf/{code}/latest',timeout=30) as r:
                j=json.load(r); return code,j.get('meta',{}),(j.get('data') or [{}])[0]
        except Exception as e: time.sleep(2)
    return code,None,None
out={}
with cf.ThreadPoolExecutor(8) as ex:
    for code,m,d in ex.map(get,[x['schemeCode'] for x in c]):
        out[code]={'meta':m,'last':d}
json.dump(out,open('/home/user/mf/raw/latest.json','w'))
print(len(out),sum(1 for v in out.values() if v['meta'] is None))
