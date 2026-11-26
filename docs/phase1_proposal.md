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

## 4. Estimated LLM cost

Assumptions: ~1,300 input tokens per abstract (≈1,000 fixed instructions + ≈300 abstract), ~500 output tokens including brief reasoning, Message Batches (50% discount), no credit taken for prompt caching (so these are upper-end). Prices from Anthropic's current list on 2026-11-26.

| Model | 20k pilot, batch | Validation + sensitivity runs | Total |
|---|---|---|---|
| Claude Haiku 5.5 ($0.10 / $0.50 per M tokens) | ~$4 | ~$1 | **~$5** |
| Claude Sonnet 5.5 ($2 / $10) | ~$76 | ~$15 | **~$90** |
| Claude Opus 5.5 ($4 / $20) | ~$152 | ~$30 | **~$180** |
| Open-weight model, local | $0 | $0 | $0 (several hours of compute) |
| OpenAlex | — | — | < $1, inside the free $1/day key |
| Embeddings, local | — | — | $0 |

Proposed procedure: code the 200 validation papers with all three Claude models (≈ $3 combined), then pick for the pilot the cheapest model whose agreement with your labels is within 0.05 kappa of the best. **Proposed hard spending cap for phase 2: $150**, enforced in code (the pipeline sums billed tokens from each response and stops before crossing the cap), with every request and response cached on disk by a hash of model + prompt + input so nothing is paid for twice.

## 5. Practical constraints found

- **Disk:** the Mac has 8.7 GB free (98% full). The pilot data are small (< 1 GB), but a local open-weight model needs ~5–20 GB. We need either more free space or an external drive for `data/` and `models/`.
- **Dropbox:** the repository sits in Dropbox. Fine for the code; the `data/` cache is git-ignored and could be pointed outside Dropbox to avoid sync churn.
- **Keys:** you need a free OpenAlex key (openalex.org/settings/api) and an Anthropic API key, both kept in a git-ignored `.env`.
