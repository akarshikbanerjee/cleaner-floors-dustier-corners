"""Paper-level measures that need no LLM: readability, lexical diversity,
references, and embedding-based distinctiveness.

Embeddings are cached in data/interim/embeddings.npy so they are computed once.
"""
import re
from pathlib import Path
import numpy as np
import pandas as pd
import textstat

ROOT = Path(__file__).resolve().parents[1]
INT = ROOT / "data" / "interim"
EMB_MODEL = "BAAI/bge-small-en-v1.5"  # open model, runs locally
K = 10


def mtld(tokens, threshold=0.72):
    """Measure of Textual Lexical Diversity (McCarthy & Jarvis 2010), bidirectional."""
    def one_pass(toks):
        factors, types, count = 0.0, set(), 0
        for t in toks:
            count += 1
            types.add(t)
            if len(types) / count <= threshold:
                factors += 1
                types, count = set(), 0
        if count:
            factors += (1 - len(types) / count) / (1 - threshold)
        return len(toks) / factors if factors else np.nan
    if len(tokens) < 50:
        return np.nan
    return (one_pass(tokens) + one_pass(tokens[::-1])) / 2


def text_measures(df):
    a = df["abstract"].fillna("")
    toks = a.str.lower().map(lambda s: re.findall(r"[a-z]+(?:'[a-z]+)?", s))
    df["n_words"] = toks.map(len)
    df["fk_grade"] = a.map(lambda s: textstat.flesch_kincaid_grade(s) if s else np.nan)
    df["dale_chall"] = a.map(lambda s: textstat.dale_chall_readability_score(s) if s else np.nan)
    df["sent_len"] = a.map(lambda s: textstat.avg_sentence_length(s) if s else np.nan)
    df["mtld"] = toks.map(mtld)
    df["n_refs"] = df["references"].map(len)
    df.loc[df["n_refs"] == 0, "n_refs"] = np.nan  # 0 almost always means not captured
    return df


def embeddings(df):
    path = INT / "embeddings.npy"
    ids_path = INT / "embedding_ids.txt"
    if path.exists() and ids_path.read_text().split() == list(df.openalex_id):
        return np.load(path)
    from fastembed import TextEmbedding
    model = TextEmbedding(EMB_MODEL)
    texts = (df["title"].fillna("") + ". " + df["abstract"].fillna("")).tolist()
    E = np.array(list(model.embed(texts, batch_size=64)), dtype=np.float32)
    E /= np.linalg.norm(E, axis=1, keepdims=True)
    np.save(path, E)
    ids_path.write_text("\n".join(df.openalex_id))
    return E


def distinctiveness(df, E, pool_size=None, seed=0):
    """Mean cosine distance to the K nearest papers from the same source in the
    12 months before each paper. With pool_size, the comparison pool is a fixed-size
    random draw, so changes in volume cannot shrink distances mechanically."""
    rng = np.random.default_rng(seed)
    out = np.full(len(df), np.nan)
    dates = df["date"].values
    for src in df.source.unique():
        idx = np.where((df.source == src).values & df.abstract.notna().values)[0]
        idx = idx[np.argsort(dates[idx])]
        d = dates[idx]
        for j, i in enumerate(idx):
            lo = np.searchsorted(d, d[j] - np.timedelta64(365, "D"))
            pool = idx[lo:j]
            if pool_size:
                if len(pool) < pool_size:
                    continue
                pool = rng.choice(pool, pool_size, replace=False)
            if len(pool) < K:
                continue
            sims = E[pool] @ E[i]
            out[i] = 1 - np.sort(sims)[-K:].mean()
    return out


def main():
    df = pd.read_parquet(INT / "papers.parquet").reset_index(drop=True)
    df = text_measures(df)
    E = embeddings(df)
    df["distinct_knn"] = distinctiveness(df, E)
    df["distinct_knn_fixedpool"] = distinctiveness(df, E, pool_size=300)
    df.drop(columns=["abstract"]).to_parquet(INT / "measures.parquet", index=False)
    print(df.groupby(["source", "period"], observed=True)[
        ["fk_grade", "mtld", "n_refs", "distinct_knn", "distinct_knn_fixedpool"]].mean().round(3))


if __name__ == "__main__":
    main()
