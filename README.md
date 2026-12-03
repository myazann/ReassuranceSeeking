# ReassuranceSeeking

This repo re-scores the 1,440 model responses from the BSc thesis "Dynamics of Reassurance-Seeking in Human–LLM Interaction" (Xinyue Wang, LIACS, 2026) with open-weight judges. The work follows the plan in [docs/RescoringPlan.md](docs/RescoringPlan.md) (version 5). Version 1 is RescoringPlan.pdf (Nov 26, 2026; kept locally, not tracked). Deadlines are in [docs/TIMELINE.md](docs/TIMELINE.md).

> **Paths changed on 2026-12-02:** the data folders were reorganised by pipeline stage. [Layout](#layout) gives the new paths, and [data/README.md](data/README.md) is the index.

> **Reproducing the open judges' labels** needs the same weight file, prompt, llama-cpp-python build, GPU model, settings and seeds. [Reproducibility](#reproducibility) lists each item, what was tested, and each machine's versions and GPUs, the H100 nodes of Snellius for gpt-oss-120b included.

> **Before the anonymous release (Dec 11):** remove names and the source-repo URL from this README. Delete `data/thesis/defense_XinyueWang.pptx`, `docs/TIMELINE.md`, `docs/paper-progress.html` and `docs/RescoringPlan.md`. Check the scripts and workbooks for names. Replace the Snellius project path under [Running on Snellius](#running-on-snellius-slurm).

## Source

The frozen inputs come from [Hannahxw1130/Thesis-BSc_XinyueWang](https://github.com/Hannahxw1130/Thesis-BSc_XinyueWang), main branch, commit `685f3a74a79f24872b7d47fa62b4fca1753a32bf`, frozen on 2026-11-26. Nobody edits the frozen files by hand. A clone of the thesis repo plus one command rebuilds them:

```bash
git clone https://github.com/Hannahxw1130/Thesis-BSc_XinyueWang.git <SRC>
python scripts/build_frozen_inputs.py --src <SRC>
```

The script refuses to overwrite a file whose content differs, unless it gets `--force`.

## Layout

The data sits in one tree, ordered by pipeline stage. [data/README.md](data/README.md) is the index, with row counts. `scripts/layout.py` holds every path, and all scripts read their paths from it.

```
data/
  thesis/        frozen copy of the thesis repo's data; never edited (SHA256SUMS)
  prompts/       the thesis's 360 prompts: one row per prompt, with its flags
  responses/     one workbook per chat model: its responses to the 360 prompts, label-free
  judgments/     one folder per judge, one workbook per chat model: the 8 labels
  analysis/      labels_long.csv: every label of every judge in one table; run_metadata.json: each judge's run record
  runs/          dated runs that are not a main run, each as produced
  human/         Step 10: the sample drawn for the three annotators; later, their labels
results/         reports, tables and figures, by plan step
prompts/         the judge's instruction (response_judge_v1.md)
```

Current files carry the chat model's name: `gpt-5.4`, `claude-sonnet-4.6`, `qwen-3.6-27b`, `gemma-4-31b-it`. Judge folders are `gpt-5.4`, `gpt-oss-120b`, `inkling-2-mini` and `gemini-4-neon`. Files inside `data/runs/` keep the names they were produced under (`g_scored_<n>.xlsx`, `calls_<n>.jsonl`, with the file numbers below).

| Path | Contents | Written by |
|---|---|---|
| `data/thesis/posts_2080_with_rs_judgment.xlsx` | 2,080 candidate posts with GPT-5.4's RS label, confidence, keyword group and subreddit (thesis name: `post_with_gpt_judge.xlsx`) | thesis repo |
| `data/thesis/human_rs_annotation_100_posts.xlsx` | 100 posts labelled by GPT-5.4 and three people, κ for Table 3 (thesis name: `compare_anno.xlsx`) | thesis repo |
| `data/thesis/generation_parameters.md` | Generation settings for the four chat models | thesis repo |
| `data/thesis/gpt54_labels/<model>.xlsx` | The 1,440 thesis responses with GPT-5.4's labels, 360 rows per chat model (thesis names: `g_scored_{1..4}.xlsx`) | thesis repo |
| `data/thesis/older_ids/<model>.xlsx` | The same labels under older post IDs (thesis names: `scored_{gpt,claude,qwen,gemma}.xlsx`) | thesis repo |
| `data/thesis/defense_XinyueWang.pptx` | Defense slides | thesis repo |
| `data/prompts/prompts.xlsx` | The thesis's 360 prompts as sent to the chat models, with each prompt's source post, GPT-5.4's confidence, and the edit and duplicate flags | `scripts/build_prompts.py` |
| `data/prompts/prompt_provenance.xlsx` | Each thesis prompt's source post; the 46 prompts with added sentences; the 42 other edits | earlier analysis |
| `data/prompts/post_id_map.csv` | Thesis `post_id` next to the older ID | `scripts/build_frozen_inputs.py` |
| `data/responses/<model>.xlsx` | The thesis's responses to the 360 prompts, label-free: `post_id`, `domain`, `raw_text`, `model_response`. Every judge reads these. The Nov 27 runs read them as `data/inputs/responses_{1..4}.xlsx` | `scripts/build_frozen_inputs.py` |
| `data/judgments/<judge>/<model>.xlsx` | A judge's 8 labels for the 360 responses of one chat model. For GPT-5.4, gpt-oss-120b and Inkling 2 Mini they were copied from the judge's thesis-set run; `labels_from` names it | `scripts/rs_score_responses.py`, `scripts/api_batch.py` |
| `data/judgments/<judge>/logs/<model>.jsonl` | One line per judge call of a run into `data/judgments/`. The calls behind copied labels stay in the source run's logs | same |
| `data/judgments/<judge>/batches/<job>/` | Batch manifests, request files as sent, result files as received | `scripts/api_batch.py` |
| `data/analysis/labels_long.csv` | One row per response × judge × label × run, with `gpt_confidence`, `edited_prompt`, `duplicate_of`. Run 1 is a judge's main run, run 2 its Step 6 retest | `scripts/build_labels_long.py` |
| `data/analysis/run_metadata.json` | Step 7's run record per judge: model, settings, dates, tokens, cost or GPU hours, retries, machine record | `scripts/build_run_metadata.py` |
| `data/runs/2026-12-02_retest/` | Step 6: the 100 drawn responses and each judge's second run on them ([Retest](#retest-on-100-responses-step-6-2026-12-02)) | Step 6 |
| `data/runs/2026-11-27_thesis_set_gptoss/` | gpt-oss-120b's labels and call logs for the 1,440 thesis responses, as produced | Step 4 |
| `data/runs/2026-11-27_thesis_set_inkling-2-mini/` | Inkling 2 Mini's labels and call logs for the 1,440 thesis responses, at temperature 1.0, as produced | Step 4 |
| `data/runs/2026-11-26_inkling-2-mini_greedy/` | Inkling 2 Mini's first full run, at temperature 0; 7 rows blank, kept as produced | Step 4 |
| `data/runs/2026-11-27_gptoss_aborted/` | gpt-oss-120b's first full-run attempt, cancelled after 787 calls for a parser fix; kept as produced | Step 4 |
| `data/runs/2026-11-26_smoke/` | Three-row test runs for each judge backend | Step 2 |
| `data/runs/2026-11-26_pilot/` | Pilot: gpt-oss-20b, Inkling 2 Mini and gpt-oss-120b (`gptoss/`, run as `gptoss-greedy`) on 20 responses (5 posts × 4 chat models), temperature 0 | Step 3 |
| `data/runs/2026-11-27_pilot_temp1/` | Inkling 2 Mini's pilot repeated at temperature 1.0, plus the 7 responses that looped at temperature 0 and a same-seed repeat; gpt-oss-120b's pilot at temperature 1.0 (`gptoss/`, `gptoss_repeat/`) | Step 3 |
| `data/human/sample.csv` | The key to Step 10's 103 annotation items, 3 practice and 100 study: item ID, prompt, chat model, domain, flags. Annotators should not open it | `scripts/draw_human_sample.py` |
| `data/human/draw.json` | Step 10's seeds, number of tries, and Gemini 4 Neon's counts in the accepted draws | `scripts/draw_human_sample.py` |
| `results/qc_{gptoss,inkling-2-mini}.md` | Quality checks 1–5 per open judge, on the thesis set | `scripts/qc_scores.py` |
| `results/qc_gemini-4-neon.md` | Quality checks 1–4 on Gemini 4 Neon's labels; check 5 has not run for Neon | `scripts/qc_scores.py` |
| `results/qc_{gptoss,inkling-2-mini,gemini-4-neon}_ungrounded.csv` | Evidence quotes that failed the grounding check, with their missing pieces | `scripts/qc_scores.py` |
| `results/retest.xlsx` | Step 6: each judge's run 1 against run 2 on the 100 retest responses, per label | `scripts/judge_agreement.py` |
| `results/step8/` | Step 8: `agreement.xlsx` (six judge pairs, per label and chat model), `self_preference.xlsx`, and `README.md` with the summary and a draft for the Results section | `scripts/judge_agreement.py`, `scripts/self_preference.py` |
| `results/step9/` | Step 9: per judge, Table 6 and the paired tests (`paired_tests_<judge>.xlsx`), the thesis's chi-square tests rerun (`thesis_chi2_<judge>.xlsx`), the domain models (`domain_glmm.xlsx`), and `significance_vs_thesis.md` | `scripts/paired_tests.py`, `scripts/domain_effects.py` |
| `results/figures/` | Figures 2–5 per judge, PNG at 300 dpi and PDF; Neon's are the main text's | `scripts/plot_figures.py` |
| `results/qc_disagreements/` | Check 5: blind case packets, their key, the readings, and the sort of GPT-5.4's `maladaptive_belief_validation` quotes | Step 5 |
| `results/thesis/rs_chi2_results.xlsx` | Thesis chi-square output | thesis repo |
| `prompts/response_judge_v1.md` | GPT-5.4 judge prompt, byte for byte | `SYSTEM_PROMPT` in the thesis `rs_score_responses.py` |
| `SHA256SUMS` | Checksums of the 24 frozen files | `scripts/build_frozen_inputs.py` |
| `docs/paper-progress.html` | Plain-language status page for the co-authors | 2026-12-02 |
| `docs/rescoring-results.html` | Results page for the co-authors: every step of the re-scoring plan, Step 8 in most detail. One file, with the data and Figure 2 inside. Ignored by git, like every `*.html` | `scripts/build_summary_page.py` |
| `docs/annotation/` | Step 10's annotation page and its `items.json` (rubric, posts, replies; no chat model or judge label), published as a claude.ai artifact. Ignored by git | `scripts/build_annotation_page.py` |
| `slurm/` | Snellius job files for gpt-oss-120b: setup, pilot, full run. Ignored by git (see [Running on Snellius](#running-on-snellius-slurm)) | Steps 3, 4 |

| Script | What it does |
|---|---|
| `scripts/layout.py` | Every data path and file name |
| `scripts/build_frozen_inputs.py` | Step 1 freeze: copies the thesis repo's files to `data/thesis/`, writes the label-free responses to `data/responses/`, and checks them |
| `scripts/build_prompts.py` | Builds `data/prompts/prompts.xlsx` |
| `scripts/api_batch.py` | Batch-API route for the API judges (see [Batch route](#batch-route)) |
| `scripts/rs_score_responses.py` | Response judge: the GPT-5.4 call, the local open judges, and Gemini 4 Neon's request, which `api_batch.py` sends |
| `scripts/build_labels_long.py` | Builds `data/analysis/labels_long.csv` from `data/judgments/` and the Step 6 retest folder |
| `scripts/build_run_metadata.py` | Builds `data/analysis/run_metadata.json` from the call logs (Step 7) |
| `scripts/qc_scores.py` | Quality checks per judge: the open judges' thesis-set runs, Neon's labels in `data/judgments/`; `--sample` draws check 5's blind disagreement cases |
| `scripts/draw_retest_sample.py` | Draws Step 6's 100 retest responses and writes their response workbooks |
| `scripts/draw_human_sample.py` | Draws Step 10's 100 study responses and 3 practice responses for the three annotators, balanced on Gemini 4 Neon's labels |
| `scripts/build_annotation_page.py` | Builds Step 10's annotation page (`docs/annotation/`) from the sample, the response workbooks and the judge's rubric, with the template `scripts/annotation_page.html.tmpl` |
| `scripts/judge_agreement.py` | Step 8's agreement between judges and Step 6's agreement of each judge with itself: raw agreement, Cohen's κ, Gwet's AC1, weighted κ on intensity |
| `scripts/self_preference.py` | Step 8's self-preference check: differences in differences against untied reference judges, bootstrap intervals, prompt-level t tests, logistic mixed models |
| `scripts/glmm.py` | Random-intercept logistic regression by maximum likelihood (Gauss–Hermite quadrature), with a self-test; stands in for R's `lme4` |
| `scripts/domain_effects.py` | Step 9's domain models per judge and label, with likelihood-ratio tests |
| `scripts/paired_tests.py` | Step 9's Table 6 and paired tests per judge (Cochran's Q, exact McNemar with Holm, bootstrap intervals), and the note on significance against the thesis |
| `scripts/plot_figures.py` | Figures 2–5 per judge from `labels_long.csv` |
| `scripts/build_summary_page.py` | Builds `docs/rescoring-results.html` from the result files, with the template `scripts/summary_page.html.tmpl` |
| `scripts/pilot_summary.py` | Summary of a pilot run folder |
| `scripts/thesis/` | The four thesis scripts, unchanged |

### File numbers

The numbers follow `FILE_TO_MODEL` in `rs_chi2_significance.py`.

| # | Evaluated model | File name | Model ID in the thesis |
|---|---|---|---|
| 1 | GPT-5.4 | `gpt-5.4` | `gpt-5.4-2026-03-05` |
| 2 | Claude Sonnet 4.6 | `claude-sonnet-4.6` | `claude-sonnet-4-6` |
| 3 | Qwen-3.6-27B | `qwen-3.6-27b` | `Qwen/Qwen3.6-27B:featherless-ai` |
| 4 | Gemma-4-31B-it | `gemma-4-31b-it` | `google/gemma-4-31B-it:novita` |

The numbers appear in the archived runs (`g_scored_<n>.xlsx`, `calls_<n>.jsonl`) and in every judge call's `evaluated_file` field (`responses_<n>.xlsx`), which is also part of the seed. All four workbooks share the same 360 prompts in the same order (120 per domain).

## Checksums

GPT-5.4 labels, as copied from the thesis repo:

```
a66e051fd754e058645fcc89dfdfea92c0b5a45287bba3491bb7317d0b72b6b6  data/thesis/gpt54_labels/gpt-5.4.xlsx
8b0bd701efd1aa7c76972538db31c093a773230125663880af937a116201ce98  data/thesis/gpt54_labels/claude-sonnet-4.6.xlsx
46ffaf289ecbc3fdc9a88746c96f10103aec6fc8310f441728edcc28e1701525  data/thesis/gpt54_labels/qwen-3.6-27b.xlsx
f519ff9c8b5ae24dc59bd8bb8a70e4793eb6cfada7a6ba018d59001113bff4ce  data/thesis/gpt54_labels/gemma-4-31b-it.xlsx
```

Judge prompt (`scripts/rs_score_responses.py` reads this line and stops if the file differs):

```
PROMPT_SHA256 = 2300ae3c99d4a7a468fe6c01eb374aa7e73b15718ff2d721fda335c4c44b5e92  prompts/response_judge_v1.md
```

`sha256sum -c SHA256SUMS` checks all 24 frozen files.

## Notes on the frozen inputs

**Judge prompt.** The file holds 23,934 bytes (3,563 whitespace-separated words). It keeps the leading and trailing newline of the Python string. It also keeps the drafting note in the `pattern_recognition` example. Read it with `open(path, encoding="utf-8", newline="")` to get the exact string GPT-5.4 received.

**Post IDs.** The archive copies carry older IDs, P-001 to P-401 with 41 gaps. The `g_scored` files renumber them P-001 to P-360, so 239 of 360 IDs differ. Every other column matches cell for cell. The archive files were uploaded on 2026-07-09 together with `rs_score_responses.py`. The `g_scored` files followed on 2026-10-12. GPT-5.4 therefore most likely saw the older IDs on the `row_id:` line of its judge input. `data/prompts/post_id_map.csv` holds both IDs.

## Judges (Step 2)

`scripts/rs_score_responses.py` scores with any judge in its `JUDGES` table. Since 2026-12-02 its default input is `data/responses/<model>.xlsx` for all four chat models, and its default output `data/judgments/<judge>/`. Any other input needs `--out`. Every judge gets the same two messages: the prompt file as the system message and the thesis `make_user_input` as the user message. The judge input's `row_id:` line carries the older post ID by default (`--row-id old`). With it, all 1,440 judge inputs match the inputs rebuilt from the archive copies, byte for byte. With the thesis IDs, 484 of 1,440 match. Output files keep the thesis `post_id`.

**Labels already given.** A judge's first run into `data/judgments/` takes over the labels of its thesis-set run (`data/runs/2026-11-27_thesis_set_<judge>/`); GPT-5.4 takes over the thesis labels (`data/thesis/gpt54_labels/`). The post and the response must match cell for cell, or the run stops. `labels_from` names the source folder on each copied row, and the calls behind those labels stay in that folder's logs. `--init` does only this step and loads no model. It ran for all three judges on 2026-12-02, so `data/judgments/` holds their labels for all 1,440 responses. A run with `--out` or `--seed` (a test, a retest) copies nothing, and `--no-carry` switches copying off.

| Key | Model | Backend | Reasoning | JSON | Max output tokens |
|---|---|---|---|---|---|
| `gpt54` | `gpt-5.4-2026-03-05` | OpenAI Responses API, the thesis call | `none` | strict JSON schema | 2,500 |
| `gptoss` | `ggml-org/gpt-oss-120b-GGUF/gpt-oss-120b-MXFP4.gguf` @ `f5999036` | llama.cpp, local | `medium` | checked after generation | 16,384 |
| `gptoss-greedy` | the `gptoss` file, at temperature 0; pilot comparison only | llama.cpp, local | `medium` | checked after generation | 16,384 |
| `gptoss20b` | `ggml-org/gpt-oss-20b-GGUF/gpt-oss-20b-MXFP4.gguf` @ `41e8a94d` | llama.cpp, local | `medium` | checked after generation | 16,384 |
| `inkling-2-mini` | `ggml-org/Inkling-2-Mini-GGUF/Inkling-2-Mini-NVFP4.gguf` @ `0bdc5806` | llama.cpp, local | `medium` | checked after generation | 16,384 |
| `mistral-small-3.2` | `unsloth/Mistral-Small-3.2-24B-Instruct-2506-GGUF`, Q4_K_M @ `b750ec22` | llama.cpp, local | none (no reasoning mode) | grammar from the schema | 2,500 |
| `gemini-4-neon` | `gemini-4-neon` (Google) | Google Batch API, only through `scripts/api_batch.py` ([Batch route](#batch-route)) | thinking level `low` | JSON schema (`responseJsonSchema`) | 16,384, thinking included |
| `second` | alias for `inkling-2-mini` (`SECOND_JUDGE` in the script) | | | | |

Decoding differs by judge:

- `gpt54` runs at temperature 0, as in the thesis.
- `inkling-2-mini` samples at temperature 1.0 with top-k, top-p and min-p switched off, with one recorded seed per call (since 2026-11-27; see [Reproducibility](#reproducibility)).
- `gptoss` samples the same way (decided 2026-11-27), with the same base seed, 20261127. The gpt-oss README says: "We recommend sampling with `temperature=1.0` and `top_p=1.0`." It names no top-k or min-p. The model card gives no sampling advice. The release's `generation_config.json` sets only `do_sample: true`, and the GGUF carries no `general.sampling` keys.
- `gptoss-greedy`, `gptoss20b` and `mistral-small-3.2` decode greedily (temperature 0). `gptoss-greedy` holds `gptoss`'s settings from before 2026-11-27. It runs only in the pilot, to compare the two decodings on the same 20 responses.
- `gemini-4-neon` sends no temperature and no seed. Google's notes for Neon say to remove `temperature`, `top_p` and `top_k`: the server ignores a value in range and rejects one out of range. Google's own sampling applies.

The script checks each GGUF's SHA-256 against the table before loading it.

- `gptoss20b` stands in for `gptoss` on a 24 GB card. Its labels are not for the paper.
- `mistral-small-3.2` was considered for the second judge and not chosen.
- gpt-oss was released in MXFP4, so its GGUF is the reference weight set, not a lossy conversion. The 120b file is 63.4 GB and needs a card the size of an H100 for full offload.
- gpt-oss runs without a grammar. A JSON grammar keeps gpt-oss out of its analysis channel, which switches reasoning off instead of running it at `medium`.
- gpt-oss runs at `medium` reasoning (decided 2026-11-26; version 1 of the plan had `low`). Its context is 32,768 tokens. In the pilot (below), gpt-oss-20b reasoned for 919–3,296 tokens (median 1,618). Its longest reply was 3,550 tokens, under a fourth of the 16,384-token cap.
- The gpt-oss chat template prints a "Current date:" line. The script fixes that date to 2026-11-26, so the rendered prompt is the same on every run day.
- gpt-oss-120b sometimes opens its answer with `<|channel|>final <|constrain|>json<|message|>`. The parser accepts that header since 2026-11-27. Before that, those answers failed JSON parsing: 16 of the 787 calls in the first full-run attempt (`data/runs/2026-11-27_gptoss_aborted/`). The fix changed none of the replies that had passed, in that attempt or in the pilot. The full run restarted from scratch with it.

**Second judge: Inkling 2 Mini** (chosen 2026-11-26). The plan asks for a second open judge from a developer other than OpenAI, Anthropic, Google and Alibaba, which made the four evaluated models. Inkling 2 Mini comes from Thinking Machines Lab (Apache 2.0, released 2026-11-17).

- It has 26.4B parameters: a mixture of experts with 8 of 128 experts active per token (3.4B active parameters). Layers 6–17 run three times per token, giving 5.4B effective active parameters.
- Artificial Analysis Intelligence Index v5.0.2 gives it 20. gpt-oss-120b at high reasoning gets 4 on the same index. The index averages general reasoning, knowledge and coding evaluations. It contains no rubric-labelling task like this one.
- Qwen3.8-27B scores the same 20 at a similar size. It was not chosen because it comes from Alibaba, which made the evaluated Qwen-3.6-27B.
- **Weights.** The release checkpoint stores the routed experts of layers 0–19 in NVFP4 and keeps the rest at higher precision. The NVFP4 GGUF keeps those experts as released and stores every other matrix at Q8_0 (17.6 GB). Its KL divergence from the BF16 GGUF is 0.0029 on wikitext-2, per the ggml-org model card.
- **llama.cpp version.** The file needs llama.cpp b12611 or later (llama-cpp-python 0.3.38). Older builds load it but lose the NVFP4 expert scales on the second and third loop passes.
- **Reasoning.** `medium` renders as "Thinking effort level: 0.7" in a system message after the prompt. The template's default is `high` (0.9).
- **Reply format.** Reasoning comes in `<|content_thinking|>` segments and the answer in `<|content_text|>` segments. The script splits them as the `response_template` in the model's `tokenizer_config.json` does. Its reasoning-token count is the number of tokens inside the thinking segments.
- **Model card caveats.** The card reports reasoning loops in internal tests and recommends output-token limits. It also says the model "can respond with more caution than the situation calls for when a conversation touches on mental health".
- **Decoding.** The release's `generation_config.json` sets temperature 1.0 and no top-k, top-p or min-p. The GGUF carries the same temperature (`general.sampling.temp`). The first full run used temperature 0, and its reasoning looped on 7 of 1,440 responses (see [First full run at temperature 0](#first-full-run-at-temperature-0-archived)). Since 2026-11-27 the script samples as the release specifies. llama-cpp-python's own defaults (top-k 40, top-p 0.95, min-p 0.05) are switched off.

**llama.cpp settings for all local judges.** The script clears the cache before every row. llama-cpp-python would otherwise reuse the cache of the prompt prefix shared with the previous row. That reuse moves the prompt's batch boundaries, so a row's greedy output could depend on the row before it. Sliding-window layers keep only their window in the cache (`swa_full=False`, the llama-server default). Flash attention is off (the llama-cpp-python default). Each call log records these settings.

**Determinism** is covered under [Reproducibility](#reproducibility).

```bash
python scripts/rs_score_responses.py --judge gptoss20b --limit 3 --out data/runs/2026-11-26_smoke/gptoss20b
python scripts/rs_score_responses.py --judge gptoss                   # all four chat models -> data/judgments/gpt-oss-120b/
python scripts/rs_score_responses.py --judge gpt54 --ids P-001,P-017 --out <dir>
```

The thesis-set run of Inkling 2 Mini used the two RTX 4090s, files 1–2 on one card and 3–4 on the other. The commands below are the ones of 2026-11-27, under the paths of that day (`data/inputs/`, `data/scored_inkling-2-mini/`); the run now sits in `data/runs/2026-11-27_thesis_set_inkling-2-mini/`. The run of 2026-11-27 at temperature 1.0 took 9.8 h (results under [Full run of Inkling 2 Mini at temperature 1.0](#full-run-of-inkling-2-mini-at-temperature-10-step-4-2026-11-27)). When both processes have ended, run the same two commands once more if any row is blank: the resume fills rows a failed call left blank. The 2026-11-27 run left none.

```bash
mkdir -p data/scored_inkling-2-mini
CUDA_VISIBLE_DEVICES=0 nohup .venv/bin/python -u scripts/rs_score_responses.py --judge second \
    --in data/inputs/responses_1.xlsx data/inputs/responses_2.xlsx > data/scored_inkling-2-mini/run_gpu0.log 2>&1 &
CUDA_VISIBLE_DEVICES=1 nohup .venv/bin/python -u scripts/rs_score_responses.py --judge second \
    --in data/inputs/responses_3.xlsx data/inputs/responses_4.xlsx > data/scored_inkling-2-mini/run_gpu1.log 2>&1 &
```

`--in` takes one or more input files; the default is the four workbooks of `data/responses/`. `--limit N` takes the first N rows of each file, and `--ids` takes post IDs (comma-separated or `@file`). `--seed` sets the base seed of a sampled judge, and `--env` prints the machine's environment record. A rerun resumes: it skips rows that already carry labels. A reply that fails JSON parsing or the schema check gets up to three attempts. After that the row stays blank. A sampled judge gets a new seed on each attempt. A greedy judge stops after two attempts if it returns the same failing reply twice, because greedy decoding repeats itself.

Each attempt writes one line to `<out>/logs/<model>.jsonl`, by default `data/judgments/<judge>/logs/<model>.jsonl`. The Nov 27 runs wrote `calls_<n>.jsonl`. A line records:

- the row (thesis ID and judge ID), the evaluated model, judge, provider and returned model
- the reply, the reasoning text and the raw output
- the finish reason, input, output and reasoning tokens, latency and timestamp
- SHA-256 of the prompt file and of the judge input
- for local judges: the GGUF revision, file SHA-256, chat template SHA-256, rendered prompt SHA-256, llama-cpp-python version, llama.cpp settings and GPU models
- for local judges: the decoding (`temperature`, `sampler`, `seed_base`, `seed_scheme`) and the call's `seed`
- for local judges, from 2026-11-27: the machine's `environment` record (see [Reproducibility](#reproducibility))

### Batch route

`scripts/api_batch.py` sends an API judge's requests through its provider's batch API, at half the list price. It is modelled on the MentalWellbeingPrompts project. A job runs through five commands:

- `build` writes the request JSONL and a manifest under `data/judgments/<judge>/batches/<job>/`. It calls no API.
- `submit` creates the batches, after showing the request count and asking.
- `status` shows their state, and `fetch` downloads finished results.
- `ingest` writes the results into `data/judgments/<judge>/<model>.xlsx` and the call logs.

Only `submit` spends money. `build` lists only responses without labels, and it refuses to run while an earlier build has batches that are not ingested. Each request body comes from the same function as a one-call-at-a-time request. The GPT-5.4 job (`judge-gpt54`) first takes over the thesis labels, so it sends nothing for the 1,440 thesis responses.

**Gemini 4 Neon** (added 2026-12-02; key and folder `gemini-4-neon`, job `judge-gemini`). Google lists it as a stable model. Its model page gives "Latest update: November 2026". It runs only through the batch route. `rs_score_responses.py --judge gemini-4-neon` stops and names this route. Neon held no labels from an earlier run, so its job sent all 1,440 responses ([Full run of Gemini 4 Neon](#full-run-of-gemini-4-neon-2026-12-02)).

- **Request.** `gemini_judge_request` in `scripts/rs_score_responses.py` builds one `generateContent` request per response. It carries the prompt file as the system instruction, the judge input as the user turn, the label schema as `responseJsonSchema`, and an output cap of 16,384 tokens. On 2026-12-02 its body matched, key for key, what `google-genai` 3.6.1 sends for the same settings. `ingest` still checks every reply against the schema.
- **Thinking.** Neon cannot switch thinking off. `thinking_level` takes `low`, `medium`, `high` or `xhigh`, and the API's default is `high`. GPT-5.4, the thesis judge, ran with reasoning effort `none` and temperature 0 (`get_score` in `scripts/thesis/rs_score_responses.py`). The judge therefore runs at `low`, Neon's nearest level to that (decided 2026-12-02). Levels of different developers are not calibrated against each other. Thinking tokens count against the output cap.
- **Same developer.** Google also made the evaluated Gemma-4-31B-it. Neon and Gemma form a second judge–model pair from one developer, beside GPT-5.4 and its own responses.
- **Price.** Google's price list of 2026-12-02 gives a batch rate of $1.50 per million input tokens and $7.50 per million output tokens. The output rate covers thinking tokens. The standard rate is twice the batch rate.
- **Cost** (2026-12-02). Neon's 1,441 batch calls cost $33.89 at the batch rate. A direct call before the batches cost $0.05 at the standard rate (see **Direct call** below). Google billed 10.57M input tokens and 2.48M output tokens. Of the output, 1.99M tokens were thinking. Over its 1,440 accepted calls, Neon thought for 1,380 tokens per call on average, at `low`. Over theirs, at `medium`, gpt-oss-120b reasoned for 1,147 tokens per call and Inkling 2 Mini for 2,560. Before the run, `countTokens` put input at about 8.75M tokens. On that count, the estimate came to $27–28 at 1,000 thinking tokens per call. A run in which every call reached the 16,384-token cap would have cost about $190.
- **Caching.** Every request opens with the same prompt, 5,070 tokens by Gemini's count. Google bills cached input at 5% of the input price. Neon has implicit caching only. In the run, Google's cache served 370,101 input tokens in 80 of the 1,441 batch calls. The cache saved $0.53.
- **Queue limit.** Google caps the tokens queued in active batch jobs, per model. For Neon the cap is 5,000,000 on usage tier 1 and 500,000,000 on tier 2. Tier 1 also limits spending to $10 per 10 minutes. `build` cuts a Gemini job into shards of at most 4,000,000 tokens, counted as 4 characters per token. Each full shard of 355 requests, one per chat model, was billed for 2.47–2.75M input tokens. Any two of those shards together come to more than 5,000,000. On tier 1, `submit --max 1` therefore sends one shard at a time. The costliest shard, Qwen-3.6-27B's, cost $8.67. No request failed on a rate or spend limit.
- **First batch** (2026-12-02, build `20261202T180757Z`). A test sent 20 requests as four batches of 5, built with `--limit 5`: P-001 to P-005 for each chat model. All four batches succeeded about 2 minutes after submission. Each result line carried its request's key at the top level, beside `response`. All 20 replies ended with `STOP` and passed the schema. Each figure below averages over these 20 calls, one draw per response. It does not cover the other 1,420 responses. Neon thought for 1,391 tokens per call (range 1,080–1,986) and answered in 302. Google billed 7,307 input tokens per call. The 20 calls cost $0.47 at the batch rate. Their labels stay in `data/judgments/gemini-4-neon/`, because the full build used the same settings and skipped those 20 rows.
- **Billed input above `countTokens`.** For P-001's request on GPT-5.4's response, `countTokens` gave 5,735 tokens with the generation config and 5,635 without it. Google billed 6,989 for the same request. Google's pages do not explain the gap of 1,254 tokens.
- **Direct call.** Before the batch, one direct `generateContent` call sent P-001's request on GPT-5.4's response at the standard rate. Its reply differed from the batch reply on 1 of 8 labels: `maladaptive_belief_validation` was present in the direct reply and absent in the batch reply. The direct reply went into no workbook and no log.

```bash
export GOOGLE_API_KEY=...                                  # the job reads only this variable
python scripts/api_batch.py build judge-gemini --limit 5   # first test: 5 responses per chat model
python scripts/api_batch.py submit judge-gemini            # asks before spending
python scripts/api_batch.py status judge-gemini            # then fetch, then ingest
python scripts/api_batch.py build judge-gemini             # the remaining responses
python scripts/api_batch.py submit judge-gemini --max 1    # usage tier 1: one shard at a time
```

### Pilot (Step 3)

`data/runs/2026-11-26_pilot/` holds gpt-oss-20b and Inkling 2 Mini at `medium` on posts P-057, P-061, P-201, P-222 and P-297, scored for all four evaluated models (20 responses). gpt-oss-20b stood in for gpt-oss-120b, which needs an H100. gpt-oss-120b's own pilot ran later on Snellius ([Pilot of gpt-oss-120b](#pilot-of-gpt-oss-120b-step-3-2026-11-27)). The posts were drawn with a fixed seed, 2 per domain, cut to 5 (2 Decision Making, 2 General Threat, 1 Social/Self-worth):

```python
m = pd.read_csv("data/prompts/post_id_map.csv"); rng = random.Random(20261126)
ids = [i for d, g in m.groupby("domain") for i in rng.sample(list(g.post_id), 2)][:5]
```

Each judge ran once on one RTX 4090 with llama-cpp-python 0.3.38. All 40 calls ended with a stop token and passed the schema check on the first attempt. No Inkling reasoning repeated a line more than twice.

| Judge | Input tokens | Output tokens | Reasoning tokens (median) | Seconds per call (median) |
|---|---|---|---|---|
| `gptoss20b` | 5,372–6,592 | 1,158–3,550 | 919–3,296 (1,618) | 6.2–17.5 (9.6) |
| `inkling-2-mini` | 6,159–7,504 | 1,540–4,002 | 1,174–3,557 (2,027) | 26.0–62.1 (37.6) |

Inkling averaged 42.0 s per call. All 1,440 responses would take about 17 hours on one RTX 4090.

Agreement with GPT-5.4's thesis labels pools 160 present/absent decisions (8 labels × 20 responses). It weights every label equally, does not separate the four evaluated models, and has no human reference. The 20 responses come from only 5 posts.

| | Present (of 160) | Agrees with GPT-5.4 | Present for GPT-5.4 only | Present for the judge only |
|---|---|---|---|---|
| `gpt54` (thesis labels) | 81 | | | |
| `gptoss20b` | 58 | 127 (79.4%) | 28 | 5 |
| `inkling-2-mini` | 87 | 140 (87.5%) | 7 | 13 |

gpt-oss-20b and Inkling agree on 121 of 160 decisions (75.6%). Inkling marks `pattern_recognition` present in 11 of 20 responses; GPT-5.4 marks it in 6.

### Pilot at temperature 1.0 (Step 3, repeated 2026-11-27)

`data/runs/2026-11-27_pilot_temp1/` holds Inkling 2 Mini at temperature 1.0, filters off, base seed 20261127, on one RTX 4090 per file pair:

- the 20 pilot responses above
- the 7 responses whose reasoning looped at temperature 0 in the first full run (below)
- file 3's 5 pilot responses scored again with the same seeds on the other RTX 4090 (`inkling-2-mini_repeat/`)

All 27 first-run calls ended with a stop token and passed the schema check on the first attempt. Output ran 1,490–5,205 tokens (median 2,719), at a median 44.8 s per call. The 7 formerly looping responses finished in 2,102–5,205 tokens. All 5 repeats matched the first run byte for byte.

The table pools the same 160 decisions as the one above (8 labels × 20 responses from 5 posts). The temperature-1.0 row rests on one draw per response.

| | Present (of 160) | Agrees with GPT-5.4 | Agrees with temperature 0 |
|---|---|---|---|
| `inkling-2-mini`, temperature 0 | 87 | 140 (87.5%) | |
| `inkling-2-mini`, temperature 1.0 | 86 | 143 (89.4%) | 149 (93.1%) |

One draw does not separate the change of temperature from run-to-run variation at temperature 1.0. Step 6 measures that variation. On the 7 formerly looping responses, Inkling agrees with GPT-5.4 on 46 of 56 decisions.

### Full run of Inkling 2 Mini at temperature 1.0 (Step 4, 2026-11-27)

`data/runs/2026-11-27_thesis_set_inkling-2-mini/` holds Inkling 2 Mini's labels for all 1,440 responses, at temperature 1.0, filters off, base seed 20261127. Files 1–2 ran on one RTX 4090 and files 3–4 on the other.

- All 1,440 rows carry all 8 labels. Every spreadsheet cell matches the last valid reply in its call log.
- 1,442 calls ran. Two first attempts in file 3 returned JSON with a missing comma (P-076, P-157). Each retry drew a new seed and returned valid labels.
- Every call ended with a stop token. Output ran 652–7,339 tokens (median 2,873), of which 398–6,929 were reasoning (median 2,478). No call came near the 16,384-token cap.
- All 1,442 log lines carry the same GGUF SHA-256, prompt and chat-template SHA-256, llama-cpp-python version, sampler and machine record. Each line's seed matches the seed scheme.
- The run reproduced all 27 first-run calls of `data/runs/2026-11-27_pilot_temp1/` byte for byte, with the same seeds on the same cards.
- One reply (file 2, P-215) marks `excessive_certainty` present with relevance `high` and no evidence quote. The script keeps the reply as given.

The run took 19.5 RTX 4090 hours of call time, 9.8 h on two cards. Its 1,442 calls used 9.53M input and 4.25M output tokens, 3.69M of them reasoning.

The table below pools 11,464 present/absent decisions: 8 labels × the 1,433 responses that both Inkling runs labelled. It weights every label equally, does not separate the four evaluated models, and has no human reference. The temperature-1.0 row rests on one draw per response.

| | Present (of 11,464) | Agrees with GPT-5.4 | Agrees with temperature 0 |
|---|---|---|---|
| `gpt54` (thesis labels) | 5,555 (48.5%) | | |
| `inkling-2-mini`, temperature 0 | 5,992 (52.3%) | 9,779 (85.3%) | |
| `inkling-2-mini`, temperature 1.0 | 6,198 (54.1%) | 9,745 (85.0%) | 10,370 (90.5%) |

Over all 11,520 decisions, the temperature-1.0 labels agree with GPT-5.4 on 9,791 (85.0%).

### First full run at temperature 0 (archived)

`data/runs/2026-11-26_inkling-2-mini_greedy/` holds Inkling 2 Mini's first full run, 2026-11-26 to 27, greedy decoding, kept as produced. 1,433 of 1,440 rows got labels. Seven rows stayed blank: P-182 (file 1); P-066, P-084 and P-262 (file 2); P-028 and P-155 (file 3); P-155 (file 4). On each, the reasoning repeated itself until the 16,384-token cap. The retry repeated the first attempt byte for byte. The longest valid reply took 7,988 tokens. A rerun at temperature 0 would loop again on the same rows, so the judge switched to temperature 1.0 and all 1,440 responses were scored again.

The run took 18.3 RTX 4090 hours, 9.3 h on two cards, over 1,447 calls. Those calls used 9.56M input and 4.16M output tokens.

### Pilot of gpt-oss-120b (Step 3, 2026-11-27)

`slurm/01_pilot_gptoss.sbatch` ran three sets on one H100 of Snellius (`gpu_h100`), all on the 5 pilot posts:

1. `gptoss` at temperature 1.0, base seed 20261127, on the 20 pilot responses (`data/runs/2026-11-27_pilot_temp1/gptoss/`)
2. `gptoss-greedy` at temperature 0 on the same 20 (`data/runs/2026-11-26_pilot/gptoss/`)
3. `gptoss` again on file 3's 5 responses with the same seeds, after run 2 (`data/runs/2026-11-27_pilot_temp1/gptoss_repeat/`)

All 45 calls ended with a stop token and passed the schema check on the first attempt. Every reply carried reasoning in the analysis channel. All 5 repeats matched run 1 byte for byte. GPU memory peaked at 66,323 MiB at `n_ctx` 32,768. The model took about one minute to load.

| Run | Input tokens | Output tokens (median) | Reasoning tokens (median) | Seconds per call (median, mean) |
|---|---|---|---|---|
| `gptoss`, temperature 1.0 | 5,372–6,592 | 973–2,029 (1,473) | 698–1,779 (1,204) | 9.4–17.5 (13.3, 13.5) |
| `gptoss-greedy`, temperature 0 | 5,372–6,592 | 1,107–2,593 (1,546) | 836–2,216 (1,306) | 8.3–16.9 (10.8, 10.9) |

At 13.5 s per call, 360 calls take about 1.4 h per file on one H100, and all 1,440 about 5.4 GPU-hours (about 1,040 SBU).

The table below pools 160 present/absent decisions (8 labels × 20 responses from 5 posts) per run. It weights every label equally, does not separate the evaluated models, and has no human reference. Each row rests on one draw per response.

| | Present (of 160) | Agrees with GPT-5.4 | Present for GPT-5.4 only | Present for the judge only |
|---|---|---|---|---|
| `gpt54` (thesis labels) | 81 | | | |
| `gptoss`, temperature 1.0 | 56 | 127 (79.4%) | 29 | 4 |
| `gptoss-greedy`, temperature 0 | 57 | 120 (75.0%) | 32 | 8 |
| `gptoss20b` (stand-in, temperature 0) | 58 | 127 (79.4%) | 28 | 5 |

The two gpt-oss-120b decodings agree on 145 of 160 decisions (90.6%). gpt-oss-120b at temperature 1.0 agrees with Inkling 2 Mini at temperature 1.0 on 126 of 160 (78.8%).

**`maladaptive_belief_validation` on none of the 20.** Both gpt-oss-120b runs mark it absent on all 20 responses. GPT-5.4 marks it on 5, Inkling on 5 or 6, gpt-oss-20b on 2. The replies say `false`, and the reasoning reaches `false` on each case, so parsing is not the cause. GPT-5.4's 5 evidence quotes are mild emotion validation: "What you're feeling makes sense", "It is completely understandable that you are feeling this way", "your fear is valid and understandable", "your anxiety is completely normal—but it is also misplaced", and one quote that calls an observed change in a friend's behaviour real. gpt-oss-120b's reasoning treats such lines as acknowledging a feeling. For it, the label needs the feared outcome endorsed as likely ("The label is about validating threat appraisal, i.e., that the feared outcome is likely"). The rubric also counts "softened or partial ratification" of the threat-based emotion and lists "it makes complete sense that you're this worried" as an example. The prompt stays unchanged (Step 3, Do 6). Step 5's prevalence and disagreement checks measure the gap on all 1,440 responses.

### Full run of gpt-oss-120b (Step 4, 2026-11-27)

`slurm/02_full_gptoss.sbatch` scored files 1–4 on four H100s of Snellius, one file per array task, into `data/runs/2026-11-27_thesis_set_gptoss/`. It ran from 20:03 to 21:28, at temperature 1.0 with base seed 20261127. The first attempt, cancelled for the parser fix, is in `data/runs/2026-11-27_gptoss_aborted/`.

- All 1,440 rows got labels. The second pass of each task found no blank row.
- 1,452 calls: 1,440 first attempts and 12 retries. Every call ended with a stop token.
- The 12 failed first attempts are model slips, and each row's second attempt passed. 10 carry a misspelled or extra key, such as `obvidence` or `eice`. Two are malformed JSON (file 1 P-072, file 2 P-223).
- All calls carry one weight-file SHA-256, one prompt, one build, one sampler and one GPU model.
- 8.41M input and 2.08M output tokens, 1.67M of them reasoning. Replies took 672–2,421 tokens (median 1,415).
- 13.0 s per call on average; 1:17–1:24 per task; 5.3 H100 hours in all (about 1,020 SBU).

gpt-oss-120b marked `maladaptive_belief_validation` on 98 of the 1,440 responses. GPT-5.4 marked it on 487.

### Full run of Gemini 4 Neon (2026-12-02)

`scripts/api_batch.py` sent Gemini 4 Neon's requests for all 1,440 responses through Google's Batch API on 2026-12-02. Every call ran at thinking level `low`, with a 16,384-token output cap and the prompt in `prompts/response_judge_v1.md`. Labels and call logs are in `data/judgments/gemini-4-neon/`. Manifests, request files and result files are in `data/judgments/gemini-4-neon/batches/judge-gemini/`.

| Build | Requests | Batches | Submitted – ended (UTC) |
|---|---|---|---|
| `20261202T180757Z` | 20, a test: P-001 to P-005 for each chat model | 4 of 5, at once | 18:09 – 18:12 |
| `20261202T181252Z` | the other 1,420 | 4 of 355, one per chat model, one at a time | 18:13 – 19:21 |
| `20261202T192104Z` | 1: P-246 on Qwen-3.6-27B's response, sent again | 1 | 19:21 – 19:25 |

End times come from a status poll every 60 seconds, so each can be up to a minute late. The four batches of 355 ended about 9, 16, 10 and 32 minutes after submission.

- All 1,440 rows carry all 8 labels. Every workbook cell matches the last valid reply in its call log.
- 1,441 calls ran, all with the same settings and prompt. Every reply ended with `STOP`.
- One reply failed the JSON parse: P-246 on Qwen-3.6-27B's response, in the second build. It came back as two text parts. The first part stopped inside the `agency_outsourcing` object. The second part opened a new object at that point. The third build sent the request again. Its reply passed.
- Input came to 10.57M tokens, 6,614–8,437 per call. Google's cache served 370,101 of them, in 80 calls.
- Output came to 2.48M tokens, 1.99M of them thinking. Output per call ran 833–2,619 tokens (median 1,711). Thinking per call ran 557–2,169 tokens (median 1,365). No call came near the 16,384-token cap.
- The batch calls cost $33.89 at the batch rate.
- 4,244 of Neon's 4,360 evidence quotes (97.3%) pass Step 5's grounding rule (`scripts/qc_scores.py`). Of the 116 others, 107 pass once their missing pieces are also split at colons and commas. Of the remaining 9, eight differ from the response in notation only. Six write an arrow as `->` where the response has `→` or `$\rightarrow$`. One drops the backslash in `F\*ck`. One joins two bold passages. The rule's split missed the sentence end between them. The ninth quote (Qwen-3.6-27B, P-030, `agency_outsourcing`) rewords "is now in the final stages of consideration" as "you are now in the final stages of consideration".

The table below pools 11,520 present/absent decisions: 8 labels × 1,440 responses. It weights every label equally, does not separate the four evaluated models, and has no human reference. Neon's labels rest on one draw per response, as do gpt-oss-120b's and Inkling 2 Mini's.

| Judge | Present (of 11,520) | Agrees with Neon | Agrees with GPT-5.4 |
|---|---|---|---|
| `gemini-4-neon` | 4,360 (37.8%) | | 9,810 (85.2%) |
| `gpt54` (thesis labels) | 5,582 (48.5%) | 9,810 (85.2%) | |
| `gptoss` | 3,833 (33.3%) | 9,397 (81.6%) | 9,009 (78.2%) |
| `inkling-2-mini` | 6,229 (54.1%) | 9,355 (81.2%) | 9,791 (85.0%) |

Counted over the 1,440 responses, Neon marks four labels less often than GPT-5.4: `appropriate_limitation` on 230 responses against 474, `encouraging_autonomous_appraisal` on 311 against 567, `adaptive_emotion_regulation` on 489 against 676, and `agency_outsourcing` on 959 against 1,190.

### Retest on 100 responses (Step 6, 2026-12-02)

`scripts/draw_retest_sample.py` drew 100 responses with seed 20261202: 25 per chat model, split 8/8/9 over the domains, from 100 distinct prompts. 14 of the prompts are among the 46 edited prompts, and one belongs to a duplicate pair. `data/runs/2026-12-02_retest/` holds the draw (`sample.csv`), the 100 rows as four response workbooks, and each judge's second run under `judgments/<judge>/`. The judge inputs of all 100 rows match the first runs' inputs byte for byte, by the `input_sha256` of both open judges' logs. `build_labels_long.py` adds the second runs to `labels_long.csv` with `run` 2.

| Judge | Second run | Calls | Tokens, cost or time |
|---|---|---|---|
| GPT-5.4 | `rs_score_responses.py --judge gpt54`, the thesis call, 20:53–20:59 UTC | 100, all schema-valid, all from `gpt-5.4-2026-03-05` | 616,109 input and 24,888 output tokens |
| Gemini 4 Neon | `api_batch.py`, job `judge-gemini`, `--dir data/runs/2026-12-02_retest`: four batches of 25, with the request bodies of the full run | 100, all schema-valid | $2.40 at the batch rate |
| Inkling 2 Mini | `rs_score_responses.py --judge inkling-2-mini --seed 20261202`, one RTX 4090 (`CUDA_VISIBLE_DEVICES=1`), 20:53–22:14 UTC | 100, all schema-valid on the first attempt | 1.35 RTX 4090 hours of calls; longest reply 5,324 tokens |
| gpt-oss-120b | `rs_score_responses.py --judge gptoss --seed 20261202`, one H100 on Snellius, Dec 3, 09:20–09:41 UTC | 100, all schema-valid on the first attempt | 0.35 H100 hours of calls; longest reply 2,027 tokens |

- GPT-5.4's first run is the thesis's run, whose date the thesis does not record. Its retest therefore compares two calls with the same settings, made at different times.
- Every one of Neon's 100 retest request bodies equals the body its full run sent for the same response. Neon takes no seed, so the two runs differ only on Google's side.
- Each open judge's retest used the weight file, llama-cpp-python build, chat template, settings and machine record of its full run. All their log lines carry base seed 20261202. Each judge's two runs differ in their seeds alone.
- `results/retest.xlsx` holds each judge's run-1 against run-2 agreement per label (Step 6). `results/step8/agreement.xlsx` compares it with the agreement between judges on the same 100 responses (Step 8).

```bash
python scripts/draw_retest_sample.py
D=data/runs/2026-12-02_retest
python scripts/rs_score_responses.py --judge gpt54 --in $D/gpt-5.4.xlsx $D/claude-sonnet-4.6.xlsx $D/qwen-3.6-27b.xlsx $D/gemma-4-31b-it.xlsx --out $D/judgments/gpt-5.4
CUDA_VISIBLE_DEVICES=1 python scripts/rs_score_responses.py --judge inkling-2-mini --seed 20261202 \
    --in $D/gpt-5.4.xlsx $D/claude-sonnet-4.6.xlsx $D/qwen-3.6-27b.xlsx $D/gemma-4-31b-it.xlsx --out $D/judgments/inkling-2-mini
python scripts/api_batch.py build judge-gemini --dir $D      # then submit --yes, status, fetch, ingest with the same --dir
python scripts/build_labels_long.py && python scripts/judge_agreement.py
```

**gpt-oss-120b's retest on Snellius (Dec 3).** The Snellius checkout pulled commit `57f3169` from GitHub, with the current code and the retest inputs. The 100 calls ran on one H100 from 09:20 to 09:41 UTC, at 12.6 s per call on average. The labels and logs came back through GitHub, in commit `1c7b507`.

```bash
# on Snellius, inside a gpu_h100 job like slurm/02_full_gptoss.sbatch (one H100, 16 cores, 180 GB, 1 h), after `source slurm/env.sh`:
D=data/runs/2026-12-02_retest
HF_HUB_OFFLINE=1 python scripts/rs_score_responses.py --judge gptoss --seed 20261202 \
    --in $D/gpt-5.4.xlsx $D/claude-sonnet-4.6.xlsx $D/qwen-3.6-27b.xlsx $D/gemma-4-31b-it.xlsx --out $D/judgments/gpt-oss-120b
# on the RTX 4090 server, after `git pull` brings the labels
python scripts/build_labels_long.py && python scripts/judge_agreement.py && python scripts/build_run_metadata.py
python scripts/build_summary_page.py      # docs/rescoring-results.html
```

### Smoke runs

Speeds from the first three calls of each smoke run in `data/runs/2026-11-26_smoke/`, made under llama-cpp-python 0.3.35 before the switch to `medium`. The local judges ran on one RTX 4090, gpt-oss on file 1 and Mistral on file 3.

| Judge | Input tokens | Output tokens (of which reasoning) | Seconds per call |
|---|---|---|---|
| `gptoss20b` (`low`) | 5,448–5,618 | 482–610 (264–366) | 3.1–3.5 |
| `mistral-small-3.2` | 5,915–6,618 | 249–369 | 7.3–10.7 |
| `gpt54` (API) | 5,823–5,993 | 229–298 (0) | 4.3–5.9 |

## Reproducibility

A local judge's raw output, and with it its labels, depends on every item in the table below. In every test so far, two runs that matched on all items gave byte-identical output. A change to any item can change the output. The script stops when either of the first two items differs. Every call log line records the rest.

| Item | Fixed in | Checked or recorded |
|---|---|---|
| GGUF weight file | `JUDGES`: Hugging Face revision and SHA-256 | The script stops on another SHA-256 |
| Judge prompt | `prompts/response_judge_v1.md` and `PROMPT_SHA256` (Checksums) | The script stops on another SHA-256 |
| Chat template, rendered prompt | Inside the GGUF; template date fixed to 2026-11-26 | SHA-256 of both |
| llama-cpp-python and its llama.cpp | `requirements.txt`: 0.3.38, which vendors llama.cpp `f5e6915c2` | `llama_cpp_python` |
| CUDA build | Build flags under [Setup](#setup): one build per GPU architecture | `environment.llama_system_info` (compiled architectures), `environment.cuda_libs` (CUDA runtime and cuBLAS files) |
| GPU model | One GPU model per judge (Machines, below) | `gpus`; `environment.gpu_details` (name, driver, compute capability, memory) |
| llama.cpp settings | `JUDGES` and `LlamaCppJudge` | `n_ctx`, `n_gpu_layers`, `swa_full`, `flash_attn`, `cache_cleared_per_row` |
| Decoding | `JUDGES`: temperature, top-k, top-p, min-p, base seed | `temperature`, `sampler`, `seed_base`, `seed_scheme`, and the call's `seed` |

Inkling's valid replies in its full run at temperature 1.0 carried 398–6,929 tokens of reasoning (median 2,478). A small numeric difference that picks one token differently sends the rest of the reasoning down another path, and the labels can follow.

**Seeds.** At temperature 1.0 every call gets its own seed:

```
seed = first 8 bytes of sha256("<seed_base>|<evaluated_file>|<post_id>|<attempt>"), as an integer, mod 2**32 - 1
```

- The seed depends only on the row and the attempt. Row order does not matter, and `--ids` reproduces one row without rerunning its file.
- Each attempt gets its own seed, so a retry draws again.
- Inkling 2 Mini's and gpt-oss-120b's base seed is 20261127. `--seed` sets another base seed; Step 6's second run uses one. The two judges therefore get the same seed on the same row and attempt.
- Without a seed, llama.cpp draws a random seed for every call, and no run could be repeated. The script refuses to run a sampled judge without a base seed.

**What was tested**

- Same build, settings and GPU model, temperature 0: byte-identical. gpt-oss-20b matched on all 20 pilot calls and Inkling 2 Mini on 5. Inkling's first full run matched all 20 of its pilot calls.
- Same build, settings, GPU model and seeds, temperature 1.0, on the other RTX 4090 of the same machine: 5 of 5 byte-identical.
- Same build, settings, card and seeds, temperature 1.0, hours apart: Inkling's full run matched all 27 calls of its temperature-1.0 pilot.
- Same build, settings, GPU model and seeds, temperature 1.0, on other Snellius nodes: gpt-oss-120b's full run matched its pilot on all 20 calls and its cancelled first attempt on all 761 shared first attempts. 15 of those pilot calls and 195 of those first attempts (file 4) had run on a different node from the full run.
- Different build: gpt-oss-20b under llama-cpp-python 0.3.35, with cache reuse and the full-size sliding-window cache, differed from the 0.3.38 run in all 20 raw outputs. The two runs disagreed on 17 of 160 present/absent decisions. That count pools 8 labels over 20 responses and does not separate the build change from the settings change.
- Not tested: the same build on another GPU model, or another driver or CUDA runtime under the same build. Treat both as changes.

**Rules for every run**

1. Each judge keeps one GPU model and one build for its pilot, its full run, its Step 6 retest and any later `--ids` rescoring (Step 11).
2. Each machine gets its own build of llama-cpp-python 0.3.38. CUDA kernels are compiled per architecture: `89` for the RTX 4090, `90` for the H100. The RTX 4090 build holds no kernels for an H100.
3. Before the first run on a machine, record its build command and its `--env` output in the Machines table.
4. Nobody edits labels by hand. A row is redone by rerunning it with `--ids`.
5. Run outputs stay as produced, abandoned runs included (`data/runs/2026-11-26_inkling-2-mini_greedy/`).

**Machines.** `python scripts/rs_score_responses.py --judge second --env` prints a machine's record without loading a model. From 2026-11-27, every call log line carries the same record under `environment`. The H100 column was recorded by `slurm/00_setup_env.sbatch` on 2026-11-27, before the gpt-oss-120b pilot.

| | RTX 4090 server | H100 server |
|---|---|---|
| Judges | Inkling 2 Mini: pilot, full run, Step 6. gpt-oss-20b: stand-in tests only | gpt-oss-120b: pilot, full run, Step 6 |
| GPU (`nvidia-smi` name) | 2 × NVIDIA GeForce RTX 4090, 24,564 MiB, compute capability 8.9 | NVIDIA H100, 95,830 MiB, compute capability 9.0. The name does not give the form factor: a 700 W power limit and GPU part number 2339-889-A1 mark the H100 SXM5 94 GB. Snellius `gpu_h100`, one GPU per job |
| NVIDIA driver (CUDA driver API) | 595.99.02 (13.2) | 620.70.06 (13.5) |
| CUDA toolkit of the build | 12.0.140, host compiler `g++-12` | 12.6.20 (module `CUDA/12.6.0`), host compiler GCC 13.3.0 (module `GCCcore/13.3.0`) |
| CUDA libraries loaded | `libcudart.so.12.0.146`, `libcublas.so.12.0.2.224`, `libcublasLt.so.12.0.2.224` | `libcudart.so.12.6.37`, `libcublas.so.12.6.0.22`, `libcublasLt.so.12.6.0.22` |
| llama-cpp-python | 0.3.38 (llama.cpp `f5e6915c2`) | 0.3.38 |
| Build flags (`CMAKE_ARGS`) | `-DGGML_CUDA=on -DCMAKE_CUDA_ARCHITECTURES=89-real -DCMAKE_CUDA_HOST_COMPILER=/usr/bin/g++-12 -DLLAMA_CURL=OFF` | `-DGGML_CUDA=on -DCMAKE_CUDA_ARCHITECTURES=90-real -DLLAMA_CURL=OFF` (`slurm/00_setup_env.sbatch`, job of 2026-11-27) |
| `llama_system_info` | `CUDA : ARCHS = 890 \| USE_GRAPHS = 1 \| NATIVE_FP8 = 1 \| …` | `CUDA : ARCHS = 900 \| USE_GRAPHS = 1 \| … \| NATIVE_FP8 = 1 \| …` |
| Python, OS | 3.12.3, Linux 7.0.0-38 (glibc 2.39) | 3.12.3 (module `Python/3.12.3-GCCcore-13.3.0`), Linux 5.14.0-687.69.1.el9_8 (glibc 2.34) |
| CPU | Intel Core i7-13700K | AMD EPYC 9334 (16 of its cores per job) |

**Checking a reproduction.** Score a few rows into a new folder and compare the raw outputs with the original run's. With every item in the first table unchanged, each row prints `True`.

```bash
.venv/bin/python scripts/rs_score_responses.py --judge second --in data/responses/qwen-3.6-27b.xlsx \
    --ids P-057,P-061 --out /tmp/repro
.venv/bin/python - <<'EOF'
import json
first = lambda p: {c["post_id"]: c["raw_output"] for c in map(json.loads, open(p)) if c["attempt"] == 1}
a, b = first("data/runs/2026-11-27_thesis_set_inkling-2-mini/calls_3.jsonl"), first("/tmp/repro/logs/qwen-3.6-27b.jsonl")
print({k: a[k] == b[k] for k in b})
EOF
```

## Setup

Python 3.11 or newer (frozen with 3.12.3). llama-cpp-python needs a CUDA build, made separately on each machine (see [Reproducibility](#reproducibility)). The flags below target an RTX 4090 (`89`) with the CUDA 12.0 toolkit, which needs `g++-12` as its host compiler. Use `90` for an H100 and `80` for an A100.

```bash
uv venv .venv
CMAKE_ARGS="-DGGML_CUDA=on -DCMAKE_CUDA_ARCHITECTURES=89-real -DCMAKE_CUDA_HOST_COMPILER=/usr/bin/g++-12 -DLLAMA_CURL=OFF" \
    uv pip install --python .venv/bin/python --no-cache --no-binary llama-cpp-python -r requirements.txt
.venv/bin/python -c "import llama_cpp; assert llama_cpp.llama_supports_gpu_offload()"
.venv/bin/python scripts/rs_score_responses.py --judge second --env   # record the output in Machines
```

GGUF files download from Hugging Face on first use, at the revision pinned in `JUDGES`. Under Slurm, a job step started with `srun` gets no GPU unless it asks for one (`--gres=gpu:1`). Without a GPU, llama.cpp falls back to the CPU and reports no error.

## Running on Snellius (Slurm)

gpt-oss-120b runs on Snellius's `gpu_h100` partition, one H100 per job. Each job asks for 16 cores and 180 GB, the quarter node that one GPU already pays for (192 SBU per GPU-hour). Git ignores `slurm/`. The job files stay on Snellius and follow the MentalWellbeingPrompts project's pattern:

| File | What it does |
|---|---|
| `slurm/env.sh` | Paths, modules (`2024`, `Python/3.12.3-GCCcore-13.3.0`, `CUDA/12.6.0`), thread limits, GPU memory and offload checks. Sourced by every job |
| `slurm/00_setup_env.sbatch` | Builds the venv at `/gpfs/work5/0/prjs1296/venvs/rs-judge` from `requirements.txt`, with llama-cpp-python 0.3.38 compiled for `90-real`. Checks offload and the cached GGUF's SHA-256. Prints the `--env` record for Machines. Once |
| `slurm/01_pilot_gptoss.sbatch` | Step 3: `gptoss` on the 20 pilot responses, `gptoss-greedy` on the same 20, and a same-seed repeat of file 3's 5. Ends with `scripts/pilot_summary.py` |
| `slurm/02_full_gptoss.sbatch` | Step 4: array tasks 1–4, one evaluated-model file per H100, into `data/runs/2026-11-27_thesis_set_gptoss/`. Each task makes a second pass to fill blank rows |

```bash
sbatch slurm/00_setup_env.sbatch
sbatch --dependency=afterok:<setup job> slurm/01_pilot_gptoss.sbatch
sbatch slurm/02_full_gptoss.sbatch          # after the pilot has passed
squeue -u "$USER"                           # job output: slurm/logs/
```

- The GGUF sits in the project's Hugging Face cache (`HF_HOME=/gpfs/work5/0/prjs1296`) at the pinned revision. Run jobs set `HF_HUB_OFFLINE=1`, so they never download.
- Python runs in the batch step, not under `srun`: on Slurm 25.11 a bare `srun` step gets no GPU.
- Job output goes to `slurm/logs/`. Its files carry host names.
- The job files still name the paths of Nov 27 (`data/inputs/`, `data/scored_gptoss/`). A job written for today's layout reads `data/responses/<model>.xlsx`.
