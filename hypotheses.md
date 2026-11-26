# Pre-stated hypotheses

**Project:** Cleaner Floors, Dustier Corners — Generative AI and the Shape of Economics Research
**Status:** Written and committed before any outcome measure was computed. At the time of writing, the only data looked at were sample-size counts (papers per year, abstract and reference coverage by source) used to check access.
**Scope:** Descriptive. Every hypothesis is about whether a pattern shows up in the data after late 2022. None of them is a claim about what produced the pattern.

Git history is the timestamp. Any later change to this file goes in the amendment log at the bottom with a date and a reason. Anything added after results are seen is labelled **exploratory** on the dashboard.

---

## Common definitions (some still open; see `docs/decision_log.md`)

- **Pre and post periods.** Open decision D-01. Candidate: pre = papers dated up to 2022-11; post = papers dated 2023-03 onward; Dec 2022 – Feb 2023 is a buffer that is shown but left out of the contrast.
- **Primary sample.** Open decision D-02 (which sources) and D-03 (working papers vs published versions).
- **Primary contrast.** For each measure, the post-period mean (or dispersion statistic) minus the pre-period value, with a 95% interval from a bootstrap that resamples papers within calendar month.
- **Pre-trend check.** Fit a linear trend to the pre-period monthly series and extend it into the post period. Whether the decision rule is applied to the raw post–pre difference or to the gap from the extended trend is open decision D-04. Both are always shown.
- **Second source.** The same contrast is computed on the second source (D-02). The label uses both.

## Decision rule, applied identically to every hypothesis

| Label | Condition |
|---|---|
| **Supported** | Primary measure moves in the expected direction, the 95% interval excludes zero, and the second source shows the same sign. |
| **Mixed** | Primary measure meets the first two conditions, but the second source has the opposite sign or an interval that includes zero; **or** the primary measure is supported and the pre-named secondary measure is not. |
| **Not supported** | Primary measure's interval includes zero, or the point estimate has the opposite sign. |

A result in the opposite direction is reported as "Not supported (opposite direction)". A measure that fails validation (see below) is reported with the label "Measure not validated" and no Supported/Not supported label.

**Validation threshold for LLM-coded measures** (agreement with the author's hand labels on ~200 papers): Cohen's kappa ≥ 0.60 for categorical codes, Spearman ρ ≥ 0.60 for ordinal codes. Below that, the measure is shown but flagged.

---

## H1 — Polish and readability

- **Claim.** After late 2022, abstracts read as more polished and more readable, and become more uniform on these measures. The change is largest for papers whose authors are based in non-English-speaking countries.
- **Primary measure.** Grammar and style error rate per 100 words (LanguageTool, open source).
- **Secondary measure.** Flesch–Kincaid grade level, plus MTLD lexical diversity.
- **Uniformity measure.** Cross-paper standard deviation and interquartile range of each measure, by half-year.
- **Expected sign.** Error rate down; dispersion down; the drop in error rate larger for the non-English-country group than the English-country group (the group gap narrows).
- **Counts against.** Error rate does not fall; or dispersion does not fall; or the English / non-English gap does not narrow.
- **Rival explanations to report.** Wider use of grammar tools (Grammarly, Writefull) before 2022; changes in journal copy-editing; changes in which countries' authors are in the sample; publication lags that place pre-2022 writing in the post period.

## H2 — Breadth

- **Claim.** Papers cover more ground after late 2022.
- **Primary measure.** Number of references per paper (OpenAlex `referenced_works`).
- **Secondary measures.** Number of distinct methods mentioned (LLM-coded from the abstract); number of specifications or robustness checks mentioned (LLM-coded); number of distinct subfields among cited works.
- **Expected sign.** All up.
- **Counts against.** References per paper flat or down.
- **Rival explanations.** Journal reference-list policies; longer online appendices; better reference capture by OpenAlex over time; abstracts listing more items because of word-limit changes.

## H3 — Distinctiveness

- **Claim.** Papers become less distinctive: closer to their nearest neighbours among papers from the prior 12 months. The drop is largest in crowded subfields.
- **Primary measure.** Mean cosine distance from a paper's abstract embedding to its 10 nearest neighbours among papers in the prior 12 months (same source).
- **Crowded subfields.** Subfields in the top third of pre-period paper density.
- **Expected sign.** Distance down overall; down more in crowded subfields.
- **Counts against.** Distance flat or up; or no larger fall in crowded subfields.
- **Rival explanations.** Growth in the number of papers mechanically shrinks nearest-neighbour distances (the measure will also be shown with a fixed-size random comparison pool); topic waves (COVID, inflation); a shared house style from AI-assisted writing that changes wording without changing ideas.

## H4 — Theory share

- **Claim.** The share of theoretical content falls relative to empirical and computational content.
- **Primary measure.** Share of papers LLM-coded as "theory" among all papers.
- **Secondary measure.** Share coded as having a theoretical framework of depth ≥ 2 on a 0–3 scale.
- **Expected sign.** Both down.
- **Counts against.** Theory share flat or up.
- **Rival explanations.** A long-running decline in theory share that began before 2022; changes in which journals or working-paper series are in the sample; growth of applied fields.

## H5 — Widening dispersion in depth

- **Claim.** The spread of depth measures widens, not only the mean.
- **Primary measure.** 90th-minus-10th percentile gap of theoretical-framework depth (0–3, LLM-coded) and of references per paper.
- **Secondary measure.** Standard deviation of the same.
- **Expected sign.** Gap up.
- **Counts against.** Gap flat or narrowing.
- **Rival explanations.** A change in the mix of sources or fields; the coding scale compressing at the top or bottom.

## H6 — Differences by career stage and coding background

- **Claim.** The post–pre changes in H1–H5 differ by career stage and by coding background.
- **Career stage.** Years since the author's first indexed paper (≤ 5, 6–15, > 15), assigned from the most senior author on the paper (open decision D-06).
- **Coding background.** Proxy from the author's publication history before 2022 (open decision D-07).
- **Expected direction.** Not pre-specified unless the author sets one under D-08. Two-sided: any group difference whose interval excludes zero counts.
- **Counts against.** Group differences with intervals that include zero for every H1–H5 primary measure.
- **Rival explanations.** Career-stage proxies built from indexed publications misclassify people with gaps or name changes; group composition shifts over time.

## H7 — Exploratory: collaboration across career stages

Labelled **exploratory** from the start. Measures the share of papers whose author team mixes career stages (e.g. at least one ≤ 5-year author and at least one > 15-year author), and the share of single-authored papers, before and after. No decision label; shown as a description only. Depends on the career-stage proxy in H6.

---

## Extensive-margin descriptives (no hypothesis label)

Papers per author per year, entry of new authors (first indexed paper), and splits by career stage, country, and English / non-English country. Shown as descriptions with the same caveats; no Supported / Not supported label.

---

## Amendment log

| Date | Change | Reason | Before or after seeing results |
|---|---|---|---|
| 2026-11-26 | File created | — | Before any outcome measure was computed |
