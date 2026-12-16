import json, re, subprocess, urllib.parse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher

META=Path(__file__).resolve().parent/'元数据'
keys=['2304.03442','2303.11366','2305.10250','2310.08560','2305.16291','2308.10144','2402.17753','2410.10813','2405.14831','2502.12110','1410.3916','2005.11401']
def norm(s): return re.sub(r'[^a-z0-9]','',s.lower())
def run(key):
 d=json.loads((META/(key+'.json')).read_text()); title=d['title']; url='https://api.crossref.org/works?'+urllib.parse.urlencode({'query.title':title,'rows':3})
 p=META/('crossref_'+key+'.json')
 r=subprocess.run(['curl','-L','--fail','--silent','--show-error','--max-time','25',url,'-o',str(p)],capture_output=True,text=True)
 try:
  items=json.loads(p.read_text())['message']['items']
  family=norm(d['authors'][0].split(',')[0])
  exact=[x for x in items if SequenceMatcher(None,norm(title),norm(x.get('title',[''])[0])).ratio()>.98 and any(norm(a.get('family','')) and (norm(a['family']) in family or family in norm(a['family'])) for a in x.get('author',[]))]
  if exact:
   x=max(exact,key=lambda x:x.get('is-referenced-by-count',0)); out={'title':title,'count':x.get('is-referenced-by-count'),'doi':x['DOI'],'source':url,'date':'2026-10-20','scope':'Crossref单一DOI记录；不合并预印本和其他版本，不能直接跨数据库比较'}
  else: out={'title':title,'count':None,'source':url,'date':'2026-10-20','reason':'未匹配到完全一致的Crossref题名'}
 except Exception: out={'title':title,'count':None,'source':url,'date':'2026-10-20','reason':r.stderr or '接口返回异常'}
 (META/('metrics_'+key+'.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2)); print(key,out['count'],flush=True)
with ThreadPoolExecutor(max_workers=3) as pool: list(pool.map(run,keys))
