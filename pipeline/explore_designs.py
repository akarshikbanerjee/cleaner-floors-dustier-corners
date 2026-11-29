"""Exploration of two candidate comparison-group designs (not pre-registered; exploratory).

A  First author in a country without official ChatGPT access vs elsewhere.
B  First author outside English-speaking countries vs inside (D-10 list).

For each, the before/after change in the treated group minus the change in the
comparison group, with a bootstrap that resamples papers within group x month.
Pre = 2019-01..2022-11 (arXiv econ is thin before 2019); post = 2023-03 on.
Aggregates only. Writes site/data/designs.json.
"""
import json
import numpy as np
import pandas as pd
from analyze import ROOT, MARKER_WORDS, rnd

RNG = np.random.default_rng(20261129)
B = 500
# No official ChatGPT access in 2023 (OpenAI supported-countries list). Saudi Arabia is left
# out because its access status in 2023 is unclear.
NO_ACCESS = {"CN", "HK", "MO", "RU", "IR", "KP", "SY", "CU", "BY", "VE", "AF", "ER"}
OUTCOMES = ["marker_per_1k", "fk_grade", "mtld", "n_words", "n_refs", "distinct_knn_fixedpool", "n_authors"]


def load():
    df = pd.read_parquet(ROOT / "data" / "interim" / "measures.parquet")
    ab = pd.read_parquet(ROOT / "data" / "interim" / "papers.parquet", columns=["openalex_id", "abstract"])
    toks = ab.abstract.fillna("").str.lower().str.findall(r"[a-z]+")
    pat = set(MARKER_WORDS)
    ab["marker_per_1k"] = [1000 * sum(t in pat for t in ts) / len(ts) if len(ts) >= 50 else np.nan for ts in toks]
    df = df.merge(ab[["openalex_id", "marker_per_1k"]], on="openalex_id")
    start = df.groupby("source").date.transform("min")
    df.loc[df.date < start + pd.Timedelta(days=365), ["distinct_knn", "distinct_knn_fixedpool"]] = np.nan
    df = df[df.first_author_country.notna()]
    df["per"] = np.where(df.date.between("2019-01-01", "2022-11-30"), "pre",
                         np.where(df.date >= "2023-03-01", "post", None))
    df["A"] = df.first_author_country.isin(NO_ACCESS)
    df["B"] = ~df.first_author_english.astype(bool)
    return df


def did(df, treat, col):
    d = df[df.per.notna() & df[col].notna()]
    cells = {(t, p): [g[col].to_numpy() for _, g in h.groupby(h.date.dt.to_period("M"))]
             for (t, p), h in d.groupby([treat, "per"])}
    if len(cells) < 4:
        return None

    def est(draw):
        m = {k: np.concatenate([draw(x) for x in v]).mean() for k, v in cells.items()}
        return (m[(True, "post")] - m[(True, "pre")]) - (m[(False, "post")] - m[(False, "pre")]), m

    point, m = est(lambda x: x)
    draws = [est(lambda x: x[RNG.integers(0, len(x), len(x))])[0] for _ in range(B)]
    lo, hi = np.percentile(draws, [2.5, 97.5])
    n = {f"n_{'T' if t else 'C'}_{p}": int(sum(map(len, v))) for (t, p), v in cells.items()}
    return dict(did=point, lo=lo, hi=hi, T_pre=m[(True, "pre")], T_post=m[(True, "post")],
                C_pre=m[(False, "pre")], C_post=m[(False, "post")], **n)


def volume_did(df, treat):
    # Papers per month: change in log volume, treated minus comparison (Poisson-approximate CI).
    d = df[df.per.notna()]
    months = {"pre": 47, "post": (df.date.max().to_period("M") - pd.Period("2023-03", "M")).n + 1}
    c = d.groupby([treat, "per"]).size()
    if len(c) < 4:
        return None
    r = lambda t: np.log(c[(t, "post")] / months["post"]) - np.log(c[(t, "pre")] / months["pre"])
    se = np.sqrt(sum(1 / v for v in c.values))
    est = r(True) - r(False)
    return dict(did_log=est, lo=est - 1.96 * se, hi=est + 1.96 * se,
                **{f"n_{'T' if t else 'C'}_{p}": int(v) for (t, p), v in c.items()})


def yearly(df, treat, col):
    d = df[df.date >= "2019-01-01"].dropna(subset=[col])
    g = d.groupby([d.date.dt.to_period("6M" if False else "Q").dt.year, treat])[col].agg(["mean", "count"])
    return {f"{y}_{'T' if t else 'C'}": [r["mean"], int(r["count"])] for (y, t), r in g.iterrows()}


def main():
    df = load()
    out = {"no_access_countries": sorted(NO_ACCESS), "designs": {}}
    for treat, label in [("A", "No ChatGPT access"), ("B", "Non-English-speaking country")]:
        for src, g in df.groupby("source"):
            key = f"{treat}_{src}"
            out["designs"][key] = {
                "label": label, "source": src,
                "volume": volume_did(g, treat),
                "outcomes": {c: did(g, treat, c) for c in OUTCOMES},
                "yearly": {c: yearly(g, treat, c) for c in OUTCOMES},
            }
    out = rnd(out)
    (ROOT / "site" / "data" / "designs.json").write_text(json.dumps(out, indent=1))
    for key, v in out["designs"].items():
        vol = v["volume"]
        print(f"\n== {v['label']} | {v['source']}  volume log-DiD {vol['did_log']:+.3f} [{vol['lo']:+.3f},{vol['hi']:+.3f}] "
              f"T pre/post {vol['n_T_pre']}/{vol['n_T_post']}")
        for c, r in v["outcomes"].items():
            if r:
                print(f"  {c:24} DiD {r['did']:+.4f} [{r['lo']:+.4f},{r['hi']:+.4f}]  T {r['T_pre']:.3f}->{r['T_post']:.3f}  C {r['C_pre']:.3f}->{r['C_post']:.3f}")


if __name__ == "__main__":
    main()
