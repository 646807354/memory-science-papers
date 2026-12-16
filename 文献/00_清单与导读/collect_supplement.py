"""Supplement the 13 gaps identified against the user's research report."""
import json,re,hashlib,unicodedata
from pathlib import Path
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor,as_completed
from collect import ROOT,META,fetch

AUDIT=ROOT.parent/'调研/原调研文献覆盖核对_2026-10-20.json'
settings={
 'P05':('RMM','06_学习式记忆管理','ACL 2025','P0','前瞻反思形成多粒度记忆，回溯反思依据引用证据在线优化检索'),
 'P09':('MINJA','10_可靠性与安全','NeurIPS 2025','P1','仅通过查询与输出观察诱导记忆注入；区别于直接修改知识库'),
 'P10':('MemoryAgentBench','07_评测与基准','ICLR 2026','P0','增量多轮输入下的检索、测试时学习、长程理解与选择性遗忘'),
 'P11':('MemGen','06_学习式记忆管理','ICLR 2026','P1','Trigger决定调用时机，Weaver生成潜在记忆并与推理交织'),
 'P12':('Memory_T1','06_学习式记忆管理','ICLR 2026','P1','强化学习优化多会话时态推理的记忆证据选择'),
 'P13':('Memento','11_多模态与主动记忆','ICLR 2026','P1','超长连续视频的动态记忆、查询相关选择与主动助理'),
 'P14':('StratMem_Bench','07_评测与基准','ACL 2026','P1','评估虚拟角色对话中策略性使用记忆，超越事实召回'),
 'P15':('MemoryArena','07_评测与基准','ICML 2026','P0','相互依赖的多会话行动任务；连接记忆与行动收益'),
 'P16':('AMA_Bench','07_评测与基准','ICML 2026','P0','评估包含状态、动作、观察与工具输出的长轨迹记忆'),
 'P17':('Subtask_Level_Memory','04_经验反思与程序性记忆','ICML 2026','P1','软件工程智能体的子任务粒度存储、检索和更新对齐'),
 'P18':('A_MemGuard','10_可靠性与安全','ICML 2026','P1','一致性检查与教训记忆结合，防御污染及自强化错误'),
 'P19':('PlugMem','05_长期结构化记忆系统','ICML 2026','P1','插件式任务无关记忆，以结构化知识单元复用情景经验'),
 'P21':('LightMem','05_长期结构化记忆系统','ACL 2026','P1','小模型处理与分层记忆，分离在线检索和离线巩固')}

class Parser(HTMLParser):
 def __init__(self):super().__init__();self.meta={};self.links=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='meta':self.meta.setdefault(a.get('name',a.get('property','')),[]).append(a.get('content',''))
  if tag=='a' and a.get('href'):self.links.append(a['href'])
def norm(t):return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',t).lower())
def run(seed):
 key=seed['key'];short,cat,venue,priority,note=settings[key];hp=META/f'supplement_{key}.html';attempts=[]
 if not hp.exists():attempts.append(fetch(seed['url'],hp))
 text=hp.read_text(errors='replace') if hp.exists() else '';p=Parser();p.feed(text)
 get=lambda k,default='':p.meta.get(k,[default])[0]
 title=get('citation_title')
 if not title:
  m=re.search(r'<h[12][^>]*>(.*?)</h[12]>',text,re.S);title=re.sub('<[^>]+>','',m.group(1)).strip() if m else ''
 title=unescape(title)
 if norm(title)!=norm(seed['title']):raise ValueError(f'{key}: title mismatch {title!r}')
 authors=p.meta.get('citation_author',[])
 if not authors:raise ValueError(f'{key}: no authors from primary page')
 pdf=get('citation_pdf_url')
 if not pdf:
  candidates=[urljoin(seed['url'],x) for x in p.links if re.search(r'\.pdf(?:\?|$)|/pdf[?/]',x)]
  if candidates:pdf=candidates[0]
 if not pdf and '-Abstract-Conference.html' in seed['url']:
  pdf=seed['url'].replace('/hash/','/file/').replace('-Abstract-Conference.html','-Paper-Conference.pdf')
 if not pdf:raise ValueError(f'{key}: no PDF link')
 pdf=urljoin(seed['url'],pdf)
 date=get('citation_date') or get('citation_publication_date') or get('citation_online_date') or venue[-4:]
 date=date.replace('-','/');metadata_date=date;aid=get('citation_arxiv_id')
 if not aid and 'arxiv.org/abs/' in seed['url']:aid=seed['url'].rsplit('/',1)[-1]
 if not aid:date=re.search(r'20\d{2}',venue).group(0)
 file=ROOT/cat/f'{date[:4]}_{short}_{aid or key}.pdf';file.parent.mkdir(exist_ok=True)
 if not file.exists():
  temp=file.with_suffix('.part');attempts.append(fetch(pdf,temp))
  if temp.exists() and temp.read_bytes().startswith(b'%PDF-') and b'%%EOF' in temp.read_bytes()[-4096:]:temp.replace(file)
  elif temp.exists():temp.unlink()
 abstract=get('citation_abstract')
 for pattern in [r'<div[^>]*class="[^\"]*acl-abstract[^\"]*"[^>]*>.*?<span>(.*?)</span>',r'<div[^>]*class="abstract"[^>]*>(.*?)</div>',r'<p[^>]*class="paper-abstract"[^>]*>(.*?)</section>']:
  if abstract:break
  m=re.search(pattern,text,re.S)
  if m:abstract=re.sub(r'\s+',' ',unescape(re.sub('<[^>]+>',' ',m.group(1)))).strip()
 d=dict(arxiv=aid,short=short,category=cat,title=title,authors=authors,date=date,updated=get('citation_online_date'),venue=venue,venue_source=seed['url'],source=seed['url'],pdf_url=pdf,local_file=str(file.relative_to(ROOT)),priority=priority,note=note,abstract=abstract,metadata=p.meta,attempts=attempts,original_report_key=key,source_type='arxiv' if aid else 'conference',date_kind='首次公开日期' if aid else '正式发表日期（未另追溯预印本首发）',version_note='arXiv作者公开版本；正式会议归属以官方评论及会议记录核对' if aid else '会议官方页面链接的公开全文；作者信息取自该页面',citation_metrics=None)
 d['status']='已下载' if file.exists() else '未下载，需手动下载'
 if file.exists():d.update(bytes=file.stat().st_size,sha256=hashlib.sha256(file.read_bytes()).hexdigest())
 # arXiv acceptance evidence is retained rather than inferred from the report.
 d['comments']=re.findall(r'<td class="tablecell comments[^\"]*">(.*?)</td>',text,re.S)
 d['metadata_date']=metadata_date
 if not aid:d['date_kind']='正式会议年份；官方页面的更细日期另存metadata_date，不作为首发时间'
 (META/f'supplement_{key}.json').write_text(json.dumps(d,ensure_ascii=False,indent=2))
 print(key,short,d['status'],date,pdf,flush=True)
 return d

if __name__=='__main__':
 refs=json.loads(AUDIT.read_text())['references'];seeds=[s for s in refs if s['key'] in settings]
 errors=[]
 with ThreadPoolExecutor(max_workers=3) as pool:
  futures={pool.submit(run,s):s['key'] for s in seeds}
  for f in as_completed(futures):
   try:f.result()
   except Exception as e:errors.append((futures[f],str(e)));print('ERROR',futures[f],e,flush=True)
 (META/'supplement_errors.json').write_text(json.dumps(errors,ensure_ascii=False,indent=2))
