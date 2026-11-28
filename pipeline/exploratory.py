"""Exploratory questions added after the pre-registration (not hypotheses H1-H7).

E1  Team size: authors per paper and the share of solo-authored papers.
E2  Fields: the same before/after contrasts within broad fields.

Aggregates only. Writes site/data/exploratory.json.
"""
import json
import pandas as pd
from analyze import ROOT, boot_diff, trend_gap, rnd

FIELD_MIN = 150  # need this many papers in both periods to report a field


def nber_field(s):
    # OpenAlex subfield of the paper's primary topic, grouped into a few broad areas.
    return {"Finance": "Finance", "Education": "Education",
            "Public Health, Environmental and Occupational Health": "Health",
            "Demography": "Demography and gender", "Gender Studies": "Demography and gender",
            "Sociology and Political Science": "Political economy and society",
            "Political Science and International Relations": "Political economy and society",
            }.get(s, "General economics" if s in ("Economics and Econometrics",
                  "General Economics, Econometrics and Finance") else "Other")


JUNIOR_MAX_AGE = 5  # D-20: junior = first publication at most 5 years before the paper's year


def careers_and_skills(df):
    """E3 output per author by career stage; E4 field mix (skill diversity) of co-author teams."""
    au = pd.read_parquet(ROOT / "data" / "interim" / "authors.parquet")
    first = dict(zip(au.author_id, au.first_year))
    main_field = {a: (max(json.loads(f).items(), key=lambda kv: kv[1])[0] if json.loads(f) else None)
                  for a, f in zip(au.author_id, au.fields)}
    out = {"careers": {}, "skills": {}}
    for src, g in df.groupby("source"):
        # E3: one row per author-paper; papers per author per year within each career group.
        ap = g[["date", "period", "author_ids"]].explode("author_ids").dropna()
        ap["age"] = ap.date.dt.year - ap.author_ids.map(first)
        ap["group"] = (ap.age <= JUNIOR_MAX_AGE).map({True: "junior", False: "senior"})
        ap.loc[ap.age.isna(), "group"] = None
        ap["year"] = ap.date.dt.year
        res = {}
        for grp, h in ap.dropna(subset=["group"]).groupby("group"):
            per = h.groupby(["year", "author_ids"]).size().groupby("year").mean()
            authors = h.groupby("year").author_ids.nunique()
            res[grp] = {"papers_per_author": per.round(3).to_dict(), "n_authors": authors.to_dict()}
        out["careers"][src] = res
        # Team share of juniors and field mix, per paper.
        def team(ids, year):
            ages = [year - first[a] for a in ids if first.get(a) is not None]
            fields = [main_field.get(a) for a in ids if main_field.get(a)]
            share_jr = sum(x <= JUNIOR_MAX_AGE for x in ages) / len(ages) if ages else None
            if len(fields) < 2:
                return share_jr, None, None
            p = pd.Series(fields).value_counts(normalize=True)
            return share_jr, 1 - (p ** 2).sum(), float(any(f == "Computer Science" for f in fields))
        t = [team(ids, d.year) for ids, d in zip(g.author_ids, g.date)]
        g = g.assign(junior_share=[x[0] for x in t], field_mix=[x[1] for x in t], has_cs=[x[2] for x in t])
        out["skills"][src] = {c: {**boot_diff(g, c), "trend_gap": trend_gap(g, c)}
                              for c in ["junior_share", "field_mix", "has_cs"]}
    return out


def main():
    df = pd.read_parquet(ROOT / "data" / "interim" / "measures.parquet")
    df["solo"] = (df.n_authors == 1).astype(float)
    df["field"] = df.apply(lambda r: {"econ.EM": "Econometrics", "econ.TH": "Theory",
                                       "econ.GN": "General"}.get(r.arxiv_primary, "Other")
                           if r.source == "arXiv" else nber_field(r.subfield), axis=1)
    out = {"team": {}, "fields": {}}
    for src, g in df.groupby("source"):
        out["team"][src] = {
            "n_authors": {**boot_diff(g, "n_authors"), "trend_gap": trend_gap(g, "n_authors")},
            "solo": {**boot_diff(g, "solo"), "trend_gap": trend_gap(g, "solo")},
            "series": g.groupby(g.date.dt.year).n_authors.mean().round(3).to_dict(),
        }
        rows = []
        for f, h in g.groupby("field"):
            c = h.period.value_counts()
            if c.get("pre", 0) < FIELD_MIN or c.get("post", 0) < FIELD_MIN:
                continue
            row = {"field": f, "n_pre": int(c["pre"]), "n_post": int(c["post"])}
            for col in ["n_authors", "fk_grade", "n_refs", "distinct_knn_fixedpool"]:
                row[col] = boot_diff(h, col)
            rows.append(row)
        out["fields"][src] = rows
    out.update(careers_and_skills(df))
    out = rnd(out)
    (ROOT / "site" / "data" / "exploratory.json").write_text(json.dumps(out, indent=1))
    for src, t in out["team"].items():
        for k in ("n_authors", "solo"):
            v = t[k]
            print(f"{src:5} {k:9} pre {v['pre']:.3f} post {v['post']:.3f} diff {v['diff']:+.3f} "
                  f"[{v['lo']:+.3f},{v['hi']:+.3f}] vs trend {v['trend_gap']:+.3f}")
    for src, rows in out["fields"].items():
        print(f"\n{src}")
        for r in rows:
            print(f"  {r['field'][:28]:28} n={r['n_pre']}/{r['n_post']} " + "  ".join(
                f"{c}:{r[c]['diff']:+.3f}[{r[c]['lo']:+.3f},{r[c]['hi']:+.3f}]"
                for c in ["n_authors", "fk_grade", "n_refs", "distinct_knn_fixedpool"]))


if __name__ == "__main__":
    main()
