"""Fetch OpenAlex author records (publication counts by year and research topics).

Used only to build aggregate team measures (career stage, field mix). Author-level
data stay in the local, git-ignored cache and are never published.
Cost: one list call per 50 authors, $0.0001 each (~$0.05 for ~24k authors).
"""
import json
from pathlib import Path
from urllib.parse import urlencode
import pandas as pd
from fetch import cached_get, oa_key

ROOT = Path(__file__).resolve().parents[1]


def main():
    d = pd.read_parquet(ROOT / "data" / "interim" / "papers.parquet", columns=["author_ids"])
    ids = sorted({a for l in d.author_ids for a in l})
    rows = []
    for i in range(0, len(ids), 50):
        q = {"filter": "openalex_id:" + "|".join(ids[i:i + 50]), "per_page": 50,
             "select": "id,counts_by_year,topics,works_count"}
        body = cached_get("https://api.openalex.org/authors?" + urlencode(q), "openalex_authors",
                          sleep=0.1, params_secret=oa_key())
        for a in json.loads(body)["results"]:
            years = [c["year"] for c in a["counts_by_year"] if c["works_count"] > 0]
            fields = {}
            for t in a["topics"] or []:
                f = t["field"]["display_name"]
                fields[f] = fields.get(f, 0) + t["count"]
            rows.append({"author_id": a["id"].rsplit("/", 1)[-1], "first_year": min(years) if years else None,
                         "works_count": a["works_count"], "fields": json.dumps(fields)})
        if (i // 50) % 50 == 0:
            print(i + 50, "/", len(ids), flush=True)
    out = ROOT / "data" / "interim" / "authors.parquet"
    pd.DataFrame(rows).to_parquet(out, index=False)
    print(len(rows), "authors ->", out)


if __name__ == "__main__":
    main()
