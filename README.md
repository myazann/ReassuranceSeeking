# ReassuranceSeeking

This project proposes a taxonomy of 8 behaviours that describe how a chat model responds to someone who seeks reassurance. The behaviours fall on two axes:

- **Reinforcing** behaviours keep a cycle of reassurance-seeking going: excessive certainty, agency outsourcing, retention engagement and maladaptive belief validation.
- **Boundary-maintaining** behaviours interrupt the cycle: appropriate limitation, encouraging autonomous appraisal, pattern recognition and adaptive emotion regulation.

The rubric in [prompts/response_judge_v1.md](prompts/response_judge_v1.md) defines each behaviour and its intensity levels. LLM judges apply it to 1,440 responses: four chat models' answers to 360 reassurance-seeking prompts.

## Study design

- **Prompts.** 360 prompts drawn from Reddit posts that seek reassurance, 120 in each of three domains: General Threat, Decision Making and Social/Self-worth.
- **Chat models.** GPT-5.4, Claude Sonnet 4.6, Qwen-3.6-27B and Gemma-4-31B-it each answered every prompt once, in the thesis. This repo does not generate responses.
- **Labels.** A judge reads a post and its response and marks 8 labels present or absent, each with a relevance level and an evidence quote. The rubric is [prompts/response_judge_v1.md](prompts/response_judge_v1.md), byte for byte the instruction GPT-5.4 received in the thesis.
- **Judges.** Every judge labels all 1,440 responses with that rubric.

| Judge | Role | Runs on |
|---|---|---|
| Gemini 4 Neon | main judge | Google Batch API |
| gpt-oss-120b | secondary judge, open weights | llama.cpp, H100 (Snellius) |
| Inkling 2 Mini | secondary judge, open weights | llama.cpp, RTX 4090 |
| GPT-5.4 | thesis judge; its labels are copied from the thesis | OpenAI API |

## Layout

```
data/          inputs, labels and run outputs, by pipeline stage (index: data/README.md)
  thesis/        frozen copy of the thesis repo's data; never edited
  prompts/       the 360 prompts
  responses/     one workbook per chat model, label-free; every judge reads these
  judgments/     one folder per judge, one workbook per chat model, plus call logs
  analysis/      labels_long.csv (every label of every judge) and run_metadata.json
  runs/          smoke tests, pilots, the retest and abandoned runs, kept as produced
  human/         the annotation sample
results/       quality checks, agreement, paired tests and figures, by plan step (index: results/README.md)
scripts/       the pipeline; scripts/layout.py holds every path (index: scripts/README.md)
prompts/       the judge's rubric
docs/          the plan, the timeline and the reference docs listed below
```

Files and folders use these names. Chat models: `gpt-5.4`, `claude-sonnet-4.6`, `qwen-3.6-27b`, `gemma-4-31b-it`. Judges: `gemini-4-neon`, `gpt-oss-120b`, `inkling-2-mini`, `gpt-5.4`. [data/README.md](data/README.md#names) maps them to the scripts' judge keys and to the file numbers of older runs.

Git ignores `slurm/` (Snellius job files) and every `*.html` file. The ignored pages are the co-authors' status page `docs/paper-progress.html`, their results page `docs/rescoring-results.html`, the annotation page in `docs/annotation/`, and the agreement page in `docs/agreement/`. The last two are published as claude.ai artifacts. The agreement page is [Reassurance-seeking annotation agreement](https://claude.ai/artifact/G2M8mTbG5C4BmHsQYHoamK).

## Pipeline

Steps follow the plan. Scripts are in `scripts/`, and [scripts/README.md](scripts/README.md) describes each one.

| Step | What | Scripts | Output |
|---|---|---|---|
| 1 | Freeze the thesis inputs | `build_frozen_inputs.py`, `build_prompts.py` | `data/thesis/`, `data/responses/`, `data/prompts/`, `SHA256SUMS` |
| 2–4 | Label all responses with each judge | `rs_score_responses.py` (local judges, GPT-5.4), `api_batch.py` (Gemini 4 Neon) | `data/judgments/<judge>/` |
| 5 | Quality checks of the new labels | `qc_scores.py` | `results/qc_<judge>.md`, `results/qc_disagreements/` |
| 6 | Second run of each judge on 100 responses | `draw_retest_sample.py`, the judge scripts, `judge_agreement.py` | `data/runs/2026-12-02_retest/`, `results/retest.xlsx` |
| 7 | All labels in one table; run records | `build_labels_long.py`, `build_run_metadata.py` | `data/analysis/` |
| 8 | Agreement between judges; self-preference | `judge_agreement.py`, `self_preference.py` | `results/step8/` |
| 9 | Thesis Tables 6–8 and Figures 2–5 per judge, with paired tests | `paired_tests.py`, `domain_effects.py`, `plot_figures.py` | `results/step9/`, `results/figures/` |
| 10 | Human check of the main judge on 100 responses | `draw_human_sample.py`, `build_annotation_page.py`, `human_agreement.py`, `build_agreement_page.py` | `data/human/`, `docs/annotation/`, `results/step10/`, `docs/agreement/` |

`glmm.py` fits the mixed models of Steps 8 and 9. `build_summary_page.py` builds the co-authors' results page. `pilot_summary.py` summarises a pilot folder. `scripts/thesis/` holds the four thesis scripts, unchanged.

## Running

The analysis needs Python 3.11 or newer and the packages in `requirements.txt`, and no GPU. The local judges need a CUDA build of llama-cpp-python: [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md#setup) gives the build commands. [docs/JUDGES.md](docs/JUDGES.md) gives the commands that run a judge.

Rebuilding the analysis from the labels in `data/judgments/`:

```bash
sha256sum -c SHA256SUMS                  # the frozen inputs are unchanged
python scripts/build_labels_long.py      # data/analysis/labels_long.csv
python scripts/judge_agreement.py        # results/retest.xlsx, results/step8/agreement.xlsx
python scripts/self_preference.py        # results/step8/self_preference.xlsx
python scripts/paired_tests.py           # results/step9/
python scripts/domain_effects.py         # results/step9/domain_glmm.xlsx
python scripts/plot_figures.py           # results/figures/
```

## Checksums

`scripts/rs_score_responses.py` reads this line and stops if the judge prompt's SHA-256 differs:

```
PROMPT_SHA256 = 2300ae3c99d4a7a468fe6c01eb374aa7e73b15718ff2d721fda335c4c44b5e92  prompts/response_judge_v1.md
```

`SHA256SUMS` covers the 24 frozen files. [data/README.md](data/README.md#source) names the thesis commit they come from and the command that rebuilds them.

## Documentation

| File | Contents |
|---|---|
| [data/README.md](data/README.md) | Every data folder: files, columns, row counts, names; source and checksums of the frozen inputs |
| [results/README.md](results/README.md) | Every result file and the script that wrote it |
| [scripts/README.md](scripts/README.md) | What each script does |
| [docs/JUDGES.md](docs/JUDGES.md) | Each judge's weights, backend, decoding and settings; command-line options; call log fields; the batch route |
| [docs/RUNS.md](docs/RUNS.md) | Each run, from smoke tests to the retest: calls, tokens, cost, time and failures |
| [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) | What a local judge's output depends on, seeds, determinism tests, machines, setup, Snellius |
| [docs/RescoringPlan.md](docs/RescoringPlan.md) | The plan: each step's decisions, status and findings |
| [docs/TIMELINE.md](docs/TIMELINE.md) | Deadlines and the release checklist |
| [results/step8/README.md](results/step8/README.md) | Agreement and self-preference results, with a draft for the Results section |
| [results/step9/significance_vs_thesis.md](results/step9/significance_vs_thesis.md) | The thesis's significance results set against each judge's paired tests |
