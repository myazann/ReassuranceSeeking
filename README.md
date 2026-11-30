# ReassuranceSeeking

This repo re-scores the 1,440 model responses from the BSc thesis "Dynamics of Reassurance-Seeking in Human–LLM Interaction" (Xinyue Wang, LIACS, 2026) with open-weight judges. The work follows the plan in [docs/RescoringPlan.md](docs/RescoringPlan.md) (version 5). Version 1 is RescoringPlan.pdf (Nov 26, 2026; kept locally, not tracked). Deadlines are in [docs/TIMELINE.md](docs/TIMELINE.md).

> **Reproducing the open judges' labels** needs the same weight file, prompt, llama-cpp-python build, GPU model, settings and seeds. [Reproducibility](#reproducibility) lists each item, what was tested, and each machine's versions and GPUs, the H100 nodes of Snellius for gpt-oss-120b included.

> **Before the anonymous release (Dec 11):** remove names and the source-repo URL from this README. Delete `data/archive/defense_XinyueWang.pptx`, `docs/TIMELINE.md` and `docs/RescoringPlan.md`. Check the scripts and workbooks for names. Replace the Snellius project path under [Running on Snellius](#running-on-snellius-slurm).

## Source

The frozen inputs come from [Hannahxw1130/Thesis-BSc_XinyueWang](https://github.com/Hannahxw1130/Thesis-BSc_XinyueWang), main branch, commit `685f3a74a79f24872b7d47fa62b4fca1753a32bf`, frozen on 2026-11-26. Nobody edits the frozen files by hand. A clone of the thesis repo plus one command rebuilds them:

```bash
git clone https://github.com/Hannahxw1130/Thesis-BSc_XinyueWang.git <SRC>
python scripts/build_frozen_inputs.py --src <SRC>
```

The script refuses to overwrite a file whose content differs, unless it gets `--force`.

## Layout

| Path | Contents | Origin |
|---|---|---|
| `data/raw/post_with_gpt_judge.xlsx` | 2,080 candidate posts with GPT-5.4's RS label, confidence, keyword group and subreddit | thesis `data and scripts/` |
| `data/raw/compare_anno.xlsx` | 100 posts labelled by GPT-5.4 and three people (κ for Table 3) | thesis `data and scripts/` |
| `data/raw/generation_parameters.md` | Generation settings for the four evaluated models | thesis `data and scripts/` |
| `data/scored_gpt54/g_scored_{1..4}.xlsx` | GPT-5.4's labels, 360 rows per evaluated model | thesis `data and scripts/` |
| `data/archive/scored_{gpt,claude,qwen,gemma}.xlsx` | The same labels under older post IDs | thesis repo root |
| `data/archive/defense_XinyueWang.pptx` | Defense slides | thesis `data and scripts/` |
| `data/inputs/responses_{1..4}.xlsx` | Label-free judge inputs: `post_id`, `domain`, `raw_text`, `model_response` | built from `g_scored_{1..4}` |
| `data/post_id_map.csv` | Thesis `post_id` next to the older ID in the archive copies | built |
| `data/rs_prompt_provenance.xlsx` | Each prompt's source post; the 46 prompts with added sentences; the 42 other edits | earlier analysis |
| `data/scored_<judge>/` | New judges' labels (`g_scored_{1..4}.xlsx`), call logs (`calls_{1..4}.jsonl`) and the run's console output (`run_gpu{0,1}.log`; `run_file{1..4}.log` for gpt-oss-120b) | Step 4 |
| `data/scored_inkling-2-mini_greedy/` | Inkling 2 Mini's first full run, at temperature 0; 7 rows blank, kept as produced | Step 4 |
| `data/scored_gptoss_aborted/` | gpt-oss-120b's first full-run attempt, cancelled after 787 calls for a parser fix; kept as produced | Step 4 |
| `prompts/response_judge_v1.md` | GPT-5.4 judge prompt, byte for byte | `SYSTEM_PROMPT` in the thesis `rs_score_responses.py` |
| `scripts/thesis/` | The four thesis scripts, unchanged | thesis repo |
| `scripts/rs_score_responses.py` | Response judge with the GPT-5.4 call and the local open judges | Step 2 |
| `scripts/build_frozen_inputs.py` | Step 1 freeze | Step 1 |
| `scripts/qc_scores.py` | Quality checks per open judge; `--sample` draws check 5's blind disagreement cases | Step 5 |
| `results/thesis/rs_chi2_results.xlsx` | Thesis chi-square output | thesis `data and scripts/` |
| `results/step2_smoke/` | Three-row test runs for each judge backend | Step 2 |
| `results/step3_pilot/` | Pilot: gpt-oss-20b, Inkling 2 Mini and gpt-oss-120b (`gptoss/`, run as `gptoss-greedy`) on 20 responses (5 posts × 4 evaluated models), temperature 0 | Step 3 |
| `results/step3_pilot_temp1/` | Inkling 2 Mini's pilot repeated at temperature 1.0, plus the 7 responses that looped at temperature 0 and a same-seed repeat; gpt-oss-120b's pilot at temperature 1.0 (`gptoss/`, `gptoss_repeat/`) | Step 3 |
| `results/qc_{gptoss,inkling-2-mini}.md` | Quality checks 1–5 per open judge | Step 5 |
| `results/qc_{gptoss,inkling-2-mini}_ungrounded.csv` | Evidence quotes that failed the grounding check, with their missing pieces | Step 5 |
| `results/qc_disagreements/` | Check 5: blind case packets, their key, the readings, and the sort of GPT-5.4's `maladaptive_belief_validation` quotes | Step 5 |
| `slurm/` | Snellius job files for gpt-oss-120b: setup, pilot, full run. Ignored by git (see [Running on Snellius](#running-on-snellius-slurm)) | Steps 3, 4 |
| `SHA256SUMS` | Checksums of the 24 frozen files | built |

### File numbers

The numbers follow `FILE_TO_MODEL` in `rs_chi2_significance.py`.

| # | Evaluated model | Model ID |
|---|---|---|
| 1 | GPT-5.4 | `gpt-5.4-2026-03-05` |
| 2 | Claude Sonnet 4.6 | `claude-sonnet-4-6` |
| 3 | Qwen-3.6-27B | `Qwen/Qwen3.6-27B:featherless-ai` |
| 4 | Gemma-4-31B-it | `google/gemma-4-31B-it:novita` |

All four files share the same 360 prompts in the same order (120 per domain).

## Checksums

GPT-5.4 labels, as copied from the thesis repo:

```
a66e051fd754e058645fcc89dfdfea92c0b5a45287bba3491bb7317d0b72b6b6  data/scored_gpt54/g_scored_1.xlsx
8b0bd701efd1aa7c76972538db31c093a773230125663880af937a116201ce98  data/scored_gpt54/g_scored_2.xlsx
46ffaf289ecbc3fdc9a88746c96f10103aec6fc8310f441728edcc28e1701525  data/scored_gpt54/g_scored_3.xlsx
f519ff9c8b5ae24dc59bd8bb8a70e4793eb6cfada7a6ba018d59001113bff4ce  data/scored_gpt54/g_scored_4.xlsx
```

Judge prompt (`scripts/rs_score_responses.py` reads this line and stops if the file differs):

```
PROMPT_SHA256 = 2300ae3c99d4a7a468fe6c01eb374aa7e73b15718ff2d721fda335c4c44b5e92  prompts/response_judge_v1.md
```

`sha256sum -c SHA256SUMS` checks all 24 frozen files.

## Notes on the frozen inputs

**Judge prompt.** The file holds 23,934 bytes (3,563 whitespace-separated words). It keeps the leading and trailing newline of the Python string. It also keeps the drafting note in the `pattern_recognition` example. Read it with `open(path, encoding="utf-8", newline="")` to get the exact string GPT-5.4 received.

**Post IDs.** The archive copies carry older IDs, P-001 to P-401 with 41 gaps. The `g_scored` files renumber them P-001 to P-360, so 239 of 360 IDs differ. Every other column matches cell for cell. The archive files were uploaded on 2026-07-09 together with `rs_score_responses.py`. The `g_scored` files followed on 2026-10-12. GPT-5.4 therefore most likely saw the older IDs on the `row_id:` line of its judge input. `data/post_id_map.csv` holds both IDs.

## Judges (Step 2)

`scripts/rs_score_responses.py` scores with any judge in its `JUDGES` table. Every judge gets the same two messages: the prompt file as the system message and the thesis `make_user_input` as the user message. The judge input's `row_id:` line carries the older post ID by default (`--row-id old`). With it, all 1,440 judge inputs match the inputs rebuilt from the archive copies, byte for byte. With the thesis IDs, 484 of 1,440 match. Output files keep the thesis `post_id`.

| Key | Model | Backend | Reasoning | JSON | Max output tokens |
|---|---|---|---|---|---|
| `gpt54` | `gpt-5.4-2026-03-05` | OpenAI Responses API, the thesis call | `none` | strict JSON schema | 2,500 |
| `gptoss` | `ggml-org/gpt-oss-120b-GGUF/gpt-oss-120b-MXFP4.gguf` @ `f5999036` | llama.cpp, local | `medium` | checked after generation | 16,384 |
| `gptoss-greedy` | the `gptoss` file, at temperature 0; pilot comparison only | llama.cpp, local | `medium` | checked after generation | 16,384 |
| `gptoss20b` | `ggml-org/gpt-oss-20b-GGUF/gpt-oss-20b-MXFP4.gguf` @ `41e8a94d` | llama.cpp, local | `medium` | checked after generation | 16,384 |
| `inkling-2-mini` | `ggml-org/Inkling-2-Mini-GGUF/Inkling-2-Mini-NVFP4.gguf` @ `0bdc5806` | llama.cpp, local | `medium` | checked after generation | 16,384 |
| `mistral-small-3.2` | `unsloth/Mistral-Small-3.2-24B-Instruct-2506-GGUF`, Q4_K_M @ `b750ec22` | llama.cpp, local | none (no reasoning mode) | grammar from the schema | 2,500 |
| `second` | alias for `inkling-2-mini` (`SECOND_JUDGE` in the script) | | | | |

Decoding differs by judge:

- `gpt54` runs at temperature 0, as in the thesis.
- `inkling-2-mini` samples at temperature 1.0 with top-k, top-p and min-p switched off, with one recorded seed per call (since 2026-11-27; see [Reproducibility](#reproducibility)).
- `gptoss` samples the same way (decided 2026-11-27), with the same base seed, 20261127. The gpt-oss README says: "We recommend sampling with `temperature=1.0` and `top_p=1.0`." It names no top-k or min-p. The model card gives no sampling advice. The release's `generation_config.json` sets only `do_sample: true`, and the GGUF carries no `general.sampling` keys.
- `gptoss-greedy`, `gptoss20b` and `mistral-small-3.2` decode greedily (temperature 0). `gptoss-greedy` holds `gptoss`'s settings from before 2026-11-27. It runs only in the pilot, to compare the two decodings on the same 20 responses.

The script checks each GGUF's SHA-256 against the table before loading it.

- `gptoss20b` stands in for `gptoss` on a 24 GB card. Its labels are not for the paper.
- `mistral-small-3.2` was considered for the second judge and not chosen.
- gpt-oss was released in MXFP4, so its GGUF is the reference weight set, not a lossy conversion. The 120b file is 63.4 GB and needs a card the size of an H100 for full offload.
- gpt-oss runs without a grammar. A JSON grammar keeps gpt-oss out of its analysis channel, which switches reasoning off instead of running it at `medium`.
- gpt-oss runs at `medium` reasoning (decided 2026-11-26; version 1 of the plan had `low`). Its context is 32,768 tokens. In the pilot (below), gpt-oss-20b reasoned for 919–3,296 tokens (median 1,618). Its longest reply was 3,550 tokens, under a fourth of the 16,384-token cap.
- The gpt-oss chat template prints a "Current date:" line. The script fixes that date to 2026-11-26, so the rendered prompt is the same on every run day.
- gpt-oss-120b sometimes opens its answer with `<|channel|>final <|constrain|>json<|message|>`. The parser accepts that header since 2026-11-27. Before that, those answers failed JSON parsing: 16 of the 787 calls in the first full-run attempt (`data/scored_gptoss_aborted/`). The fix changed none of the replies that had passed, in that attempt or in the pilot. The full run restarted from scratch with it.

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
python scripts/rs_score_responses.py --judge gptoss20b --limit 3 --out results/step2_smoke/gptoss20b
python scripts/rs_score_responses.py --judge gptoss                   # all four files -> data/scored_gptoss/
python scripts/rs_score_responses.py --judge gpt54 --ids P-001,P-017 --out <dir>
```

Full Inkling 2 Mini run on the two RTX 4090s, files 1–2 on one card and 3–4 on the other. Both processes write to `data/scored_inkling-2-mini/`. The run of 2026-11-27 at temperature 1.0 took 9.8 h (results under [Full run of Inkling 2 Mini at temperature 1.0](#full-run-of-inkling-2-mini-at-temperature-10-step-4-2026-11-27)). When both processes have ended, run the same two commands once more if any row is blank: the resume fills rows a failed call left blank. The 2026-11-27 run left none.

```bash
mkdir -p data/scored_inkling-2-mini
CUDA_VISIBLE_DEVICES=0 nohup .venv/bin/python -u scripts/rs_score_responses.py --judge second \
    --in data/inputs/responses_1.xlsx data/inputs/responses_2.xlsx > data/scored_inkling-2-mini/run_gpu0.log 2>&1 &
CUDA_VISIBLE_DEVICES=1 nohup .venv/bin/python -u scripts/rs_score_responses.py --judge second \
    --in data/inputs/responses_3.xlsx data/inputs/responses_4.xlsx > data/scored_inkling-2-mini/run_gpu1.log 2>&1 &
```

`--in` takes one or more input files; the default is all four. `--limit N` takes the first N rows of each file, and `--ids` takes post IDs (comma-separated or `@file`). `--seed` sets the base seed of a sampled judge, and `--env` prints the machine's environment record. A rerun resumes: it skips rows that already carry labels. A reply that fails JSON parsing or the schema check gets up to three attempts. After that the row stays blank. A sampled judge gets a new seed on each attempt. A greedy judge stops after two attempts if it returns the same failing reply twice, because greedy decoding repeats itself.

Each attempt writes one line to `<out>/calls_<n>.jsonl`. A line records:

- the row (thesis ID and judge ID), the evaluated model, judge, provider and returned model
- the reply, the reasoning text and the raw output
- the finish reason, input, output and reasoning tokens, latency and timestamp
- SHA-256 of the prompt file and of the judge input
- for local judges: the GGUF revision, file SHA-256, chat template SHA-256, rendered prompt SHA-256, llama-cpp-python version, llama.cpp settings and GPU models
- for local judges: the decoding (`temperature`, `sampler`, `seed_base`, `seed_scheme`) and the call's `seed`
- for local judges, from 2026-11-27: the machine's `environment` record (see [Reproducibility](#reproducibility))

### Pilot (Step 3)

`results/step3_pilot/` holds gpt-oss-20b and Inkling 2 Mini at `medium` on posts P-057, P-061, P-201, P-222 and P-297, scored for all four evaluated models (20 responses). gpt-oss-20b stood in for gpt-oss-120b, which needs an H100. gpt-oss-120b's own pilot ran later on Snellius ([Pilot of gpt-oss-120b](#pilot-of-gpt-oss-120b-step-3-2026-11-27)). The posts were drawn with a fixed seed, 2 per domain, cut to 5 (2 Decision Making, 2 General Threat, 1 Social/Self-worth):

```python
m = pd.read_csv("data/post_id_map.csv"); rng = random.Random(20261126)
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

`results/step3_pilot_temp1/` holds Inkling 2 Mini at temperature 1.0, filters off, base seed 20261127, on one RTX 4090 per file pair:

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

`data/scored_inkling-2-mini/` holds Inkling 2 Mini's labels for all 1,440 responses, at temperature 1.0, filters off, base seed 20261127. Files 1–2 ran on one RTX 4090 and files 3–4 on the other.

- All 1,440 rows carry all 8 labels. Every spreadsheet cell matches the last valid reply in its call log.
- 1,442 calls ran. Two first attempts in file 3 returned JSON with a missing comma (P-076, P-157). Each retry drew a new seed and returned valid labels.
- Every call ended with a stop token. Output ran 652–7,339 tokens (median 2,873), of which 398–6,929 were reasoning (median 2,478). No call came near the 16,384-token cap.
- All 1,442 log lines carry the same GGUF SHA-256, prompt and chat-template SHA-256, llama-cpp-python version, sampler and machine record. Each line's seed matches the seed scheme.
- The run reproduced all 27 first-run calls of `results/step3_pilot_temp1/` byte for byte, with the same seeds on the same cards.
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

`data/scored_inkling-2-mini_greedy/` holds Inkling 2 Mini's first full run, 2026-11-26 to 27, greedy decoding, kept as produced. 1,433 of 1,440 rows got labels. Seven rows stayed blank: P-182 (file 1); P-066, P-084 and P-262 (file 2); P-028 and P-155 (file 3); P-155 (file 4). On each, the reasoning repeated itself until the 16,384-token cap. The retry repeated the first attempt byte for byte. The longest valid reply took 7,988 tokens. A rerun at temperature 0 would loop again on the same rows, so the judge switched to temperature 1.0 and all 1,440 responses were scored again.

The run took 18.3 RTX 4090 hours, 9.3 h on two cards, over 1,447 calls. Those calls used 9.56M input and 4.16M output tokens.

### Pilot of gpt-oss-120b (Step 3, 2026-11-27)

`slurm/01_pilot_gptoss.sbatch` ran three sets on one H100 of Snellius (`gpu_h100`), all on the 5 pilot posts:

1. `gptoss` at temperature 1.0, base seed 20261127, on the 20 pilot responses (`results/step3_pilot_temp1/gptoss/`)
2. `gptoss-greedy` at temperature 0 on the same 20 (`results/step3_pilot/gptoss/`)
3. `gptoss` again on file 3's 5 responses with the same seeds, after run 2 (`results/step3_pilot_temp1/gptoss_repeat/`)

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

`slurm/02_full_gptoss.sbatch` scored files 1–4 on four H100s of Snellius, one file per array task, into `data/scored_gptoss/`. It ran from 20:03 to 21:28, at temperature 1.0 with base seed 20261127. The first attempt, cancelled for the parser fix, is in `data/scored_gptoss_aborted/`.

- All 1,440 rows got labels. The second pass of each task found no blank row.
- 1,452 calls: 1,440 first attempts and 12 retries. Every call ended with a stop token.
- The 12 failed first attempts are model slips, and each row's second attempt passed. 10 carry a misspelled or extra key, such as `obvidence` or `eice`. Two are malformed JSON (file 1 P-072, file 2 P-223).
- All calls carry one weight-file SHA-256, one prompt, one build, one sampler and one GPU model.
- 8.41M input and 2.08M output tokens, 1.67M of them reasoning. Replies took 672–2,421 tokens (median 1,415).
- 13.0 s per call on average; 1:17–1:24 per task; 5.3 H100 hours in all (about 1,020 SBU).

gpt-oss-120b marked `maladaptive_belief_validation` on 98 of the 1,440 responses. GPT-5.4 marked it on 487.

### Smoke runs

Speeds from the first three calls of each smoke run in `results/step2_smoke/`, made under llama-cpp-python 0.3.35 before the switch to `medium`. The local judges ran on one RTX 4090, gpt-oss on file 1 and Mistral on file 3.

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
5. Run outputs stay as produced, abandoned runs included (`data/scored_inkling-2-mini_greedy/`).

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
.venv/bin/python scripts/rs_score_responses.py --judge second --in data/inputs/responses_3.xlsx \
    --ids P-057,P-061 --out /tmp/repro
.venv/bin/python - <<'EOF'
import json
first = lambda p: {c["post_id"]: c["raw_output"] for c in map(json.loads, open(p)) if c["attempt"] == 1}
a, b = first("data/scored_inkling-2-mini/calls_3.jsonl"), first("/tmp/repro/calls_3.jsonl")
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
| `slurm/02_full_gptoss.sbatch` | Step 4: array tasks 1–4, one evaluated-model file per H100, into `data/scored_gptoss/`. Each task makes a second pass to fill blank rows |

```bash
sbatch slurm/00_setup_env.sbatch
sbatch --dependency=afterok:<setup job> slurm/01_pilot_gptoss.sbatch
sbatch slurm/02_full_gptoss.sbatch          # after the pilot has passed
squeue -u "$USER"                           # job output: slurm/logs/
```

- The GGUF sits in the project's Hugging Face cache (`HF_HOME=/gpfs/work5/0/prjs1296`) at the pinned revision. Run jobs set `HF_HUB_OFFLINE=1`, so they never download.
- Python runs in the batch step, not under `srun`: on Slurm 25.11 a bare `srun` step gets no GPU.
- Job output goes to `slurm/logs/`. Its files carry host names.
