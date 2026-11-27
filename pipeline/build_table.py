"""Turn the cached raw downloads into one paper-level table: data/interim/papers.parquet.

One row per paper. Abstract text is kept only in this local, git-ignored file.
"""
import gzip, json, re
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "interim"
ENGLISH = {"US", "GB", "IE", "CA", "AU", "NZ"}  # decision D-10


def abstract(inv):
    if not inv:
        return None
    pos = {i: w for w, idx in inv.items() for i in idx}
    return " ".join(pos[i] for i in sorted(pos))


def oa_rows(sub):
    for p in sorted((RAW / sub).glob("*.gz")):
        yield from json.loads(gzip.open(p, "rt", encoding="utf8").read())["results"]


def paper_row(w, source):
    auths = w.get("authorships") or []
    first = auths[0] if auths else {}
    fc = (first.get("countries") or [None])[0]
    topic = w.get("primary_topic") or {}
    return dict(
        openalex_id=w["id"].rsplit("/", 1)[-1], source=source, doi=w.get("doi"),
        title=w.get("title"), date=w.get("publication_date"), language=w.get("language"),
        abstract=abstract(w.get("abstract_inverted_index")),
        author_ids=[a["author"]["id"].rsplit("/", 1)[-1] for a in auths if a.get("author", {}).get("id")],
        n_authors=len(auths),
        first_author_country=fc,
        first_author_english=(fc in ENGLISH) if fc else None,
        countries=sorted({c for a in auths for c in (a.get("countries") or [])}),
        references=[r.rsplit("/", 1)[-1] for r in (w.get("referenced_works") or [])],
        cited_by=w.get("cited_by_count"),
        subfield=(topic.get("subfield") or {}).get("display_name"),
        field=(topic.get("field") or {}).get("display_name"),
    )


def arxiv_meta():
    """arXiv id -> (v1 date, primary category) from the OAI-PMH 'arXiv' format."""
    meta = {}
    for p in (RAW / "arxiv_oai").glob("*.gz"):
        body = gzip.open(p, "rt", encoding="utf8").read()
        for rec in body.split("<arXiv ")[1:]:
            aid = re.search(r"<id>([^<]+)</id>", rec).group(1)
            created = re.search(r"<created>([^<]+)</created>", rec)
            cats = re.search(r"<categories>([^<]+)</categories>", rec)
            meta[aid] = (created.group(1) if created else None,
                         cats.group(1).split()[0] if cats else None)
    return meta


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [paper_row(w, "NBER") for w in oa_rows("openalex_nber")]
    am = arxiv_meta()
    for w in oa_rows("openalex_arxiv"):
        r = paper_row(w, "arXiv")
        aid = (w.get("doi") or "").lower().split("arxiv.", 1)[-1]
        created, primary = am.get(aid, (None, None))
        # D-09: date of first appearance. In the OAI 'arXiv' format <created> can be the date of
        # a later version, so the ID's YYMM (the v1 submission month) is authoritative; the
        # exact day from <created> is kept only when it falls in that same month (D-19).
        m = re.match(r"^(\d{2})(\d{2})\.\d{4,5}$", aid)
        v1_month = f"20{m.group(1)}-{m.group(2)}" if m else None
        if v1_month:
            date = created if created and created.startswith(v1_month) else v1_month + "-15"
        else:
            date = created or r["date"]
        r.update(arxiv_id=aid, date=date, arxiv_primary=primary)
        rows.append(r)
    df = pd.DataFrame(rows).drop_duplicates("openalex_id")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df[df["date"] >= "2015-01-01"]
    df = df[~((df.source == "arXiv") & ~df.arxiv_primary.fillna("").str.startswith("econ."))]
    # D-01 periods
    df["period"] = pd.cut(df["date"], [pd.Timestamp("2000-01-01"), pd.Timestamp("2022-12-01"),
                                       pd.Timestamp("2023-03-01"), pd.Timestamp("2100-01-01")],
                          labels=["pre", "buffer", "post"], right=False)
    df.to_parquet(OUT / "papers.parquet", index=False)
    print(df.groupby(["source", df.date.dt.year]).size().unstack(0).to_string())
    print("with abstract:", df.abstract.notna().mean().round(3))


if __name__ == "__main__":
    main()
