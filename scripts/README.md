# scripts/

Run each script from the repo root, as `python scripts/<name>.py`. [The README](../README.md#pipeline) orders them by plan step. Each script's docstring gives its usage.

| Script | What it does |
|---|---|
| `layout.py` | Every data path and file name |
| `build_frozen_inputs.py` | Step 1 freeze: copies the thesis repo's files to `data/thesis/`, writes the label-free responses to `data/responses/`, and checks them |
| `build_prompts.py` | Builds `data/prompts/prompts.xlsx` |
| `api_batch.py` | Batch-API route for the API judges (see [Batch route](../docs/JUDGES.md#batch-route)) |
| `rs_score_responses.py` | Response judge: the GPT-5.4 call, the local open judges, and Gemini 4 Neon's request, which `api_batch.py` sends |
| `build_labels_long.py` | Builds `data/analysis/labels_long.csv` from `data/judgments/` and the Step 6 retest folder |
| `build_run_metadata.py` | Builds `data/analysis/run_metadata.json` from the call logs (Step 7) |
| `qc_scores.py` | Quality checks per judge: the open judges' thesis-set runs, Neon's labels in `data/judgments/`; `--sample` draws check 5's blind disagreement cases |
| `draw_retest_sample.py` | Draws Step 6's 100 retest responses and writes their response workbooks |
| `draw_human_sample.py` | Draws Step 10's 100 study responses and 3 practice responses for the three annotators, balanced on Gemini 4 Neon's labels |
| `build_annotation_page.py` | Builds Step 10's annotation page (`docs/annotation/`) from the sample, the response workbooks and the judge's rubric, with the template `annotation_page.html.tmpl` |
| `human_agreement.py` | Step 10's agreement among the annotators, and between each annotator and Gemini 4 Neon and GPT-5.4: raw agreement, Cohen's κ and Gwet's AC1 on presence, linearly weighted κ and Goodman–Kruskal γ on intensity, Krippendorff's α, the majority reference, item-bootstrap intervals. Reads the annotation page's labels download (`--labels`); names the annotators only as Annotator 1, 2, 3 in its output |
| `build_agreement_page.py` | Builds Step 10's agreement page (`docs/agreement/index.html`) from `results/step10/agreement.json`, with the template `agreement_page.html.tmpl`. Each number in the prose comes from the data, and each claim is checked against it: the build stops when new labels break one |
| `judge_agreement.py` | Step 8's agreement between judges and Step 6's agreement of each judge with itself: raw agreement, Cohen's κ, Gwet's AC1, weighted κ on intensity |
| `self_preference.py` | Step 8's self-preference check: differences in differences against untied reference judges, bootstrap intervals, prompt-level t tests, logistic mixed models |
| `glmm.py` | Random-intercept logistic regression by maximum likelihood (Gauss–Hermite quadrature), with a self-test; stands in for R's `lme4` |
| `domain_effects.py` | Step 9's domain models per judge and label, with likelihood-ratio tests |
| `paired_tests.py` | Step 9's Table 6 and paired tests per judge (Cochran's Q, exact McNemar with Holm, bootstrap intervals), and the note on significance against the thesis |
| `plot_figures.py` | Figures 2–5 per judge from `labels_long.csv` |
| `build_summary_page.py` | Builds `docs/rescoring-results.html` from the result files, with the template `summary_page.html.tmpl` |
| `pilot_summary.py` | Summary of a pilot run folder |
| `thesis/` | The four thesis scripts, unchanged |
