# Phase 1 proposal: sample, variables, cost

Waiting for approval. Nothing below has been run beyond the access checks in `docs/data_access.md`.

## 1. Proposed pilot sample (~20,000 papers)

| Stratum | Source and route | Years | Approx. papers with abstracts | Role |
|---|---|---|---|---|
| A. NBER working papers | OpenAlex records for source `S2809516038` (CC0) | 2015 – Nov 2026 | ~14,100 | Primary |
| B. arXiv econ | Category list from arXiv OAI-PMH (CC0); authors, institutions and references from OpenAlex by arXiv DOI | 2018 – Nov 2026 | ~6,000 if sampled, ~16,000 in full | Second source |
| C. Fixed journal list (later, not in pilot) | OpenAlex, restricted to ~20 journals with ≥ 80% abstract coverage in every year | 2015 – 2026 | ~1,300 / year | Robustness: published versions, with a publication lag |

Why working papers first: they are dated close to when they were written, their abstract coverage is stable over time, and their access terms are clear. Journal articles from 2023–24 were mostly written before late 2022, and OpenAlex's abstract coverage for Elsevier journals rises sharply over exactly the window of interest.

Known weaknesses to show on the dashboard: NBER is a selected, US-centred, mostly senior group (so H1's non-English comparison will be thin there); arXiv econ is small before 2020, grows fast, and leans toward econometrics, theory and computational work.

## 2. Variable list

**From metadata (OpenAlex / arXiv):** ID, source, first-appearance date, journal publication date if any, title, abstract, abstract word count, language, OpenAlex topic / subfield, referenced works (count and IDs), cited-by count, author IDs and position, institution IDs, institution countries.

**Built from author publication histories (aggregated, never shown per person):** years since first indexed paper; papers per author per year; new-author entry; prior papers in CS / statistics (coding-background proxy, D-07).

**Built from referenced works:** references per paper; median age of cited works; share of cited works from the last 3 years; number of distinct subfields cited.

**Text measures (open-source, no API cost):** Flesch–Kincaid grade, Dale–Chall, mean sentence length, MTLD lexical diversity, LanguageTool error rate per 100 words, aggregate rate of words that became more frequent after 2022 (rough adoption proxy, reported only as a corpus-level series).

**Embeddings (open model run locally):** abstract embedding; mean cosine distance to 10 nearest neighbours among the prior 12 months' papers in the same source, plus the same against a fixed-size random pool.

**LLM-coded from each abstract (structured JSON):** contribution type (theory / empirical / structural-computational / mixed); theoretical framework present (y/n) and depth (0–3); identification strategy named (enum: RCT, DiD, IV, RD, event study, synthetic control, structural, none, other); data type (enum: administrative, survey, experimental, text, financial / market, simulated, none, other); methods mentioned (list); number of specifications / robustness checks mentioned; coder's confidence.

## 3. Validation plan (phase 2)

1. Labelling sheet: 200 papers, stratified by source × pre/post × contribution type, in a CSV/Google-Sheets-ready file with the codebook. You label blind to the LLM output and to the paper's date.
2. Agreement: Cohen's kappa (categorical), Spearman ρ (ordinal), per-field confusion matrices.
3. Prompt sensitivity: three wordings of the prompt on a 1,000-paper subsample; report pairwise kappa and whether any H4 / H5 contrast changes sign.
4. Vendor independence: re-code the 200 + 1,000 papers with an open-weight model run locally; report agreement and re-run the H4 / H5 contrasts.

## 4. Cost: $0 plan (revised 2026-11-26 at the author's request)

The author asked for no paid services. Every step below uses free tools. The paid Claude option from the first draft is dropped.

| Step | Free route | Notes |
|---|---|---|
| Metadata | OpenAlex with a free key ($1/day free allowance; the pilot needs about $0.02 of it) and arXiv OAI-PMH | No payment method needed. |
| LLM coding (primary) | An open-weight model run locally with Ollama on the M4 Pro (48 GB RAM), e.g. Qwen3 8B (5.2 GB) or Gemma 3 12B (8.2 GB) | The model is chosen in phase 2 by agreement with your 200 hand labels. Throughput is unmeasured: the first phase-2 step is a timed run on 50 abstracts. A rough guess is 15–40 hours for 20,000 abstracts, run overnight in chunks and resumable from the cache. |
| Vendor-independence check | A second open-weight model from a different developer (e.g. Llama 3.1 8B from Meta, or OLMo 2 from AI2, whose training data is public) on the 200 + 1,000 validation papers | Fulfils "results do not depend on one vendor" with two vendors' open models. |
| Optional closed-model comparison | Claude, run inside this Claude Code session on the 200 validation papers only | Uses your existing Claude plan, not a paid API. It is less reproducible than an API call with a fixed model ID, so it would be reported as a supplementary check. |
| Fallback if the Mac is too slow or short of disk | Kaggle notebooks (free): 12-hour sessions, 2× T4 or 1× P100 GPU, ~29 GB RAM, 20 GB saved output | Verified from Kaggle's docs on 2026-11-26. The free weekly GPU-hour quota was not stated on the page (unverified). Only CC0 metadata and abstracts would be uploaded, never licensed full text. |
| Embeddings | Open sentence-embedding model run locally (~0.1–0.5 GB) | $0 |
| Text measures | textstat, lexicalrichness, LanguageTool (local Java server) | $0 |
| Hosting | GitHub Pages from a public repository | $0 |

## 5. Storage

**GitHub does not free up disk space on this Mac.** A git repository keeps a full local copy of everything it tracks, so pushing to GitHub adds a remote copy but deletes nothing locally. GitHub also blocks files over 100 MiB and recommends repositories stay under 1 GB (verified, GitHub docs, 2026-11-26). And raw abstracts and full text cannot go in a public repository: that would redistribute copyrighted text, against the aggregate-only rule.

What goes on GitHub: code, `hypotheses.md`, docs, the decision log, and the small aggregated JSON files the dashboard reads (expected to be a few MB).

What stays local, git-ignored: the raw download and model-output cache. For 20,000 papers, stored as compressed Parquet, it is expected to be well under 1 GB.

The real space need is the local model weights: 5–9 GB per model, stored by Ollama in `~/.ollama`, outside Dropbox. With 8.7 GB free, the two models can be run one at a time, with each deleted after use. Even so, about 15–20 GB free would make this comfortable. If that is not possible, the coding step moves to Kaggle.

## 6. Full text through the GWU library

Not used in the pilot. Library subscriptions normally allow reading by individuals but forbid systematic or automated downloading, and many publisher licences now restrict feeding licensed text to AI tools. Some publishers offer text-and-data-mining (TDM) routes to subscribing institutions. Whether GWU has such rights for economics journals is **unverified**; GWU Libraries' TDM or scholarly-communication staff can answer that. Until there is a written OK, the project uses abstracts, plus arXiv full text where each paper's licence allows research use.
