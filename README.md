# Cleaner Floors, Dustier Corners

*Generative AI and the Shape of Economics Research*

A descriptive dashboard on how economics working papers changed after late 2022: who writes them, how they read, what they cite, and how distinctive they are. It describes patterns; it does not estimate causes.

**Dashboard:** https://akarshikbanerjee.github.io/cleaner-floors-dustier-corners/

- `hypotheses.md` — hypotheses, measures, expected signs and falsifying results, committed before any analysis
- `docs/decision_log.md` — every measurement choice, who made it and why
- `docs/data_access.md` — access terms, rate limits and licences checked for each source

## Reproduce

Everything is free: no paid API is used.

```bash
python3 -m venv ~/.venvs/cfdc
~/.venvs/cfdc/bin/pip install -r requirements.txt
cp .env.example .env   # optional: add a free OpenAlex key
~/.venvs/cfdc/bin/python pipeline/fetch.py        # raw downloads -> data/raw (cached; never fetched twice)
~/.venvs/cfdc/bin/python pipeline/build_table.py  # -> data/interim/papers.parquet
~/.venvs/cfdc/bin/python pipeline/measures.py     # readability, references, embeddings, distinctiveness
~/.venvs/cfdc/bin/python pipeline/analyze.py      # aggregates -> site/data/*.json
python3 -m http.server -d site 8000               # view at http://localhost:8000
```

Without an OpenAlex key, downloads stay inside OpenAlex's shared free daily allowance. `data/` is git-ignored: raw abstracts are copyrighted and only aggregates are published.

## Data

- **OpenAlex** (CC0): NBER working papers and metadata for arXiv papers.
- **arXiv** OAI-PMH (CC0 metadata): papers with a primary econ.* category.
- Not used: SSRN (no approved route); NBER's own metadata files (terms forbid automated access without permission); library-licensed full text.

## Ethics

Aggregate results only. No author-level flags, no per-paper "likely AI-written" labels, no AI-text detectors, no rankings of named people or institutions. API keys live in a git-ignored `.env`.
