import json,re,hashlib,unicodedata
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import unquote,urlparse

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'00_清单与导读';PROJECT=ROOT.parent
rows=json.loads((OUT/'文献数据库.json').read_text())
new=sorted([d for d in rows if d.get('original_report_key')],key=lambda d:d['original_report_key'])
audit_path=PROJECT/'调研/原调研文献覆盖核对_2026-10-20.json'
audit=json.loads(audit_path.read_text())
norm=lambda t:re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',t).lower())
bytitle={norm(d['title']):d for d in rows}
baseline={'library_records':68,'total_references':25,'included':12,'missing':13}
for r in audit['references']:
 d=bytitle.get(norm(r['title']));r['library_id']=d['id'] if d else None
 r['downloaded']=bool(d and d['status'].startswith('已下载'))
 if d:r['local_file']=d['local_file']
audit.update(previous_state=baseline,library_records=len(rows),included=sum(r['library_id'] is not None for r in audit['references']),missing=sum(r['library_id'] is None for r in audit['references']),supplemented_count=len(new),updated='2026-10-20')
assert len(new)==13 and audit['included']==25 and audit['missing']==0
assert hashlib.sha256(Path(audit['source_file']).read_bytes()).hexdigest()==audit['source_sha256']
audit_path.write_text(json.dumps(audit,ensure_ascii=False,indent=2))

lines=['# 原调研文献覆盖核对（补录后）','','更新日期：2026-10-20。','',f"对照原文：[智能体记忆系统研究意义调研_2026-10-12.md](<{audit['source_file']}>)。",'',
'## 当前结论','','原文明确列出的25篇论文现已全部收录，并有可解析的本地PDF。原文21篇正式会议论文、3篇补充文献和LoCoMo均已覆盖。现有文献库由68篇增至81篇；本轮新增13篇，无需手动下载。','',
'|状态|文献库规模|原文已覆盖|原文未覆盖|','|---|---:|---:|---:|','|补录前|68|12 / 25|13|','|补录后|81|25 / 25|0|','',
'“覆盖”指同一论文已有独立条目和全文归档，不表示所有正文均已精读或实验已复现。原Obsidian文档保持原样，SHA-256与补录前计数保存在配套JSON中。','',
'## 逐条对应','','|原文编号|论文|文献库编号|状态与全文|','|---|---|---|---|']
newkeys={d['original_report_key'] for d in new}
for r in audit['references']:
 d=bytitle[norm(r['title'])];status='本轮新增' if r['key'] in newkeys else '原已收录'
 lines.append(f"|{r['key']}|{d['title']}|{d['id']}|{status} · [PDF](<{ROOT}/{d['local_file']}>)|")
lines+=['','## 本轮补充内容','','补入了RMM、MINJA、MemoryAgentBench、MemGen、Memory-T1、Memento、StratMem-Bench、MemoryArena、AMA-Bench、Structurally Aligned Subtask-Level Memory、A-MemGuard、PlugMem和LightMem。','',f'[完整补录记录](<{OUT}/补录记录_2026-10-20.md>)列出来源、会议、页数和本地文件。研究路线衔接见[研究脉络与阅读建议](<{OUT}/研究脉络与阅读建议.md>)第8节。','',
'## 范围与版本说明','','原报告重复引用的PDF、HTML和会议页面按同一论文去重。HippoRAG 2、MemoryOS和LoCoMo按对应正式题名匹配；相似名称的不同论文分别保留。','',
'新增论文的题名、作者及全文链接取自会议官方页面或arXiv。MemGen与Memory-T1保存arXiv公开稿，ICLR 2026归属另有OpenReview正式PDF记录。其余11篇通过会议官方页面下载。会议页面的在线元数据日期可能晚于会议年份，因此这类新增条目按会议年份归档，不把页面日期推断为最早首发日期。','',
'此处25/25指原文编号论文清单；产品定价、客户案例、云平台文档及原项目架构不是论文条目，不在本轮下载范围。']
(PROJECT/'调研/原调研文献覆盖核对_2026-10-20.md').write_text('\n'.join(lines)+'\n')

lines=['# 文献补录记录：原调研中缺失的13篇','','补录日期：2026-10-20。文献库由68篇增加至81篇。本轮13篇全部下载并通过PDF结构解析；原有M001—M068编号保持不变。','',
'|原文编号|当前编号|文献|会议|下载与页数|','|---|---|---|---|---|']
for d in new:
 lines.append(f"|{d['original_report_key']}|{d['id']}|**{d['short']}**<br>{d['title']}|[{d['venue']}]({d['venue_source']})|[本地PDF](<{ROOT}/{d['local_file']}>) · {d['pages']}页|")
lines+=['','## 同步更新的文件','','- 文献清单（Markdown及可筛选HTML）、文献数据库JSON、BibTeX、RIS及文献目录README。','- 中文导读新增第8节，说明13篇论文与现有阅读路线的关系。','- 原调研覆盖核对报告及JSON更新为25/25已覆盖，并保留补录前12/25的计数。','- 校验报告更新为81篇全文，记录文件大小、页数、哈希和本地链接检查结果。','',
'## 归档与版本','','- 新增“11_多模态与主动记忆”目录保存Memento，其余论文归入既有相关主题。','- 11篇保存会议官方入口链接的公开全文；MemGen和Memory-T1保存arXiv公开稿，并另列正式会议证据。','- 对直接从会议论文集补录的条目，日期采用会议年份；原页面的细日期保存在metadata_date，不当作更早预印本的首发时间。','- 所有新增论文均保存官方页面快照、完整作者、摘要、来源及下载记录。结构检查不等于已完成全部论文实验复现。','',
'## 需要手动处理的条目','','无。本轮13篇均成功下载。']
(OUT/'补录记录_2026-10-20.md').write_text('\n'.join(lines)+'\n')

class Links(HTMLParser):
 def __init__(self):super().__init__();self.links=[]
 def handle_starttag(self,t,a):
  if t=='a':self.links.append(dict(a).get('href',''))
parser=Links();parser.feed((OUT/'文献清单.html').read_text());broken=[]
for href in parser.links:
 if href and not urlparse(href).scheme and not (OUT/unquote(href)).exists():broken.append(href)
assert not broken,broken
assert len(rows)==81 and len({d['sha256'] for d in rows})==81
assert all((ROOT/d['local_file']).exists() and d.get('pdf_eof') and d.get('pdf_parse')=='通过' for d in rows)
for r in audit['references']:
 if r['key'] not in newkeys:assert int(r['library_id'][1:])<=68
bib=(OUT/'参考文献.bib').read_text();ris=(OUT/'参考文献.ris').read_text()
assert len(re.findall(r'^@(?:misc|inproceedings)\{',bib,re.M))==81
assert len(re.findall(r'^TY  - ',ris,re.M))==81
report={'date':'2026-10-20','records':81,'unique_pdf_hashes':81,'parsed_pdfs':81,'manual_downloads':0,'supplemented_records':13,'original_report_references_covered':'25/25','broken_local_html_links':broken,'bibtex_entries':81,'ris_entries':81,'total_bytes':sum(d['bytes'] for d in rows),'note':'81篇PDF结构和头尾完整性通过；既有编号保持稳定，未逐页精读或复现全部实验'}
(OUT/'校验报告.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False,indent=2))
