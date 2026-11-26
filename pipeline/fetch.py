"""Download raw metadata and cache every response on disk.

Sources:
  nber   - NBER working papers, from OpenAlex (CC0)
  arxiv  - arXiv econ listing, from arXiv OAI-PMH (CC0 metadata)
  arxoa  - OpenAlex records for the arXiv papers (authors, institutions, references)

Every response is saved under data/raw/ keyed by a hash of its URL, so a rerun
never fetches the same page twice. The OpenAlex key, if any, is read from .env
and is never written into the cache key or to disk.
"""
import gzip, hashlib, json, os, sys, time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OA = "https://api.openalex.org/works"
NBER_SOURCE = "S2809516038"
FIELDS = ("id,doi,title,publication_date,type,language,abstract_inverted_index,"
          "authorships,referenced_works,cited_by_count,primary_topic,locations,ids")


def env(key):
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            if line.startswith(key + "="):
                return line.split("=", 1)[1].strip() or None
    return os.environ.get(key)


def cached_get(url, sub, sleep=0.0, params_secret=None, text=False):
    """GET url once; return the cached body on every later call."""
    path = RAW / sub / (hashlib.sha1(url.encode()).hexdigest() + ".gz")
    if path.exists():
        return gzip.open(path, "rt", encoding="utf8").read()
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(6):
        r = requests.get(url, params=params_secret or {}, timeout=120,
                         headers={"User-Agent": "cleaner-floors-research/0.1"})
        if r.status_code == 200:
            break
        wait = int(r.headers.get("Retry-After", 0) or 0) or 10 * (attempt + 1)
        print(f"  {r.status_code}, waiting {wait}s", file=sys.stderr)
        time.sleep(wait)
    else:
        r.raise_for_status()
    with gzip.open(path, "wt", encoding="utf8") as f:
        f.write(r.text)
    time.sleep(sleep)
    return r.text


def oa_key():
    k = env("OPENALEX_API_KEY")
    return {"api_key": k} if k else None


def fetch_nber():
    # One query per year keeps each result set under 10,000, so plain page=
    # paging works without an API key (cursor paging needs one).
    for year in range(2015, 2027):
        page, n = 1, 0
        while True:
            url = (f"{OA}?filter=primary_location.source.id:{NBER_SOURCE},"
                   f"publication_year:{year}&select={FIELDS}&per_page=200&page={page}")
            d = json.loads(cached_get(url, "openalex_nber", params_secret=oa_key()))
            n += len(d["results"])
            print(f"nber {year}: {n} / {d['meta']['count']}", end="\r")
            if not d["results"] or n >= d["meta"]["count"]:
                break
            page += 1
        print()


def fetch_arxiv():
    base = "https://oaipmh.arxiv.org/oai"
    url = f"{base}?verb=ListRecords&set=econ&metadataPrefix=arXiv&from=2017-01-01"
    pages = 0
    while url:
        body = cached_get(url, "arxiv_oai", sleep=3.5)
        pages += 1
        tok = body.split("<resumptionToken", 1)
        token = tok[1].split(">", 1)[1].split("<", 1)[0] if len(tok) > 1 else ""
        print(f"arxiv: page {pages}", end="\r")
        url = f"{base}?verb=ListRecords&resumptionToken={token}" if token else None
    print()


def arxiv_ids():
    import re
    ids = set()
    for p in (RAW / "arxiv_oai").glob("*.gz"):
        ids.update(re.findall(r"<id>([^<]+)</id>", gzip.open(p, "rt", encoding="utf8").read()))
    return sorted(ids)


def fetch_arxiv_openalex():
    ids = arxiv_ids()
    for i in range(0, len(ids), 50):
        dois = "|".join(f"10.48550/arxiv.{x}" for x in ids[i:i + 50])
        url = f"{OA}?filter=doi:{dois}&select={FIELDS}&per_page=100"
        cached_get(url, "openalex_arxiv", params_secret=oa_key())
        print(f"arxiv->openalex: {min(i + 50, len(ids))} / {len(ids)}", end="\r")
    print()


if __name__ == "__main__":
    steps = sys.argv[1:] or ["nber", "arxiv", "arxoa"]
    for s in steps:
        {"nber": fetch_nber, "arxiv": fetch_arxiv, "arxoa": fetch_arxiv_openalex}[s]()
