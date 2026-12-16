import json, hashlib
from pathlib import Path
from collect import ROOT, META, fetch

rows = [
 dict(short="Soar", title="SOAR: An architecture for general intelligence", date="1987", authors=["Laird, John E.", "Newell, Allen", "Rosenbloom, Paul S."], venue="Artificial Intelligence 1987", priority="P1",
      note="认知架构历史起点之一；工作记忆、长期知识与组块学习，不宣称是全部智能体记忆的唯一开山之作",
      source="https://doi.org/10.1016/0004-3702(87)90050-6",
      pdf_url="https://ndownloader.figshare.com/files/12112646"),
 dict(short="Soar_Episodic_2004", title="A Cognitive Model of Episodic Memory Integrated With a General Cognitive Architecture", date="2004", authors=["Nuxoll, Andrew", "Laird, John E."], venue="ICCM 2004", priority="P1",
      note="将编码、存储、检索和使用四阶段接入Soar；直接的情景记忆历史前驱",
      source="https://web.eecs.umich.edu/~soar/sitemaker/docs/pubs/nuxoll-2004-ICCM-epmem.pdf",
      pdf_url="https://web.eecs.umich.edu/~soar/sitemaker/docs/pubs/nuxoll-2004-ICCM-epmem.pdf"),
 dict(short="Soar_Episodic_2007", title="Extending Cognitive Architecture with Episodic Memory", date="2007", authors=["Nuxoll, Andrew M.", "Laird, John E."], venue="AAAI 2007", priority="P0",
      note="通用认知智能体中情景记忆的设计空间与功能验证",
      source="https://web.eecs.umich.edu/~soar/sitemaker/docs/pubs/AAAI2007_NuxollLaird_ver14%28final%29.pdf",
      pdf_url="https://web.eecs.umich.edu/~soar/sitemaker/docs/pubs/AAAI2007_NuxollLaird_ver14%28final%29.pdf"),
 dict(short="DNC", title="Hybrid computing using a neural network with dynamic external memory", date="2016", authors=["Graves, Alex", "Wayne, Greg", "Reynolds, Malcolm", "Harley, Tim", "Danihelka, Ivo", "Grabska-Barwińska, Agnieszka", "Gómez Colmenarejo, Sergio", "Grefenstette, Edward", "Ramalho, Tiago", "Agapiou, John", "Puigdomènech Badia, Adrià", "Hermann, Karl Moritz", "Zwols, Yori", "Ostrovski, Georg", "Cain, Adam", "King, Helen", "Summerfield, Christopher", "Blunsom, Phil", "Kavukcuoglu, Koray", "Hassabis, Demis"], venue="Nature 2016", priority="P1",
      note="可微神经计算机，神经控制器与可读写外部矩阵结合",
      source="https://doi.org/10.1038/nature20101",
      pdf_url="https://ora.ox.ac.uk/objects/uuid:dd8473bd-2d70-424d-881b-86d9c9c66b51/files/m3e245240c75381f2c3b847442dd4fcf1")
]
for r in rows:
    r.update(category="01_历史基础与神经记忆", arxiv="", updated="", abstract="", comments=[], journal_ref=[], versions=[])
    path = ROOT / r["category"] / (r["date"]+"_"+r["short"]+".pdf")
    tmp = path.with_suffix(".part")
    r["attempts"]=[fetch(r["pdf_url"], tmp)]
    if tmp.exists() and tmp.read_bytes().startswith(b"%PDF-"):
        tmp.replace(path)
    elif tmp.exists():
        tmp.unlink()
    r["local_file"]=str(path.relative_to(ROOT))
    r["status"]="已下载" if path.exists() else "下载失败，需手动下载"
    if path.exists():
        data=path.read_bytes()
        r.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), pdf_eof=b"%%EOF" in data[-4096:])
    (META/("legacy_"+r["short"]+".json")).write_text(json.dumps(r, ensure_ascii=False, indent=2))
    print(r["short"], r["status"], flush=True)
