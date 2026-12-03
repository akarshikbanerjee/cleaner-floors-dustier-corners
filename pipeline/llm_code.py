"""Code each abstract with a local open-weight model (Ollama) using docs/codebook.md.

Usage:
  python pipeline/llm_code.py run   --model qwen3:4b --prompt v1 [--limit N] [--ids FILE]
  python pipeline/llm_code.py collect --model qwen3:4b --prompt v1

Every response is cached in data/cache/llm/<model>/<prompt>/<hash>.json, keyed by
model + prompt version + title + abstract, so a stopped run resumes where it left
off and nothing is computed twice. Papers are processed in a fixed pseudo-random
order, so a partial run still covers all years evenly.
"""
import argparse, hashlib, json, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
CODEBOOK = (ROOT / "docs" / "codebook.md").read_text()
URL = "http://localhost:11434/api/chat"
THINK = False

SCHEMA = {
    "type": "object",
    "properties": {
        # Short evidence fields come first so the model states what the abstract says
        # before it assigns a code. They are kept locally and never published.
        "contribution_summary": {"type": "string", "maxLength": 300},
        "contribution_type": {"enum": ["theory", "empirical", "structural_computational", "mixed"]},
        "theory_evidence": {"type": "string", "maxLength": 200},
        "theory_framework": {"type": "boolean"},
        "theory_depth": {"type": "integer", "minimum": 0, "maximum": 3},
        "identification_evidence": {"type": "string", "maxLength": 200},
        "identification": {"enum": ["rct", "did", "iv", "rd", "event_study", "synthetic_control",
                                    "structural_estimation", "descriptive_or_correlational", "none", "other"]},
        "data_type": {"enum": ["administrative", "survey", "experimental", "text", "financial_market",
                               "simulated", "other_observational", "none"]},
        "methods": {"type": "array", "items": {"type": "string"}, "maxItems": 10},
        "n_specifications_mentioned": {"type": "integer", "minimum": 0},
        "confidence": {"enum": ["low", "medium", "high"]},
    },
    "required": ["contribution_summary", "contribution_type", "theory_evidence", "theory_framework",
                 "theory_depth", "identification_evidence", "identification",
                 "data_type", "methods", "n_specifications_mentioned", "confidence"],
}

# Three wordings for the prompt-sensitivity test. v1 is the main prompt.
PROMPTS = {
    "v1": "You are coding economics papers for a research dataset. Read the title and abstract and "
          "return the codes defined in this codebook as JSON.\n\n" + CODEBOOK,
    "v2": "Classify the following economics paper using only its title and abstract. Apply the "
          "definitions below exactly and answer in JSON.\n\n" + CODEBOOK,
    "v3": "Here is a codebook for describing economics research papers:\n\n" + CODEBOOK +
          "\n\nFill in every field for the paper below. Output JSON only.",
}


def key(model, prompt, title, abstract):
    # The prompt text and schema are part of the key, so editing either never reuses stale codes.
    spec = PROMPTS[prompt] + json.dumps(SCHEMA, sort_keys=True) + str(THINK)
    return hashlib.sha1(f"{model}|{spec}|{title}|{abstract}".encode()).hexdigest()


def code_one(model, prompt, row, cache):
    path = cache / (key(model, prompt, row.title, row.abstract) + ".json")
    if path.exists():
        return "cached"
    body = {
        "model": model, "stream": False, "think": THINK, "format": SCHEMA,
        "options": {"temperature": 0, "seed": 0, "num_ctx": 8192},
        "messages": [{"role": "system", "content": PROMPTS[prompt]},
                     {"role": "user", "content": f"Title: {row.title}\n\nAbstract: {row.abstract}"}],
    }
    for attempt in range(3):
        try:
            r = requests.post(URL, json=body, timeout=300)
            r.raise_for_status()
            out = json.loads(r.json()["message"]["content"])
            path.write_text(json.dumps({"openalex_id": row.openalex_id, **out}))
            return "ok"
        except Exception as e:  # malformed JSON or a dropped connection: retry
            err = e
            time.sleep(2)
    path.with_suffix(".err").write_text(str(err))
    return "error"


def papers(ids_file=None):
    df = pd.read_parquet(ROOT / "data" / "interim" / "papers.parquet",
                         columns=["openalex_id", "title", "abstract"]).dropna(subset=["abstract"])
    if ids_file:
        df = df[df.openalex_id.isin(Path(ids_file).read_text().split())]
    order = df.openalex_id.map(lambda s: hashlib.md5(s.encode()).hexdigest())
    return df.assign(_o=order).sort_values("_o").drop(columns="_o")


def run(a):
    global THINK
    THINK = a.think
    cache = ROOT / "data" / "cache" / "llm" / (a.model.replace(":", "_") + ("_think" if a.think else "")) / a.prompt
    cache.mkdir(parents=True, exist_ok=True)
    df = papers(a.ids)
    if a.limit:
        df = df.head(a.limit)
    t0, done, stats = time.time(), 0, {}
    with ThreadPoolExecutor(a.workers) as ex:
        for res in ex.map(lambda r: code_one(a.model, a.prompt, r, cache), df.itertuples()):
            done += 1
            stats[res] = stats.get(res, 0) + 1
            if done % 25 == 0 or done == len(df):
                rate = stats.get("ok", 0) / max(time.time() - t0, 1e-9)
                left = (len(df) - done) / rate / 3600 if rate else float("nan")
                print(f"{done}/{len(df)} {stats} {rate * 3600:.0f}/hour, ~{left:.1f} h left", flush=True)


def collect(a):
    cache = ROOT / "data" / "cache" / "llm" / (a.model.replace(":", "_") + ("_think" if a.think else "")) / a.prompt
    # Some model outputs contain lone surrogate characters; replace them so parquet can store the text.
    clean = lambda s: s.encode("utf-8", "replace").decode("utf-8")
    rows = [json.loads(clean(p.read_text()), object_hook=lambda d: {k: clean(v) if isinstance(v, str) else v
                                                                   for k, v in d.items()})
            for p in cache.glob("*.json")]
    out = ROOT / "data" / "interim" / f"llm_{cache.parent.name}_{a.prompt}.parquet"
    pd.DataFrame(rows).to_parquet(out, index=False)
    print(len(rows), "rows ->", out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["run", "collect"])
    p.add_argument("--model", default="qwen3:4b")
    p.add_argument("--prompt", default="v1", choices=list(PROMPTS))
    p.add_argument("--limit", type=int)
    p.add_argument("--ids")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--think", action="store_true", help="let the model reason before answering")
    a = p.parse_args()
    {"run": run, "collect": collect}[a.cmd](a)
