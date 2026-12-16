import csv, json, re, hashlib, logging
from pathlib import Path
from html import escape
from urllib.parse import quote
from collections import Counter
from pypdf import PdfReader

logging.getLogger('pypdf').setLevel(logging.ERROR)
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'00_清单与导读'; META=OUT/'元数据'
previous=json.loads((OUT/'文献数据库.json').read_text()) if (OUT/'文献数据库.json').exists() else []
identity=lambda d:d.get('arxiv') or d['source']
previous_ids={identity(d):d['id'] for d in previous}
formal={
 '2303.11366':('NeurIPS 2023','https://proceedings.neurips.cc/paper_files/paper/2023/hash/1b44b878bb782e6954cd888628510e90-Abstract-Conference.html'),
 '2304.03442':('UIST 2023','https://doi.org/10.1145/3586183.3606763'),
 '2305.10250':('AAAI 2024','https://ojs.aaai.org/index.php/AAAI/article/view/29946'),
 '2308.10144':('AAAI 2024','https://arxiv.org/abs/2308.10144'),
 '2309.02427':('TMLR 2024','https://arxiv.org/abs/2309.02427'),
 '2305.16291':('TMLR 2024；另有NeurIPS 2023 Workshop报告','https://yunfanj.com/'),
 '2310.10134':('COLM 2024','https://www.cis.upenn.edu/~ccb/publications/clin-continual-learning-from-interactions.pdf'),
 '2405.14831':('NeurIPS 2024','https://arxiv.org/abs/2405.14831'),
 '2502.14802':('ICML 2025','https://arxiv.org/abs/2502.14802'),
 '2502.12110':('NeurIPS 2025','https://proceedings.neurips.cc/paper_files/paper/2025/hash/19909c36f51abc4856b4560aff3d36d6-Abstract-Conference.html'),
 '2506.07398':('NeurIPS 2025','https://proceedings.neurips.cc/paper_files/paper/2025/hash/136a45cd9b841bf785625709a19c6508-Abstract-Conference.html'),
 '2506.06326':('EMNLP 2025','https://aclanthology.org/2025.emnlp-main.1318/'),
 '2409.07429':('ICML 2025','https://proceedings.mlr.press/v267/wang25bx.html'),
 '2410.10813':('ICLR 2025','https://proceedings.iclr.cc/paper_files/paper/2025/file/d813d324dbf0598bbdc9c8e79740ed01-Paper-Conference.pdf'),
 '2402.17753':('ACL 2024','https://aclanthology.org/2024.acl-long.747/'),
 '2506.21605':('Findings of ACL 2025','https://aclanthology.org/2025.findings-acl.989/'),
 '2508.19828':('ACL 2026','https://aclanthology.org/2026.acl-long.583/'),
 '2506.15841':('ICLR 2026','https://github.com/MIT-MI/MEM1'),
 '2507.02259':('ICLR 2026 Oral','https://openreview.net/forum?id=k5nIOvYGCL'),
 '2509.25140':('ICLR 2026','https://arxiv.org/abs/2509.25140'),
 '2512.18746':('ICML 2026','https://proceedings.mlr.press/v306/zhang26fa.html'),
 '2501.00663':('NeurIPS 2025','https://proceedings.neurips.cc/paper_files/paper/2025/hash/a4ca07aa108036f80cbb5b82285fd4b1-Abstract-Conference.html'),
 '2602.06052':('TMLR 2026-07','https://arxiv.org/abs/2602.06052'),
 '2605.06716':('Findings of ACL 2026','https://aclanthology.org/2026.findings-acl.2069/'),
 '2404.13501':('ACM TOIS 2025','https://doi.org/10.1145/3748302'),
 '2402.04624':('ICML 2024','https://github.com/wangyu-ustc/MemoryLLM'),
 '2407.12784':('NeurIPS 2024','https://github.com/AI-secure/AgentPoison'),
 '1410.3916':('ICLR 2015','https://arxiv.org/abs/1410.3916'),
 '1503.08895':('NeurIPS 2015','https://arxiv.org/abs/1503.08895'),
 '1901.02860':('ACL 2019','https://arxiv.org/abs/1901.02860'),
 '2005.11401':('NeurIPS 2020','https://arxiv.org/abs/2005.11401'),
 '2203.08913':('ICLR 2022','https://arxiv.org/abs/2203.08913'),
 '2210.03629':('ICLR 2023','https://arxiv.org/abs/2210.03629'),
}
rows=[]
for seed in csv.DictReader((OUT/'候选文献.tsv').open(),delimiter='\t'):
 d=json.loads((META/(seed['arxiv']+'.json')).read_text());d.update({k:seed[k] for k in ['category','short','venue','note','priority']})
 if d['arxiv'] in formal: d['venue'],d['venue_source']=formal[d['arxiv']]
 else: d['venue_source']=d['source']
 if d['venue'].startswith('arXiv'): d['venue']+='（正式发表未核实）'
 d['version_note']='arXiv公开版本；正式发表信息单列，引用前请核对正式版作者和页码'
 if d['arxiv']=='2609.34385': d['note']='JAM：保留原始历史与导航摘要，在请求到达后通过训练的Researcher构造证据上下文'
 if d['arxiv']=='2610.19366': d['note']='多模态智能体记忆综述；形成与表示、静态/动态/自演化管理两轴框架'
 mp=META/('metrics_'+d['arxiv']+'.json');d['citation_metrics']=json.loads(mp.read_text()) if mp.exists() else None
 rows.append(d)
for p in META.glob('legacy_*.json'):
 d=json.loads(p.read_text());d['venue_source']=d['source'];d['citation_metrics']=None
 if d['short']=='Soar':
  d['pdf_url']='https://ndownloader.figshare.com/files/12112646';d['version_note']='CMU存档的1987年作者技术报告AIP-9，与期刊论文对应；扫描件含前置页'
 elif d['short']=='DNC':
  d['pdf_url']='https://ora.ox.ac.uk/objects/uuid:dd8473bd-2d70-424d-881b-86d9c9c66b51/files/m3e245240c75381f2c3b847442dd4fcf1'
  d['version_note']='牛津大学标注的accepted manuscript；稿内题名为Symbolic Reasoning with Differentiable Neural Computers，正式发表题名见清单；含补充内容'
 else: d['version_note']='作者大学主页公开稿'
 rows.append(d)

for p in sorted(META.glob('supplement_P*.json')):
 d=json.loads(p.read_text())
 if not any(identity(d)==identity(r) for r in rows):rows.append(d)

for d in rows:
 p=ROOT/d['local_file']
 if p.exists():
  try:
   raw=p.read_bytes(); reader=PdfReader(p); first=reader.pages[0].extract_text() or ''
   d.update(status='已下载并通过PDF解析',pages=len(reader.pages),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),pdf_parse='通过',pdf_eof=b'%%EOF' in raw[-4096:])
   d['pdf_version_detected']=re.findall(r'arXiv:(\d{4}\.\d{4,5}v\d+)',first)
   metadata_key='supplement_'+d['original_report_key'] if d.get('original_report_key') else (d['arxiv'] or 'legacy_'+d['short'])
   (META/(metadata_key+'_firstpage.txt')).write_text(first)
  except Exception as e: d.update(status='PDF校验失败，需手动下载',validation_error=str(e))
 else: d['status']='未下载，需手动下载'
rows.sort(key=lambda d:(d['category'],d['date'],d['short']))
next_id=max([int(i[1:]) for i in previous_ids.values()]+[0])+1
for d in rows:
 if identity(d) in previous_ids:d['id']=previous_ids[identity(d)]
 else:d['id']=f'M{next_id:03}';next_id+=1

# Attach translated PDFs to the stable Mxxx records.  The translated files are
# produced by two external services and therefore live outside the source PDF
# tree; keep provider and relative path explicit so every aggregate index can
# link to the same artifact.
translation_root = ROOT/'翻译'
translated = {}
for p in sorted((translation_root/'01_hjfy').glob('*.pdf')):
 m = re.match(r'(M\d{3})_', p.name)
 if m: translated.setdefault(m.group(1), []).append(('hjfy.top', str(p.relative_to(ROOT))))
for p in sorted((translation_root/'02_doc2x').glob('**/*_translated.pdf')):
 stem = p.name[:-len('_translated.pdf')]
 for d in rows:
  source_stem = Path(d['local_file']).stem
  if stem == source_stem:
   translated.setdefault(d['id'], []).append(('doc2x', str(p.relative_to(ROOT))))
   break
trial_map = {'MemGPT_hjfy_中文.pdf':'M027', 'Soar_Episodic_2007_doc2x_中文.pdf':'M003'}
for name, mid in trial_map.items():
 p = ROOT/'翻译试用_2026-10-23'/name
 if p.exists(): translated.setdefault(mid, []).append(('试译', str(p.relative_to(ROOT))))
for d in rows:
 items = [{'provider': provider, 'path': path, 'link': '../'+quote(path)} for provider, path in translated.get(d['id'], [])]
 d['translations'] = items
 d['translation_status'] = '已生成译文PDF' if items else '待导出译文PDF'
translation_count = sum(bool(d['translations']) for d in rows)
# Remove only duplicate downloads created by the collector before dates were available.
kept={d['local_file'] for d in rows}
for p in ROOT.rglob('*.pdf'):
 if str(p.relative_to(ROOT)) not in kept and p.name.startswith('_'):p.unlink()

(OUT/'文献数据库.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
for d in rows:
 metadata_key='supplement_'+d['original_report_key'] if d.get('original_report_key') else (d['arxiv'] or 'legacy_'+d['short'])
 (META/(metadata_key+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2))
success=[d for d in rows if d['status'].startswith('已下载')];failed=[d for d in rows if d not in success]
header=f'''# 智能体记忆文献清单

调研日期：2026-10-20；翻译链接更新：2026-11-14。共 {len(rows)} 篇，已下载并解析 {len(success)} 篇，已有 {translation_count} 篇关联译文 PDF，仍有 {len(rows)-translation_count} 篇待导出。覆盖1987—2026年；本轮确认的最新首发为2026-10-14。按研究路线选择代表作，不声称穷尽所有论文。

文件名前的年份：arXiv条目采用首次公开日期，直接从正式会议论文集补录的条目采用正式发表日期（不推断更早的预印本首发）；会议/期刊信息另列。P0=主线必读，P1=重要扩展，P2=背景选读，优先级是调研判断，不是引用次数排名。带“正式发表未核实”的条目只确认公开预印本。Findings、Workshop与主会分别标注。既有编号保持稳定。

每条提供本地PDF、官方入口、版本说明和研究要点；完整作者与摘要见[文献数据库](文献数据库.json)，可导入文献管理器的条目见[参考文献](参考文献.bib)。作者取自下载时的arXiv或会议官方页面；公开稿作者可能与正式会议版本不同。本轮对照用户原调研补充13篇，详见[补录记录](补录记录_2026-10-20.md)。

引用次数采用Crossref单一DOI记录的is-referenced-by-count，统计于2026-10-20；覆盖不全且不合并预印本，空缺不代表零引用。Semantic Scholar与OpenAlex接口本轮限流，未编造统一口径的引用排名。

'''
lines=[header]
for cat in sorted({d['category'] for d in rows}):
 lines += ['## '+cat.split('_',1)[1]+'\n','|编号 / 优先级|文献与作者|日期 / 发表信息|研究要点|下载状态与来源|\n|---|---|---|---|---|']
 for d in rows:
  if d['category']!=cat:continue
  authors='; '.join(d['authors'][:3])+(' et al.' if len(d['authors'])>3 else '')
  local='../'+quote(d['local_file']); count=d.get('citation_metrics');c=''
  if count and count.get('count') is not None:c=f"<br>Crossref: {count['count']}（[记录](https://doi.org/{count['doi']})）"
  trans='<br>'.join(f"[译文PDF·{escape(provider)}]({quote(path) if path.startswith('http') else '../'+quote(path)})" for provider, path in [(x['provider'], x['path']) for x in d['translations']])
  links=f"{d['status']}"+(f" · [本地PDF]({local})（{d['pages']}页）" if d in success else '')+f"<br>[官方入口]({d['source']}) · [PDF直链]({d['pdf_url']})"+(f"<br>{trans}" if trans else '<br>译文PDF：待导出')
  lines += [f"|{d['id']} / {d['priority']}|**{d['title']}**<br>{authors}{c}|{d['date']}<br>[{d['venue']}]({d['venue_source']})|{d['note']}|{links}|"]
 lines += ['\n']
lines += ['## 需要手动下载\n']
if not failed:lines += [f'本轮{len(rows)}篇均已成功保存并通过PDF结构解析，无需手动补下载。\n']
for d in failed:lines += [f"- {d['title']}：{d['status']}。[入口]({d['source']})，[下载]({d['pdf_url']})。"]
lines += ['\n## 版本与归档说明\n']
for d in rows:
 if not d['arxiv'] or d.get('original_report_key'):lines += [f"- {d['title']}：{d['version_note']}。"]
lines += ['\n- 其他PDF主要为arXiv公开稿；列出的正式会议/期刊不意味着本地文件就是出版商排版版。原始元数据、下载错误记录、SHA-256与解析结果保存在元数据目录和文献数据库中。\n- 下载成功只表示全文已归档与文件可解析，不表示已逐页精读或复现论文实验。\n']
(OUT/'文献清单.md').write_text('\n'.join(lines))

bib=[];ris=[]
for d in rows:
 key=(d['arxiv'] or d['short']).replace('.','').replace('_','')
 fields={'title':'{'+d['title']+'}','author':' and '.join(d['authors']),'year':d['date'][:4],'url':d['source'],'note':d['venue']+'; '+d['version_note'],'file':str(ROOT/d['local_file'])}
 if d['translations']: fields['translation'] = '; '.join(str(ROOT/x['path']) for x in d['translations'])
 if d['arxiv']:fields.update(eprint=d['arxiv'],archivePrefix='arXiv')
 official=d.get('source_type')=='conference'
 if official:
  fields['booktitle']=d.get('metadata',{}).get('citation_conference_title',[d['venue']])[0]
  doi=d.get('metadata',{}).get('citation_doi',[''])[0]
  if doi:fields['doi']=doi
 bib += [('@inproceedings' if official else '@misc')+'{agentmemory'+key+',\n'+',\n'.join('  '+k+' = {'+v.replace('&',r'\&')+'}' for k,v in fields.items())+'\n}\n']
 ris_note=d['venue']+'; '+d['version_note']+(('; 译文PDF: ' + '; '.join(str(ROOT/x['path']) for x in d['translations'])) if d['translations'] else '')
 ris+=['TY  - '+('CONF' if official else 'RPRT'),'ID  - '+d['id'],'TI  - '+d['title']]+['AU  - '+a for a in d['authors']]+['PY  - '+d['date'][:4],'UR  - '+d['source'],'N1  - '+ris_note,'ER  - ','']
(OUT/'参考文献.bib').write_text('\n'.join(bib));(OUT/'参考文献.ris').write_text('\n'.join(ris))
# A plain offline reading index, with no remote dependencies.
parts=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>智能体记忆文献清单</title><style>body{font:16px/1.7 system-ui;max-width:1150px;margin:40px auto;padding:0 24px;color:#17253b}table{border-collapse:collapse;width:100%}td,th{padding:12px;border-bottom:1px solid #ddd;text-align:left;vertical-align:top}small{color:#526276}a{color:#1258a0}input{font:inherit;padding:10px;width:70%}tr.hide{display:none}</style><h1>智能体记忆文献清单</h1>',f'<p>2026-11-14 · {len(rows)}篇 · {len(success)}篇已下载 · {translation_count}篇已有译文PDF · 按方向分类，可离线使用。<a href="研究脉络与阅读建议.md">中文导读</a> · <a href="参考文献.bib">BibTeX</a></p><p><input id="q" placeholder="筛选题名、作者、方向、会议或关键词"></p><table><thead><tr><th>编号/方向</th><th>文献</th><th>年份/来源</th><th>文件与译文</th></tr></thead><tbody>']
for d in rows:
 trans_html='<br>'.join(f'<a href="{escape("../"+path)}">译文PDF·{escape(provider)}</a>' for provider, path in [(x['provider'], x['path']) for x in d['translations']]) or '<small>译文PDF：待导出</small>'
 parts += [f'<tr><td>{d["id"]} · {d["priority"]}<br><small>{escape(d["category"].split("_",1)[1])}</small></td><td><b>{escape(d["title"])}</b><br><small>{escape("; ".join(d["authors"][:3]))}</small><p>{escape(d["note"])}</p></td><td>{escape(d["date"])}<br><a href="{escape(d["venue_source"])}">{escape(d["venue"])}</a></td><td><a href="../{quote(d["local_file"])}">本地PDF</a><br>{trans_html}<br><a href="{escape(d["source"])}">官方入口</a><br><small>{escape(d["status"])}</small></td></tr>']
parts+=['</tbody></table><script>document.querySelector("#q").addEventListener("input",e=>{let q=e.target.value.toLowerCase();document.querySelectorAll("tbody tr").forEach(r=>r.classList.toggle("hide",!r.textContent.toLowerCase().includes(q)))})</script></html>']
(OUT/'文献清单.html').write_text('\n'.join(parts))
(ROOT/'README.md').write_text(f'# 智能体记忆文献库\n\n2026-11-14整理，共{len(rows)}篇，已下载{len(success)}篇，已有{translation_count}篇译文PDF。\n\n- [文献清单（含逐篇译文链接）](00_清单与导读/文献清单.md)\n- [可筛选的本地阅读索引（含译文链接）](00_清单与导读/文献清单.html)\n- [文献数据库 JSON](00_清单与导读/文献数据库.json)\n- [翻译总记录](翻译/00_记录/翻译总记录_2026-10-25.md)\n- [研究脉络与阅读建议](00_清单与导读/研究脉络与阅读建议.md)\n- [本轮补录记录](00_清单与导读/补录记录_2026-10-20.md)\n- [BibTeX](00_清单与导读/参考文献.bib) / [RIS](00_清单与导读/参考文献.ris)\n\n子目录按研究主题划分。arXiv文件名年份为首次公开年，会议直接补录条目采用正式发表年；具体日期口径及版本见清单。\n')
print(json.dumps({'records':len(rows),'downloaded':len(success),'manual':len(failed),'categories':dict(Counter(d['category'] for d in rows))},ensure_ascii=False,indent=2))
