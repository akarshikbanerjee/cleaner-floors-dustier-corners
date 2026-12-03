"""Exploratory, hypothesis-free look at whether papers after late 2022 differ from papers before.

U1  Separability: can a classifier tell year t from year t-1 using abstract embeddings alone?
    Done every year, so 2023+ can be compared with the ordinary year-to-year change before.
    Repeated without papers that are about AI, so a new topic does not drive the result.
U2  Topic clusters (k-means on embeddings): which clusters grow or shrink, against their own pre-trend.
U3  Breadth: how many clusters an abstract straddles (entropy of its soft cluster assignment).
U4  Depth: LLM-coded theory depth and number of methods (NOT YET VALIDATED against hand labels).
U5  Junior volume: share of junior authors with 2+ papers in a year.

Aggregates only. Writes site/data/unsupervised.json.
"""
import json, re
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from analyze import ROOT, rnd

INT = ROOT / "data" / "interim"
RNG = np.random.default_rng(20261203)
K = 25
N_PER_YEAR = 300  # papers sampled per year for U1, so every year is compared at the same size
AI_TOPIC = re.compile(r"\b(artificial intelligence|machine learning|deep learning|neural network|large language model|"
                      r"llms?|chatgpt|gpt-?\d|generative ai|\bai\b)", re.I)
JUNIOR_MAX_AGE = 5


def load():
    m = pd.read_parquet(INT / "measures.parquet")
    p = pd.read_parquet(INT / "papers.parquet", columns=["openalex_id", "abstract"])
    ids = (INT / "embedding_ids.txt").read_text().split()
    E = np.load(INT / "embeddings.npy")
    E = E / np.linalg.norm(E, axis=1, keepdims=True)
    df = pd.DataFrame({"openalex_id": ids, "row": range(len(ids))}).merge(m, on="openalex_id").merge(p, on="openalex_id")
    df["about_ai"] = (df.title.fillna("") + " " + df.abstract.fillna("")).str.contains(AI_TOPIC)
    df["year"] = df.date.dt.year
    df["half"] = df.year + (df.date.dt.month > 6) * 0.5
    return df, E


def separability(df, E, src, exclude_ai):
    g = df[(df.source == src) & (~df.about_ai if exclude_ai else True)]
    out = {}
    for y in range(g.year.min() + 1, g.year.max() + 1):
        a, b = g[g.year == y - 1], g[g.year == y]
        if min(len(a), len(b)) < N_PER_YEAR:
            continue
        aucs = []
        for rep in range(5):  # resample to reduce noise from the subsample
            ia = RNG.choice(a.row.to_numpy(), N_PER_YEAR, replace=False)
            ib = RNG.choice(b.row.to_numpy(), N_PER_YEAR, replace=False)
            X = np.vstack([E[ia], E[ib]]); yv = np.r_[np.zeros(N_PER_YEAR), np.ones(N_PER_YEAR)]
            aucs.append(cross_val_score(LogisticRegression(C=1.0, max_iter=2000), X, yv, cv=5, scoring="roc_auc").mean())
        out[int(y)] = [float(np.mean(aucs)), float(np.std(aucs))]
    return out


def clusters(df, E):
    km = KMeans(K, n_init=5, random_state=0).fit(E[df.row])
    df = df.assign(cl=km.labels_)
    # Labels: the most distinctive title words of each cluster (aggregate, not per paper).
    tf = TfidfVectorizer(stop_words="english", min_df=5, max_df=0.3, ngram_range=(1, 2))
    docs = df.groupby("cl").title.apply(lambda s: " ".join(s.fillna("")))
    X = tf.fit_transform(docs); vocab = np.array(tf.get_feature_names_out())
    labels = {int(c): ", ".join(vocab[np.argsort(-X[i].toarray()[0])[:4]]) for i, c in enumerate(docs.index)}
    # Soft assignment entropy = breadth (U3). Temperature chosen so a typical paper has ~3 effective clusters.
    sims = E[df.row] @ (km.cluster_centers_ / np.linalg.norm(km.cluster_centers_, axis=1, keepdims=True)).T
    P = np.exp(sims / 0.02); P /= P.sum(1, keepdims=True)
    df["breadth"] = np.exp(-(P * np.log(P + 1e-12)).sum(1))  # effective number of clusters
    res = {}
    for src, g in df.groupby("source"):
        share = pd.crosstab(g.year, g.cl, normalize="index")
        rows = []
        for c in share.columns:
            pre = share.loc[2018:2022, c] if src == "NBER" else share.loc[2019:2022, c]
            slope, icpt = np.polyfit(pre.index, pre.values, 1)
            post = share.loc[2024:, c]
            gap = float((post - (icpt + slope * post.index)).mean())
            rows.append({"cluster": int(c), "label": labels[int(c)], "pre_share": float(pre.mean()),
                         "post_share": float(post.mean()), "gap_vs_pretrend": gap,
                         "about_ai_share": float(g[g.cl == c].about_ai.mean())})
        res[src] = sorted(rows, key=lambda r: -abs(r["gap_vs_pretrend"]))
    return df, res


def by_half(df, col):
    return {src: g.groupby("half")[col].mean().round(4).to_dict() for src, g in df.groupby("source")}


def trend_break(df, col):
    """Slope per year before 2022-12 and from 2023-03, from half-year means (pre from 2019)."""
    out = {}
    for src, g in df.groupby("source"):
        s = g.groupby("half")[col].mean().dropna()
        pre, post = s[(s.index >= 2019) & (s.index < 2022.5)], s[s.index >= 2023]
        if len(pre) > 2 and len(post) > 2:
            out[src] = {"pre_slope": float(np.polyfit(pre.index, pre.values, 1)[0]),
                        "post_slope": float(np.polyfit(post.index, post.values, 1)[0]),
                        "pre_mean": float(pre.mean()), "post_mean": float(post.mean())}
    return out


def juniors(df):
    au = pd.read_parquet(INT / "authors.parquet")
    first = dict(zip(au.author_id, au.first_year))
    ap = df[["source", "year", "author_ids"]].explode("author_ids").dropna()
    ap["age"] = ap.year - ap.author_ids.map(first)
    ap = ap.dropna(subset=["age"])
    ap["junior"] = ap.age <= JUNIOR_MAX_AGE
    cnt = ap.groupby(["source", "year", "junior", "author_ids"]).size().rename("n").reset_index()
    t = cnt.groupby(["source", "year", "junior"]).n.agg(two_plus=lambda x: (x >= 2).mean(), authors="size")
    return {f"{s}_{'junior' if j else 'senior'}": g.droplevel([0, 2]).round(4).to_dict(orient="index")
            for (s, j), g in t.groupby(level=[0, 2])}


def main():
    df, E = load()
    out = {"sep": {}, "sep_no_ai": {}}
    for src in ["NBER", "arXiv"]:
        out["sep"][src] = separability(df, E, src, False)
        out["sep_no_ai"][src] = separability(df, E, src, True)
    df, out["clusters"] = clusters(df, E)
    llm = pd.read_parquet(INT / "llm_qwen3_4b_v1.parquet").drop_duplicates("openalex_id")
    llm["n_methods"] = llm.methods.apply(len)
    llm["theory_contrib"] = (llm.contribution_type == "theory").astype(float)
    # Share mentioning any robustness check; the raw count has absurd outliers (up to 16,164).
    llm["mentions_specs"] = (llm.n_specifications_mentioned > 0).astype(float)
    df = df.merge(llm[["openalex_id", "theory_depth", "n_methods", "theory_contrib", "mentions_specs"]],
                  on="openalex_id", how="left")
    for c in ["breadth", "theory_depth", "n_methods", "theory_contrib", "mentions_specs", "about_ai"]:
        df[c] = df[c].astype(float)
        out[f"half_{c}"] = by_half(df, c)
        out[f"break_{c}"] = trend_break(df, c)
    out["juniors"] = juniors(df)
    out = rnd(out)
    (ROOT / "site" / "data" / "unsupervised.json").write_text(json.dumps(out, indent=1, default=str))

    print("U1 separability AUC, year vs previous year (0.5 = indistinguishable)")
    for k in ["sep", "sep_no_ai"]:
        for src, v in out[k].items():
            print(f"  {k:9} {src:5} " + " ".join(f"{y}:{a[0]:.3f}" for y, a in v.items()))
    print("\nU2 clusters furthest from their pre-trend (2024+)")
    for src, rows in out["clusters"].items():
        print(" ", src)
        for r in rows[:6]:
            print(f"    {r['gap_vs_pretrend']:+.3f}  pre {r['pre_share']:.3f} post {r['post_share']:.3f}  ai {r['about_ai_share']:.2f}  [{r['label']}]")
    print("\nTrend breaks (slope per year: pre 2019-22H1 vs post 2023+)")
    for c in ["breadth", "theory_depth", "n_methods", "theory_contrib", "mentions_specs", "about_ai"]:
        for src, v in out[f"break_{c}"].items():
            print(f"  {c:27} {src:5} mean {v['pre_mean']:.3f}->{v['post_mean']:.3f}  slope {v['pre_slope']:+.4f} -> {v['post_slope']:+.4f}")
    print("\nU5 share of authors with 2+ papers in the year")
    for k, v in out["juniors"].items():
        print(f"  {k:14} " + " ".join(f"{y}:{r['two_plus']:.3f}" for y, r in v.items() if int(y) >= 2018))


if __name__ == "__main__":
    main()
