import json,urllib.request,concurrent.futures as cf,time,re,os,datetime
TODAY=datetime.date.today()
START=TODAY.replace(year=TODAY.year-11,day=1).isoformat()
def fresh(s):
    try: return (TODAY-datetime.datetime.strptime(s,'%d-%m-%Y').date()).days<=30
    except Exception: return False
d=json.load(open('/home/user/mf/raw/latest.json'))
def norm(c):
    c=c.replace('Equity Schemes','Equity Scheme').replace('Hybrid Schemes','Hybrid Scheme').replace('Solution Oriented Schemes **','Solution Oriented Scheme')
    c=c.replace('Equity Scheme - ELSS- Tax Saver Fund','Equity Scheme - ELSS')
    c=c.replace('Hybrid Scheme - Balanced Advantage Fund/ Dynamic Asset Allocation','Hybrid Scheme - Dynamic Asset Allocation or Balanced Advantage')
    c=c.replace('Hybrid Scheme - Multi Asset Allocation Fund','Hybrid Scheme - Multi Asset Allocation').replace('Hybrid Scheme - Equity Savings Fund','Hybrid Scheme - Equity Savings')
    c=c.replace('Equity Scheme - Sectoral Fund','Equity Scheme - Sectoral/ Thematic').replace('Equity Scheme - Thematic Fund','Equity Scheme - Sectoral/ Thematic')
    c=c.replace('Index Funds - Equity Funds','Other Scheme - Index Funds').replace('Children’s Fund - Childrens\' Fund','Solution Oriented Scheme - Children’s Fund')
    return c
keep=[]
for k,v in d.items():
    m=v['meta'] or {}; dt=(v['last'] or {}).get('date','')
    if not fresh(dt): continue
    c=norm(m.get('scheme_category',''))
    if c.startswith(('Equity Scheme','Hybrid Scheme','Other Scheme - Index','Solution Oriented')):
        keep.append((int(k),c,m.get('fund_house',''),m.get('scheme_name','')))
print(len(keep))
os.makedirs('/home/user/mf/hist',exist_ok=True)
json.dump(keep,open('/home/user/mf/raw/keep.json','w'))
def get(code):
    p=f'/home/user/mf/hist/{code}.json'
    if os.path.exists(p): return 1
    for i in range(3):
        try:
            with urllib.request.urlopen(f'https://api.mfapi.in/mf/{code}?startDate={START}&endDate=2099-12-31',timeout=60) as r:
                open(p,'wb').write(r.read()); return 1
        except Exception: time.sleep(3)
    return 0
with cf.ThreadPoolExecutor(8) as ex: print(sum(ex.map(get,[k[0] for k in keep])))
