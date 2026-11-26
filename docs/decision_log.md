# Decision log

Every modelling or measurement choice that could change results is recorded here: what was decided, who decided, when, and why. Open items are waiting for the author's decision; nothing is run that depends on an open item.

| ID | Question | Options considered | Decision | Decided by / date | Why |
|---|---|---|---|---|---|
| D-00 | Do not use SSRN | — | Not used | Project brief, 2026-11-26 | No approved route; ssrn.com blocks automated requests (probe returned a "Content Blocked" page). |
| D-00b | Do not download NBER files directly | Direct download of NBER's metadata files; NBER records via OpenAlex; ask NBER for permission | Not downloaded directly until NBER grants written permission. One probe download of three metadata files was made on 2026-11-26 before the terms were read; those files were deleted the same day and are not used. | Claude, 2026-11-26, pending author confirmation | NBER Terms and Conditions forbid robots and "data mining or similar data gathering or extraction methods" without specific permission, and data.nber.org/robots.txt disallows all crawlers. |
| D-01 | Pre / post boundary | (a) ChatGPT release, 2022-11-30; (b) buffer Dec 2022 – Feb 2023 excluded; (c) GPT-4, 2023-03-14 | **OPEN** | — | — |
| D-02 | Primary and second source | NBER via OpenAlex; arXiv econ via arXiv OAI-PMH; fixed journal list via OpenAlex | **OPEN** | — | — |
| D-03 | Working papers vs published versions | Keep both and de-duplicate to the earliest version; keep working papers only; keep published only | **OPEN** | — | — |
| D-04 | Apply the decision rule to the raw difference or to the gap from the extended pre-trend | raw; trend-adjusted | **OPEN** | — | — |
| D-05 | Journal list (if journals are used) | Restrict to journals with ≥ 80% abstract coverage in OpenAlex in every year | **OPEN** | — | — |
| D-06 | Paper-level career stage | most senior author; first author; share of early-career authors | **OPEN** | — | — |
| D-07 | Coding-background proxy | prior arXiv cs/stat papers; prior papers LLM-coded computational; prior GitHub-linked papers | **OPEN** | — | — |
| D-08 | Expected direction for H6 | two-sided; author-specified sign | **OPEN** | — | — |
| D-09 | Date used to place a paper in time | first appearance (working-paper issue date / arXiv v1) vs journal publication date | **OPEN** | — | — |
| D-10 | English-speaking country list | countries where English is a de facto primary language (US, UK, IE, CA, AU, NZ); also countries with English as an official language (e.g. IN, NG, SG) | **OPEN** | — | — |
| D-11 | Country of a paper | country of first author's first affiliation; any author; share of authors | **OPEN** | — | — |
| D-12 | Primary LLM and comparison model | Paid Claude API; open-weight models run locally or on Kaggle | Open-weight models only; exact models chosen by agreement with the hand labels in phase 2 | Author, 2026-11-26 | Author asked for a $0 budget. |
| D-13 | Full text from GWU library subscriptions | Use via library access; ask GWU Libraries about TDM rights; abstracts only | Abstracts (and arXiv full text where licensed) until GWU confirms TDM rights in writing | Claude, 2026-11-26, pending author confirmation | Library licences typically forbid automated bulk download; publisher terms may restrict AI processing. |
| D-14 | Where raw data live | Public GitHub repo; local git-ignored cache; Kaggle private dataset | Local, git-ignored cache; only code and aggregates on GitHub | Claude, 2026-11-26, pending author confirmation | Pushing does not free local disk; raw abstracts are copyrighted and must not be redistributed. |
