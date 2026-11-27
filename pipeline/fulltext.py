"""Fetch arXiv PDFs and keep only the introduction as text.

Usage:
  python pipeline/fulltext.py --limit 20

arXiv only: NBER's terms forbid automated download (docs/data_access.md).
One request every 3.5 seconds via export.arxiv.org, as arXiv asks for scripts.
The PDF is read in memory and never saved; only the introduction text is cached
in data/cache/intro/<arxiv_id>.txt (local, git-ignored, never published).
"""
import argparse, hashlib, io, re, time
from pathlib import Path
import pandas as pd
import requests
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "cache" / "intro"
UA = {"User-Agent": "cfdc-research-pilot (academic, non-commercial)"}
MAX_WORDS = 2500  # fits the 8k-token context with the codebook

# Heading that starts the introduction, and headings that end it.
START = re.compile(r"^\s*(?:1\.?|I\.?)?\s*Introduction\b", re.I | re.M)
END = re.compile(r"^\s*(?:2\.?|II\.?)\s+[A-Z][^\n]{2,80}$|^\s*(?:Literature Review|Related Literature|Background|Model|Data|The Model)\s*$", re.M)


def intro_from_text(text):
    m = START.search(text)
    if not m:
        return None, "no_intro_heading"
    body = text[m.end():]
    e = END.search(body, 200)
    status = "ok" if e else "no_end_heading"
    body = body[: e.start()] if e else body
    words = body.split()
    if len(words) > MAX_WORDS:
        status += "_truncated"
    return " ".join(words[:MAX_WORDS]), status


def fetch(arxiv_id):
    out = CACHE / f"{arxiv_id}.txt"
    if out.exists():
        return "cached"
    r = requests.get(f"https://export.arxiv.org/pdf/{arxiv_id}", headers=UA, timeout=120)
    time.sleep(3.5)
    if r.status_code != 200 or not r.content.startswith(b"%PDF"):
        return f"http_{r.status_code}"
    reader = PdfReader(io.BytesIO(r.content))
    text = "\n".join((p.extract_text() or "") for p in reader.pages[:12])
    intro, status = intro_from_text(text)
    if intro:
        out.write_text(intro)
    (CACHE / f"{arxiv_id}.status").write_text(f"{status}\t{len(reader.pages)}\t{len(text.split())}")
    return status


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int)
    a = p.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(ROOT / "data" / "interim" / "papers.parquet", columns=["arxiv_id", "source"])
    ids = df[df.source == "arXiv"].arxiv_id.dropna()
    ids = sorted(ids, key=lambda s: hashlib.md5(s.encode()).hexdigest())  # spread over years
    if a.limit:
        ids = ids[: a.limit]
    stats = {}
    for i, aid in enumerate(ids, 1):
        try:
            s = fetch(aid)
        except Exception as e:
            s = "error"
            print(aid, e)
        stats[s] = stats.get(s, 0) + 1
        print(i, aid, s, flush=True)
    print(stats)
