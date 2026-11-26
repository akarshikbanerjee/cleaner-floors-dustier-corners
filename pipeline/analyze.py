"""Aggregate paper-level measures into the small JSON files the website reads.

Only aggregates leave this script: no paper titles, abstracts, author names or
per-paper labels are written to site/data/.
"""
import json, re
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INT, OUT = ROOT / "data" / "interim", ROOT / "site" / "data"
RNG = np.random.default_rng(20261126)
B = 500  # bootstrap draws

# Words whose frequency in scientific abstracts is reported to have risen after
# 2022 (Kobak et al. 2024; Liang et al. 2024). Fixed before this script was run.
# Used only as a corpus-level series, never to flag a paper.
MARKER_WORDS = ["delve", "delves", "delving", "intricate", "underscore", "underscores",
                "pivotal", "showcase", "showcases", "showcasing", "notably", "realm",
                "meticulous", "meticulously", "commendable", "nuanced", "multifaceted",
                "garnered", "leverage", "leverages", "leveraging", "crucial", "comprehensive"]


def boot_diff(df, col, stat="mean"):
    """Post minus pre, with a bootstrap that resamples papers within calendar month."""
    d = df[df.period.isin(["pre", "post"]) & df[col].notna()]
    groups = [(p, g[col].to_numpy()) for (p, _), g in d.groupby(["period", d.date.dt.to_period("M")], observed=True)]
    f = {"mean": np.mean, "sd": np.std,
         "iqr": lambda x: np.subtract(*np.percentile(x, [75, 25])),
         "p90p10": lambda x: np.subtract(*np.percentile(x, [90, 10]))}[stat]

    def est(draw):
        pre = np.concatenate([draw(x) for p, x in groups if p == "pre"])
        post = np.concatenate([draw(x) for p, x in groups if p == "post"])
        return f(post) - f(pre), f(pre), f(post)

    point, pre_v, post_v = est(lambda x: x)
    draws = [est(lambda x: x[RNG.integers(0, len(x), len(x))])[0] for _ in range(B)]
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return dict(diff=point, lo=lo, hi=hi, pre=pre_v, post=post_v,
                n_pre=int(sum(len(x) for p, x in groups if p == "pre")),
                n_post=int(sum(len(x) for p, x in groups if p == "post")))


def trend_gap(df, col):
    """Gap between the post-period mean and a linear pre-period trend extended forward."""
    d = df[df[col].notna()]
    m = d.groupby(d.date.dt.to_period("Q"))[col].mean()
    t = np.array([p.ordinal for p in m.index])
    pre = m.index.to_timestamp() < "2022-12-01"
    post = m.index.to_timestamp() >= "2023-03-01"
    if pre.sum() < 8:
        return None
    b, a = np.polyfit(t[pre], m.values[pre], 1)
    return float(np.mean(m.values[post] - (a + b * t[post])))


def label(primary, second, sign):
    ok = lambda r: (r["lo"] > 0) if sign > 0 else (r["hi"] < 0) if sign < 0 else (r["lo"] > 0 or r["hi"] < 0)
    if primary is None:
        return "Pending"
    if not ok(primary):
        opp = (primary["hi"] < 0) if sign > 0 else (primary["lo"] > 0)
        return "Not supported (opposite direction)" if sign and opp else "Not supported"
    # D-15: the second source must have the same sign AND an interval excluding zero;
    # otherwise the result is Mixed (the stricter reading of hypotheses.md).
    if second is None or not ok(second):
        return "Mixed"
    return "Supported"


def series(df, col, freq="Q", stat="mean"):
    out = {}
    for src, g in df[df[col].notna()].groupby("source"):
        q = g.groupby(g.date.dt.to_period(freq))[col]
        s = q.mean() if stat == "mean" else q.std()
        n = q.size()
        se = q.std() / np.sqrt(n)
        keep = n >= 30
        out[src] = dict(x=[str(p.start_time.date()) for p in s.index[keep]],
                        y=[round(float(v), 4) for v in s[keep]],
                        lo=[round(float(v), 4) for v in (s - 1.96 * se)[keep]] if stat == "mean" else None,
                        hi=[round(float(v), 4) for v in (s + 1.96 * se)[keep]] if stat == "mean" else None,
                        n=[int(v) for v in n[keep]])
    return out


def rnd(x):
    if isinstance(x, dict):
        return {k: rnd(v) for k, v in x.items()}
    if isinstance(x, list):
        return [rnd(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if np.isnan(x) else round(float(x), 4)
    if isinstance(x, np.integer):
        return int(x)
    return x


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(INT / "measures.parquet")
    ab = pd.read_parquet(INT / "papers.parquet", columns=["openalex_id", "abstract"])
    toks = ab.abstract.fillna("").str.lower().str.findall(r"[a-z]+")
    pat = set(MARKER_WORDS)
    ab["marker_per_1k"] = [1000 * sum(t in pat for t in ts) / len(ts) if len(ts) >= 50 else np.nan for ts in toks]
    df = df.merge(ab[["openalex_id", "marker_per_1k"]], on="openalex_id")
    # Distinctiveness needs a full 12-month prior window: drop each source's first year.
    start = df.groupby("source").date.transform("min")
    early = df.date < start + pd.Timedelta(days=365)
    df.loc[early, ["distinct_knn", "distinct_knn_fixedpool"]] = np.nan
    nb, ax = df[df.source == "NBER"], df[df.source == "arXiv"]

    # ---- Section 1: volume and who publishes
    vol = {}
    for src, g in df.groupby("source"):
        h = g.groupby(g.date.dt.to_period("Q"))
        authors = g.explode("author_ids").dropna(subset=["author_ids"])
        first_seen = authors.groupby("author_ids").date.min()
        authors["new"] = authors.date.eq(authors.author_ids.map(first_seen))
        a_q = authors.groupby(authors.date.dt.to_period("Q"))
        vol[src] = dict(
            x=[str(p.start_time.date()) for p in h.size().index],
            papers=h.size().tolist(),
            authors=a_q.author_ids.nunique().reindex(h.size().index).fillna(0).astype(int).tolist(),
            new_share=a_q.new.mean().reindex(h.size().index).round(4).tolist(),
            team=h.n_authors.mean().round(3).tolist(),
            nonenglish_share=h.first_author_english.apply(lambda s: 1 - s.dropna().astype(float).mean()).round(4).tolist())
    # papers per author per year
    ppa = {}
    for src, g in df.groupby("source"):
        a = g.explode("author_ids").dropna(subset=["author_ids"])
        per = a.groupby([a.date.dt.year, "author_ids"]).size().groupby(level=0).mean()
        ppa[src] = dict(x=[int(y) for y in per.index], y=per.round(4).tolist())

    # ---- Hypothesis contrasts available without the LLM step
    H = {}
    # H1 secondary measures (primary, the grammar-error rate, is not yet computed)
    h1 = {}
    for col, sign in [("fk_grade", -1), ("mtld", 0)]:
        h1[col] = dict(nber=boot_diff(nb, col), arxiv=boot_diff(ax, col),
                       nber_sd=boot_diff(nb, col, "sd"), nber_iqr=boot_diff(nb, col, "iqr"),
                       trend_gap_nber=trend_gap(nb, col))
    grp = {}
    for eng, g in df[df.first_author_english.notna()].groupby("first_author_english"):
        grp["English-speaking country" if eng else "Other country"] = boot_diff(g, "fk_grade")
    H["H1"] = dict(label="Pending: primary measure not yet computed", secondary=h1, by_country=grp)

    def hyp(col, sign, stat="mean"):
        p, s = boot_diff(nb, col, stat), boot_diff(ax, col, stat)
        return dict(nber=p, arxiv=s, trend_gap_nber=trend_gap(nb, col) if stat == "mean" else None,
                    label=label(p, s, sign))

    H["H2"] = hyp("n_refs", +1)
    H["H2"]["note"] = "Primary measure only. Secondary measures (methods and specifications mentioned) need the LLM coding step."
    H["H3"] = hyp("distinct_knn", -1)
    H["H3"]["fixed_pool"] = dict(nber=boot_diff(nb, "distinct_knn_fixedpool"), arxiv=boot_diff(ax, "distinct_knn_fixedpool"))
    pre_counts = nb[nb.period == "pre"].subfield.value_counts()
    crowded = set(pre_counts.index[: max(1, len(pre_counts) // 3)])
    H["H3"]["crowded"] = boot_diff(nb[nb.subfield.isin(crowded)], "distinct_knn")
    H["H3"]["other"] = boot_diff(nb[~nb.subfield.isin(crowded)], "distinct_knn")
    H["H4"] = dict(label="Pending: needs the LLM coding step")
    H["H5"] = hyp("n_refs", +1, "p90p10")
    H["H5"]["note"] = "References only. Theory-depth dispersion needs the LLM coding step."
    H["H6"] = dict(label="Pending: needs career-stage and coding-background proxies")
    H["H7"] = dict(label="Exploratory, pending")

    charts = dict(
        fk_grade=series(df, "fk_grade"), mtld=series(df, "mtld"), sent_len=series(df, "sent_len"),
        fk_sd=series(df, "fk_grade", stat="sd"),
        n_refs=series(df, "n_refs"), distinct=series(df, "distinct_knn"),
        distinct_fixed=series(df, "distinct_knn_fixedpool"),
        marker=series(df, "marker_per_1k"), n_words=series(df, "n_words"))
    meta = dict(n_papers=int(len(df)), by_source=df.source.value_counts().to_dict(),
                first=str(df.date.min().date()), last=str(df.date.max().date()),
                abstract_share=float(df.n_words.gt(0).mean()), marker_words=MARKER_WORDS,
                built=pd.Timestamp.now().strftime("%Y-%m-%d"))
    for name, obj in dict(volume=dict(quarterly=vol, papers_per_author=ppa), hypotheses=H,
                          charts=charts, meta=meta).items():
        (OUT / f"{name}.json").write_text(json.dumps(rnd(obj), separators=(",", ":")))
    print(json.dumps(rnd({k: (v.get("label"), v.get("nber", {}).get("diff") if isinstance(v.get("nber"), dict) else None) for k, v in H.items()}), indent=1))


if __name__ == "__main__":
    main()
