# Codebook for abstract coding

Used word for word in the LLM prompt and by the human coder. Code only what the title and abstract say; do not guess from the authors or the venue.

**contribution_summary** — one sentence, in your own words, on what the paper contributes.

**contribution_type** — the paper's main contribution.
- `theory`: a formal model with derived results is the main contribution; data, if any, is illustrative.
- `empirical`: estimates from data are the main contribution, using reduced-form or descriptive methods.
- `structural_computational`: estimates an economic model's parameters from data, or solves or simulates a quantitative model (structural estimation, calibration, DSGE, agent-based, numerical methods).
- `mixed`: two of the above are both central (for example, a new model plus a separate empirical test).

**theory_evidence** — the words in the abstract that show a model or framework, or "none". A model counts only if the abstract describes one ("we develop a model", "a search model", "we derive"); estimating effects is not a model.

**theory_framework** — `true` if the abstract states or clearly implies a theoretical model or framework (formal or verbal) that organizes the analysis.

**theory_depth** — 0 to 3.
- 0: no theoretical framework.
- 1: verbal intuition or a hypothesis taken from prior work.
- 2: a simple formal model that guides or interprets the empirics.
- 3: a full formal model whose derived results are a main contribution.

**identification_evidence** — the words in the abstract that name the empirical strategy, or "none".

**identification** — the main strategy named for empirical claims: `rct`, `did` (difference-in-differences), `iv`, `rd` (regression discontinuity), `event_study`, `synthetic_control`, `structural_estimation`, `descriptive_or_correlational`, `none` (no empirical claims), `other`.

**data_type** — the main data: `administrative`, `survey`, `experimental` (lab or field experiment data), `text`, `financial_market`, `simulated`, `other_observational`, `none`.

**methods** — up to 10 named methods or techniques (for example "difference-in-differences", "machine learning", "general equilibrium model", "bunching"). Empty list if none named.

**n_specifications_mentioned** — number of distinct robustness checks, alternative specifications or alternative samples the abstract explicitly mentions. 0 if none.

**confidence** — `low`, `medium` or `high`: how clearly the abstract supports the codes.
