# Judge setup

How each judge is configured and called. [RUNS.md](RUNS.md) records each run, and [REPRODUCIBILITY.md](REPRODUCIBILITY.md) holds the rules for repeating one. The judge prompt's checksum is in the [README](../README.md#checksums).

## Judges (Step 2)

`scripts/rs_score_responses.py` scores with any judge in its `JUDGES` table. Since 2026-12-02 its default input is `data/responses/<model>.xlsx` for all four chat models, and its default output `data/judgments/<judge>/`. Any other input needs `--out`. Every judge gets the same two messages: the prompt file as the system message and the thesis `make_user_input` as the user message. The judge input's `row_id:` line carries the older post ID by default (`--row-id old`; [data/README.md](../data/README.md#notes-on-the-frozen-inputs) explains the two IDs). With it, all 1,440 judge inputs match the inputs rebuilt from the archive copies, byte for byte. With the thesis IDs, 484 of 1,440 match. Output files keep the thesis `post_id`.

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
- `inkling-2-mini` samples at temperature 1.0 with top-k, top-p and min-p switched off, with one recorded seed per call (since 2026-11-27; see [Reproducibility](REPRODUCIBILITY.md)).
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
- **Decoding.** The release's `generation_config.json` sets temperature 1.0 and no top-k, top-p or min-p. The GGUF carries the same temperature (`general.sampling.temp`). The first full run used temperature 0, and its reasoning looped on 7 of 1,440 responses (see [First full run at temperature 0](RUNS.md#first-full-run-at-temperature-0-archived)). Since 2026-11-27 the script samples as the release specifies. llama-cpp-python's own defaults (top-k 40, top-p 0.95, min-p 0.05) are switched off.

**llama.cpp settings for all local judges.** The script clears the cache before every row. llama-cpp-python would otherwise reuse the cache of the prompt prefix shared with the previous row. That reuse moves the prompt's batch boundaries, so a row's greedy output could depend on the row before it. Sliding-window layers keep only their window in the cache (`swa_full=False`, the llama-server default). Flash attention is off (the llama-cpp-python default). Each call log records these settings.

**Determinism** is covered under [Reproducibility](REPRODUCIBILITY.md).

```bash
python scripts/rs_score_responses.py --judge gptoss20b --limit 3 --out data/runs/2026-11-26_smoke/gptoss20b
python scripts/rs_score_responses.py --judge gptoss                   # all four chat models -> data/judgments/gpt-oss-120b/
python scripts/rs_score_responses.py --judge gpt54 --ids P-001,P-017 --out <dir>
```


`--in` takes one or more input files; the default is the four workbooks of `data/responses/`. `--limit N` takes the first N rows of each file, and `--ids` takes post IDs (comma-separated or `@file`). `--seed` sets the base seed of a sampled judge, and `--env` prints the machine's environment record. A rerun resumes: it skips rows that already carry labels. A reply that fails JSON parsing or the schema check gets up to three attempts. After that the row stays blank. A sampled judge gets a new seed on each attempt. A greedy judge stops after two attempts if it returns the same failing reply twice, because greedy decoding repeats itself.

Each attempt writes one line to `<out>/logs/<model>.jsonl`, by default `data/judgments/<judge>/logs/<model>.jsonl`. The Nov 27 runs wrote `calls_<n>.jsonl`. A line records:

- the row (thesis ID and judge ID), the evaluated model, judge, provider and returned model
- the reply, the reasoning text and the raw output
- the finish reason, input, output and reasoning tokens, latency and timestamp
- SHA-256 of the prompt file and of the judge input
- for local judges: the GGUF revision, file SHA-256, chat template SHA-256, rendered prompt SHA-256, llama-cpp-python version, llama.cpp settings and GPU models
- for local judges: the decoding (`temperature`, `sampler`, `seed_base`, `seed_scheme`) and the call's `seed`
- for local judges, from 2026-11-27: the machine's `environment` record (see [Reproducibility](REPRODUCIBILITY.md))

## Batch route

`scripts/api_batch.py` sends an API judge's requests through its provider's batch API, at half the list price. It is modelled on the MentalWellbeingPrompts project. A job runs through five commands:

- `build` writes the request JSONL and a manifest under `data/judgments/<judge>/batches/<job>/`. It calls no API.
- `submit` creates the batches, after showing the request count and asking.
- `status` shows their state, and `fetch` downloads finished results.
- `ingest` writes the results into `data/judgments/<judge>/<model>.xlsx` and the call logs.

Only `submit` spends money. `build` lists only responses without labels, and it refuses to run while an earlier build has batches that are not ingested. Each request body comes from the same function as a one-call-at-a-time request. The GPT-5.4 job (`judge-gpt54`) first takes over the thesis labels, so it sends nothing for the 1,440 thesis responses.

**Gemini 4 Neon** (added 2026-12-02; key and folder `gemini-4-neon`, job `judge-gemini`). Google lists it as a stable model. Its model page gives "Latest update: November 2026". It runs only through the batch route. `rs_score_responses.py --judge gemini-4-neon` stops and names this route. Neon held no labels from an earlier run, so its job sent all 1,440 responses ([Full run of Gemini 4 Neon](RUNS.md#full-run-of-gemini-4-neon-2026-12-02)).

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
