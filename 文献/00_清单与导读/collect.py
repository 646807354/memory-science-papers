#!/usr/bin/env python3
"""Download public primary sources; preserve metadata and log all attempts."""
import csv, json, re, subprocess, hashlib, time
from pathlib import Path
from html.parser import HTMLParser
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[1]
META = ROOT / "00_清单与导读" / "元数据"
META.mkdir(parents=True, exist_ok=True)

class MetaParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.data = {}
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and a.get("name", "").startswith("citation_"):
            self.data.setdefault(a["name"], []).append(a.get("content", ""))

def fetch(url, path):
    r = subprocess.run(["curl", "-L", "--fail", "--silent", "--show-error",
                        "--retry", "1", "--connect-timeout", "15", "--max-time", "90",
                        url, "-o", str(path)], capture_output=True, text=True)
    return {"url": url, "returncode": r.returncode, "error": r.stderr[-1500:]}

def collect(row):
    aid = row["arxiv"]
    row["source"] = "https://arxiv.org/abs/" + aid
    hp = META / (aid + ".html")
    row["attempts"] = []
    if not hp.exists() or 'name="citation_title"' not in hp.read_text(errors="replace"):
        row["attempts"].append(fetch(row["source"], hp))
    text = hp.read_text(errors="replace") if hp.exists() else ""
    p = MetaParser()
    p.feed(text)
    row["metadata"] = p.data
    row["title"] = p.data.get("citation_title", [""])[0]
    row["authors"] = p.data.get("citation_author", [])
    row["date"] = p.data.get("citation_date", [""])[0]
    row["updated"] = p.data.get("citation_online_date", [""])[0]
    row["abstract"] = p.data.get("citation_abstract", [""])[0]
    row["comments"] = re.findall(r'<td class="tablecell comments[^"]*">(.*?)</td>', text, re.S)
    row["journal_ref"] = re.findall(r'<td class="tablecell jref[^"]*">(.*?)</td>', text, re.S)
    row["versions"] = re.findall(r'\[v(\d+)\]', text)
    row["pdf_url"] = "https://arxiv.org/pdf/" + aid
    target = ROOT / row["category"] / (row["date"][:4] + "_" + row["short"] + "_" + aid + ".pdf")
    target.parent.mkdir(parents=True, exist_ok=True)
    row["local_file"] = str(target.relative_to(ROOT))
    if target.exists() and target.read_bytes().startswith(b"%PDF-"):
        pass
    else:
        tmp = target.with_suffix(".part")
        row["attempts"].append(fetch(row["pdf_url"], tmp))
        if tmp.exists() and tmp.read_bytes().startswith(b"%PDF-"):
            tmp.replace(target)
        elif tmp.exists():
            tmp.unlink()
    if target.exists():
        data = target.read_bytes()
        row["status"] = "已下载"
        row["bytes"] = len(data)
        row["sha256"] = hashlib.sha256(data).hexdigest()
        row["pdf_eof"] = b"%%EOF" in data[-4096:]
    else:
        row["status"] = "下载失败，需手动下载"
    (META / (aid + ".json")).write_text(json.dumps(row, ensure_ascii=False, indent=2))
    return row

if __name__ == "__main__":
    rows = list(csv.DictReader((ROOT / "00_清单与导读/候选文献.tsv").open(), delimiter="\t"))
    with ThreadPoolExecutor(max_workers=3) as pool:
        for future in as_completed([pool.submit(collect, r) for r in rows]):
            r = future.result()
            print(r["arxiv"], r["status"], r["title"], flush=True)
