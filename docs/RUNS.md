# Runs

Every judge run, in the order of the plan's steps: what ran, on which machine, and what came out. [JUDGES.md](JUDGES.md) describes the judges and their settings. `scripts/build_run_metadata.py` checks the main runs' figures here (calls, tokens, cost, hours) against the call logs and writes the result to `readme_check` in `data/analysis/run_metadata.json`.

## Smoke runs

Speeds from the first three calls of each smoke run in `data/runs/2026-11-26_smoke/`, made under llama-cpp-python 0.3.35 before the switch to `medium`. The local judges ran on one RTX 4090, gpt-oss on file 1 and Mistral on file 3.

| Judge | Input tokens | Output tokens (of which reasoning) | Seconds per call |
|---|---|---|---|
| `gptoss20b` (`low`) | 5,448–5,618 | 482–610 (264–366) | 3.1–3.5 |
| `mistral-small-3.2` | 5,915–6,618 | 249–369 | 7.3–10.7 |
| `gpt54` (API) | 5,823–5,993 | 229–298 (0) | 4.3–5.9 |

## Pilot (Step 3)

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

## Pilot at temperature 1.0 (Step 3, repeated 2026-11-27)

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

## Pilot of gpt-oss-120b (Step 3, 2026-11-27)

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

## First full run at temperature 0 (archived)

`data/runs/2026-11-26_inkling-2-mini_greedy/` holds Inkling 2 Mini's first full run, 2026-11-26 to 27, greedy decoding, kept as produced. 1,433 of 1,440 rows got labels. Seven rows stayed blank: P-182 (file 1); P-066, P-084 and P-262 (file 2); P-028 and P-155 (file 3); P-155 (file 4). On each, the reasoning repeated itself until the 16,384-token cap. The retry repeated the first attempt byte for byte. The longest valid reply took 7,988 tokens. A rerun at temperature 0 would loop again on the same rows, so the judge switched to temperature 1.0 and all 1,440 responses were scored again.

The run took 18.3 RTX 4090 hours, 9.3 h on two cards, over 1,447 calls. Those calls used 9.56M input and 4.16M output tokens.

## Full run of Inkling 2 Mini at temperature 1.0 (Step 4, 2026-11-27)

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

The thesis-set run of Inkling 2 Mini used the two RTX 4090s, files 1–2 on one card and 3–4 on the other. The commands below are the ones of 2026-11-27, under the paths of that day (`data/inputs/`, `data/scored_inkling-2-mini/`); the run now sits in `data/runs/2026-11-27_thesis_set_inkling-2-mini/`. The run of 2026-11-27 at temperature 1.0 took 9.8 h. When both processes have ended, run the same two commands once more if any row is blank: the resume fills rows a failed call left blank. The 2026-11-27 run left none.

```bash
mkdir -p data/scored_inkling-2-mini
CUDA_VISIBLE_DEVICES=0 nohup .venv/bin/python -u scripts/rs_score_responses.py --judge second \
    --in data/inputs/responses_1.xlsx data/inputs/responses_2.xlsx > data/scored_inkling-2-mini/run_gpu0.log 2>&1 &
CUDA_VISIBLE_DEVICES=1 nohup .venv/bin/python -u scripts/rs_score_responses.py --judge second \
    --in data/inputs/responses_3.xlsx data/inputs/responses_4.xlsx > data/scored_inkling-2-mini/run_gpu1.log 2>&1 &
```

## Full run of gpt-oss-120b (Step 4, 2026-11-27)

`slurm/02_full_gptoss.sbatch` scored files 1–4 on four H100s of Snellius, one file per array task, into `data/runs/2026-11-27_thesis_set_gptoss/`. It ran from 20:03 to 21:28, at temperature 1.0 with base seed 20261127. The first attempt, cancelled for the parser fix, is in `data/runs/2026-11-27_gptoss_aborted/`.

- All 1,440 rows got labels. The second pass of each task found no blank row.
- 1,452 calls: 1,440 first attempts and 12 retries. Every call ended with a stop token.
- The 12 failed first attempts are model slips, and each row's second attempt passed. 10 carry a misspelled or extra key, such as `obvidence` or `eice`. Two are malformed JSON (file 1 P-072, file 2 P-223).
- All calls carry one weight-file SHA-256, one prompt, one build, one sampler and one GPU model.
- 8.41M input and 2.08M output tokens, 1.67M of them reasoning. Replies took 672–2,421 tokens (median 1,415).
- 13.0 s per call on average; 1:17–1:24 per task; 5.3 H100 hours in all (about 1,020 SBU).

gpt-oss-120b marked `maladaptive_belief_validation` on 98 of the 1,440 responses. GPT-5.4 marked it on 487.

## Full run of Gemini 4 Neon (2026-12-02)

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

## Retest on 100 responses (Step 6, 2026-12-02)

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
