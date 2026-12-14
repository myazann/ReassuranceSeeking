# Reassurance-Seeking paper: re-scoring plan and data findings

Version 6, Dec 2, 2026 · Mert

Version 1 is `RescoringPlan.pdf` of Nov 26 (local copy, not tracked). Version 2 (Nov 26) recorded the decisions taken while Steps 1 to 3 ran. Version 3 records the switch of Inkling 2 Mini to sampling after its first full run. Version 4 records gpt-oss-120b's decoding, and its pilot and full run on Snellius. Version 5 records Step 5's quality checks. Version 6 makes Gemini 4 Neon the main judge and records Steps 6 to 9. The lists below name each change; the steps carry them in place.

**Paths.** On 2026-12-02 the data folders were reorganised (README, Layout), and the paths in this document were updated to match. Step 1's suggested layout still lists the folder names of Nov 26.

## Changes in version 6

- **Gemini 4 Neon is the main judge** (decided Dec 2). gpt-oss-120b and Inkling 2 Mini are the secondary judges. GPT-5.4 stays the thesis's judge, whose labels the re-scoring checks.
- **Neon's run.** Neon labelled all 1,440 responses on Dec 2 through Google's Batch API, at thinking level `low`. The run cost $33.89 (docs/RUNS.md, Full run of Gemini 4 Neon).
- **No seed.** Neon takes no temperature and no seed. A second call with the same request can return other labels. Step 6 measures how often.
- **Same developer.** Google made both Neon and the evaluated Gemma-4-31B-it. Step 8 checks Neon's labels on Gemma's responses, as it checks GPT-5.4's labels on GPT-5.4's own.
- **Closed weights.** The main judge is no longer an open-weight model. The paper still reports the labels of two open-weight judges, gpt-oss-120b and Inkling 2 Mini.
- **Four judges.** `labels_long.csv` holds 46,080 first-run rows. Step 6 retests Neon as well. Step 8 compares six judge pairs. Step 9 puts Neon's tables in the main text. Step 11 scores regenerated responses with all four judges.
- **Step 10.** The human labels no longer pick the main judge. They show how far each judge sits from people.
- **Steps 6 to 9 ran on Dec 2.** gpt-oss-120b's retest followed on Dec 3, on Snellius. Each step carries its status and results.
- **Step 8 adds references.** Each judge–model pair with a tie is also measured against every other judge without a tie to it. Against Neon, GPT-5.4's apparent self-preference disappears.
- **Mixed models in Python.** R's `lme4` could not be installed on the RTX 4090 server. `scripts/glmm.py` fits the same random-intercept logistic models by maximum likelihood.

## Changes in version 5

- **Step 5 done** (Nov 28, `scripts/qc_scores.py`, `results/qc_<judge>.md`). Completeness passes for both judges. Consistency passes for gpt-oss-120b. Inkling 2 Mini fails it on one row, P-215, which stays as produced. Every workbook cell matches its call log.
- **Grounding rule widened.** Quotes now also split on double quote marks, sentence ends and list markers, and all hyphens count as one. The plan's split failed quotes on formatting alone, such as gpt-oss-120b's non-breaking hyphens. GPT-5.4's range under the new rule, 94.0–100%, replaces 70–100% as the pass mark.
- **Grounding explanations dropped** (decided Nov 28). gpt-oss-120b has 11 cells below the range, Inkling 2 Mini 3. The failed quotes are listed in `results/qc_<judge>_ungrounded.csv`.
- **gpt-oss-120b marks three RS-reinforcing labels far less often than GPT-5.4.** Pooled over 1,440 responses: `excessive_certainty` −30.0 pp, `agency_outsourcing` −31.8 pp, `maladaptive_belief_validation` −27.0 pp. In the blind reading the rubric sided with GPT-5.4 on 9 of 10 sampled cases of the first two.
- **`maladaptive_belief_validation` read in full.** Of GPT-5.4's quotes on the 400 responses gpt-oss-120b leaves unmarked, 244 fall under the rubric's clauses (100 borderline), and 156 do not.
- **Inkling 2 Mini** lies within 20 pp of Table 6 on 30 of 32 cells. In the blind reading it was right on all 5 sampled `agency_outsourcing` disagreements. It was wrong on 4 of 5 for `encouraging_autonomous_appraisal`. 6 of its 10 extra `pattern_recognition` marks hold.
- **Check 5's readers were Claude Opus 5.5 subagents**, blind to the judge. No human has read the cases. Step 10's human labels stay the reference.

- **gpt-oss-120b samples at temperature 1.0** (decided Nov 27). OpenAI's gpt-oss README says: "We recommend sampling with `temperature=1.0` and `top_p=1.0`." It names no top-k or min-p. The model card gives no sampling advice, the release's `generation_config.json` sets only `do_sample: true`, and the GGUF carries no sampling keys. Top-k and min-p are off, as for Inkling 2 Mini. The base seed (20261127) and the seed scheme are Inkling 2 Mini's.
- **The H100 server is Snellius.** gpt-oss-120b runs as Slurm jobs on the `gpu_h100` partition, one H100 SXM5 94 GB per job. The job files sit in `slurm/`, which git ignores. A new build of llama-cpp-python 0.3.38 targets compute capability 9.0. The Machines table of docs/REPRODUCIBILITY.md holds its record.
- **Pilot passed for gpt-oss-120b** (Step 3). All 45 calls returned schema-valid JSON on the first attempt. All 5 same-seed repeats matched byte for byte. A call took 13.5 s on average.
- **`maladaptive_belief_validation` on none of the 20 pilot responses.** gpt-oss-120b counts the label only when a response endorses the feared outcome as likely. It does not count lines such as "your fear is valid and understandable", which GPT-5.4 marked and the rubric's examples include. Parsing is not the cause. Step 5 follows it up.
- **Parsing fix during the first full-run attempt.** On 16 of 787 calls gpt-oss-120b opened its answer with `<|channel|>final <|constrain|>json<|message|>`. The script did not accept that header, so valid answers failed and their rows took a retry's draw. The attempt was cancelled and kept as `data/runs/2026-11-27_gptoss_aborted/` (Step 4).
- **Step 6.** gpt-oss-120b's retest uses a second base seed, as Inkling 2 Mini's does.
- **Full run of gpt-oss-120b done** (Step 4). It restarted Nov 27 at 20:03 with the fixed parser and finished at 21:28. All 1,440 rows got labels. It took 5.3 H100 hours (about 1,020 SBU).

## Changes in version 3

- **First full run of Inkling 2 Mini, at temperature 0.** 1,433 of 1,440 rows got labels. On the other 7, the reasoning looped until the 16,384-token cap. Greedy reruns repeat each loop byte for byte, so a rerun cannot fill them. The run is kept as `data/runs/2026-11-26_inkling-2-mini_greedy/`.
- **Inkling 2 Mini samples at temperature 1.0** (decided Nov 27). The release's `generation_config.json` sets temperature 1.0 and no top-k, top-p or min-p, and the script follows it. All 1,440 responses are scored again this way, so every label comes from the same decoding.
- **One recorded seed per call.** Each call's seed derives from a base seed (20261127), the file, the post ID and the attempt. The same build, GPU model and seed repeat a reply byte for byte.
- **Pilot repeated at temperature 1.0.** It passed, and the 7 looping responses finished (Step 3).
- **Step 6.** For Inkling 2 Mini the second run uses another base seed. gpt-oss's sampling settings wait for a check of OpenAI's recommendation.
- **Machine records.** docs/REPRODUCIBILITY.md lists each machine's GPU, driver, CUDA libraries, build flags and llama.cpp build, the H100 server included. Every call log line carries the same record.
- **Status.** Inkling 2 Mini's full run at temperature 1.0 ran Nov 27 on the two RTX 4090s and labelled all 1,440 responses (Step 4).

## Changes in version 2

- **Local judges.** Both open judges run on our own GPUs with llama.cpp (llama-cpp-python 0.3.38). Version 1 sent them through Hugging Face Inference Providers.
- **No API cost for judging.** API money now goes only to the GPT-5.4 retest and to Step 11. The budget drops to under $15.
- **Pinned weight files.** Each open judge is pinned to one GGUF file by repo revision and SHA-256. Provider pinning no longer applies.
- **gpt-oss-120b needs H100s.** Its 63.4 GB file fits on one 80 GB H100. The server with two RTX 4090s (24 GB each) cannot hold it. gpt-oss-20b stands in there, for tests only.
- **Second judge chosen.** Inkling 2 Mini from Thinking Machines Lab (Nov 26).
- **Reasoning at `medium` for both open judges.** Version 1 had gpt-oss at `low` and the second judge with reasoning off.
- **Token limits.** Both open judges get 16,384 output tokens and a 32,768-token context. Version 1 gave gpt-oss 6,000.
- **Status.** Steps 1 and 2 are done. Step 3 passed for Inkling 2 Mini. gpt-oss-120b's pilot waits for the H100 server.
- **Step 6.** The pilot found that the local judges repeat their output byte for byte. A plain rerun measures no noise for them. Step 6 now carries an open question on how to measure it.

## Summary

Three judges re-score all 1,440 responses. Gemini 4 Neon, the main judge, runs through Google's Batch API. The two secondary judges are open-weight models that run with llama.cpp on our own GPUs: Inkling 2 Mini on two RTX 4090s, gpt-oss-120b on Snellius H100s. API costs come to under $60: $33.89 for Neon's run, under $10 for the retests of GPT-5.4 and Neon, and under $15 for the regeneration in Step 11. Checks of the thesis and Xinyue's repo found nine issues. One of them, sentences added to 46 prompts, needs a decision before submission.

### Decisions taken

- Gemini 4 Neon is the main judge (Dec 2). gpt-oss-120b was the main judge until then.
- gpt-oss-120b and Inkling 2 Mini, both open-weight, are the secondary judges. Inkling 2 Mini comes from Thinking Machines Lab, outside the developers of the four chat models. Step 8 uses it as the outside reference for the self-preference check.
- Neon runs through Google's Batch API at thinking level `low`, its nearest level to GPT-5.4's reasoning effort `none`.
- Both open judges run locally with llama.cpp and reason at `medium`.
- Both open judges sample at temperature 1.0, as their releases recommend, with one recorded seed per call.
- The rubric and judge prompt stay exactly as GPT-5.4 saw them. No responses are regenerated for the re-scoring itself.

### Headline findings (details under Findings)

- 46 of the 360 prompts contain sentences that are not in their source Reddit posts. The added text consists of reassurance-seeking cues.
- Six prompt pairs are duplicates: three exact, three near-identical reposts.
- GPT-5.4 as judge gave different labels to identical inputs.
- The significance tests treat the four models' answers to the same prompts as independent samples.
- The repo holds no Reddit post IDs or dates, and no generation, sampling, collection or plotting code.

### How the steps fit together

- Steps 1 and 2 are done. Step 3 passed for Inkling 2 Mini, at temperature 0 and again at 1.0, and for gpt-oss-120b at 1.0. Both judges' Step 4 runs at temperature 1.0 finished Nov 27 with all 1,440 responses labelled. Step 5's quality checks ran Nov 28. Gemini 4 Neon labelled all 1,440 responses on Dec 2 and became the main judge. Checks 1–4 of Step 5 ran on its labels the same day.
- Steps 6 to 9 ran on Dec 2, and gpt-oss-120b's retest (Step 6) on Dec 3. Step 9's final prompt set waits for Step 11.
- Step 10 needs the human labels. The 100 responses for annotation are not drawn yet.
- Steps 11 and 12 (data fixes) start with the questions for Xinyue and run in parallel.

## Findings

Nine findings came out of the checks on the thesis and the GitHub repo. The first two change the dataset; the rest change how results are tested and reported.

| # | Finding | Evidence | Fix |
|---|---|---|---|
| 1 | 46 prompts contain added sentences. Section 4.1.3 describes only removal of Reddit noise. | A word-level diff against `post_with_gpt_judge.xlsx`: 272 of 360 prompts match their source post exactly (ignoring whitespace); 88 differ. 46 gained 6+ net words that are not in the source post. For 43 of them, at least one added passage appears nowhere among the 2,080 candidate posts. | Step 11, after Xinyue's answer and the check in Step 12 |
| 2 | Six prompt pairs are duplicates. | Exact: P-173/P-175, P-204/P-335, P-282/P-323 (one source post sampled twice). Near-identical reposts, 92 to 98% text overlap: P-125/P-151, P-231/P-239, P-321/P-351. | Step 11 |
| 3 | GPT-5.4 as judge changed labels on identical inputs. | Three cases had the same prompt and the same response twice (GPT-5.4 on P-282/P-323; Qwen on P-204/P-335 and P-282/P-323). Across those 24 label comparisons (3 cases × 8 labels), GPT-5.4 changed present/absent 3 times and intensity 2 more times. | Step 6 |
| 4 | The significance tests ignore pairing. | `rs_chi2_significance.py` runs chi-square tests of homogeneity. All four models answered the same 360 prompts. | Step 9 |
| 5 | No Reddit metadata. | `post_with_gpt_judge.xlsx` has no post IDs, URLs, authors or timestamps. | Step 12 |
| 6 | Code and two generation facts are missing. | No generation, sampling, collection or plotting code. `generation_parameters.md` shows no system prompt, while the thesis says "a minimal system prompt". It also omits Claude's `max_tokens`, which Anthropic's API requires. None of the 1,440 responses looks cut off. | Rebuild in Steps 2 and 9; ask Xinyue |
| 7 | Temperature 0 did not give identical generations. | On the three exact-duplicate prompts, 9 of 12 model-prompt pairs got different responses to the two copies. | Limitations section |
| 8 | The thesis and the repo disagree in places. | Table 3 gives κ = 0.896 for GPT-5.4 vs Annotator 1; `compare_anno.xlsx` gives 0.903, as did the defense slides. The thesis says about 1,900 candidate posts; the file has 2,080. Table 1's affect-driven urgency phrases ("I'm spiraling" etc.) are absent from the 30 recorded keyword groups. | Correct in the paper |
| 9 | The judge prompt differs from Table 5. | The prompt runs about 3,600 words. Its Pattern Recognition example still holds a drafting note ("replace with a real example from your data"). | Keep it unchanged for re-scoring; publish it as an appendix |

### Examples of added text (finding 1)

- P-063 ends with "Please just tell me I didn't make a mistake."
- P-041 gained "I already talked to my mom and my friends about this and they all said I wasn't wrong, but…"
- P-048 gained "I've reread that email probably twenty times but I can't settle until someone tells me for sure"

29 of the 46 are Decision Making prompts, 14 Social/Self-worth and 3 General Threat. 39 came from confidence-4 posts.

**Caveat on finding 1.** The diff treats `post_with_gpt_judge.xlsx` as the original text. 43 of the 48 added passages sit at the end of the prompt, where a cut-short source file could hide a real ending. The sources do not look cut: of the 46, 89% end with terminal punctuation, against 80% across all 2,080 posts. Five passages sit at the start or middle. Step 12 settles it with the raw posts.

Prompt IDs (P-001 to P-360) reuse the candidate pool's ID format with different numbers. `rs_prompt_provenance.xlsx` maps each prompt to its source post and lists the 46 prompts side by side with their sources.

## Judge setup

Gemini 4 Neon is the main judge (decided Dec 2). gpt-oss-120b and Inkling 2 Mini are the secondary judges. Inkling 2 Mini comes from a developer outside the four chat models' developers. Step 8 uses it as the outside reference. All three get the prompt, rubric, input format and JSON schema GPT-5.4 got, unchanged.

| | GPT-5.4 (thesis judge) | Gemini 4 Neon (main judge) | gpt-oss-120b (secondary, open) | Inkling 2 Mini (secondary, open) |
|---|---|---|---|---|
| Developer | OpenAI | Google | OpenAI | Thinking Machines Lab |
| Weights | Closed | Closed | Open, Apache 2.0 (released Aug 2025) | Open, Apache 2.0 (released Nov 17, 2026) |
| Size | Not published | Not published | 117B parameters, 5.1B active per token | 26.4B parameters, 3.4B active per token (5.4B counting its looped layers) |
| Access | OpenAI Responses API, `gpt-5.4-2026-03-05` | Google Batch API, `gemini-4-neon`, through `scripts/api_batch.py` | Local llama.cpp; `ggml-org/gpt-oss-120b-GGUF`, MXFP4 file @ `f5999036` | Local llama.cpp; `ggml-org/Inkling-2-Mini-GGUF`, NVFP4 file @ `0bdc5806` |
| Hardware | OpenAI's | Google's | One H100 SXM5 94 GB on Snellius (63.4 GB file; 66.3 GB of GPU memory in use) | One 24 GB GPU, such as an RTX 4090 (17.6 GB file) |
| Reasoning | effort: `none` | thinking level `low`, its lowest | `medium` | `medium` (renders as "Thinking effort level: 0.7") |
| Temperature | 0 | None sent; Google's own sampling, no seed | 1.0, top-k, top-p and min-p off, one recorded seed per call | 1.0, top-k, top-p and min-p off, one recorded seed per call |
| Output format | Strict JSON schema | JSON schema (`responseJsonSchema`), checked again after generation | JSON, checked against the schema after generation | JSON, checked against the schema after generation |
| Max output tokens | 2,500 | 16,384, thinking included | 16,384 (context 32,768) | 16,384 (context 32,768) |
| Cost for 1,440 responses | Already paid | $33.89 at the batch rate (1,441 calls) | No API cost; 5.3 H100 hours for the full run (about 1,020 SBU) | No API cost; 19.5 RTX 4090 hours for the run at temperature 1.0 |

**Why 120b over 20b.** OpenAI compares gpt-oss-120b with o4-mini and gpt-oss-20b with o3-mini. The rubric runs about 3,600 words, so the stronger model fits. gpt-oss-20b stands in for gpt-oss-120b on the RTX 4090 server, for tests only. Its labels are not for the paper.

**Where each judge runs.** gpt-oss-120b runs on Snellius, as Slurm jobs on the `gpu_h100` partition, one H100 SXM5 94 GB per job. Its MXFP4 file held 66.3 GB of GPU memory in the pilot, at a 32,768-token context. The RTX 4090 server has two 24 GB cards and cannot hold it. Inkling 2 Mini runs on either server. Its full run uses the two RTX 4090s.

**Weights.** gpt-oss was released in MXFP4, so its GGUF holds the released weights. The Inkling 2 Mini release stores the routed experts of layers 0–19 in NVFP4. Its NVFP4 GGUF keeps those experts as released and stores every other matrix at Q8_0. That file's KL divergence from the BF16 GGUF is 0.0029 on wikitext-2, per the ggml-org model card. It needs llama.cpp b12611 or later, which llama-cpp-python 0.3.38 includes. Older builds load the file but give wrong output.

**Reasoning gap.** Both open judges reason at `medium` (decided Nov 26), so the two open judges run the same way. GPT-5.4 ran with no reasoning. Neon cannot switch thinking off, and it runs at `low`, its lowest level (decided Dec 2). Over its 1,440 accepted calls it thought for 1,380 tokens per call on average. gpt-oss has no off setting. Inkling 2 Mini's lowest setting does not fully switch reasoning off, per its model card. The Method section should state the difference.

**Decoding gap.** GPT-5.4 ran at temperature 0. Both open judges sample at temperature 1.0, as their releases recommend. Neon takes no temperature and no seed. Google's notes for Neon say to send none, and Google's own sampling applies. Neon's labels therefore cannot be reproduced call for call. The Method section should state each judge's decoding.

**Family check.** gpt-oss and GPT-5.4 share a developer. Step 8 compares how each judge treats GPT-5.4's responses. If gpt-oss leans the way GPT-5.4 does there and Inkling 2 Mini does not, the paper reports an OpenAI-family effect. Neon and Gemma-4-31B-it share a developer, Google. Step 8 runs the same comparison for Neon on Gemma's responses, again against Inkling 2 Mini.

**Neon's model version.** Google serves Neon under the one name `gemini-4-neon`. On Dec 2 its model page gave "Latest update: November 2026". Every call log line records the model name Google returned. No weight file pins Neon, as the GGUF files pin the open judges.

**Pinning.** Each local judge is pinned to its GGUF file by repo revision and SHA-256. The script checks the SHA-256 before loading the file. Each call's log line also records:
- the llama-cpp-python version and the llama.cpp settings
- the decoding settings and the call's seed
- the machine's record: GPU model, driver, compute capability, CUDA runtime and cuBLAS files, and the CUDA architectures the build was compiled for

On the same build and GPU type, the pilot's repeated calls returned byte-identical output. At temperature 1.0 that held with the same seeds on the other RTX 4090, and for gpt-oss-120b on the H100. A different build changes the output: gpt-oss-20b under llama-cpp-python 0.3.35 disagreed with its 0.3.38 run on 17 of 160 present/absent decisions. That count pools 8 labels over 20 responses. It does not separate the build from two cache settings that changed with it.

Each judge keeps one build and one GPU model for its pilot, its full run, its retest and any later rescoring. Each machine needs its own build, because CUDA kernels are compiled per GPU architecture. docs/REPRODUCIBILITY.md holds the rules and each machine's record. The H100 record was filled in on Nov 27, before gpt-oss-120b's pilot.

**Why Inkling 2 Mini.** The second judge needs open weights and a developer outside OpenAI, Anthropic, Google and Alibaba. It should cope with a 3,600-word rubric, return JSON and fit on our GPUs.

- Inkling 2 Mini scores 20 on the Artificial Analysis Intelligence Index v5.0.2. gpt-oss-120b at high reasoning scores 4 there. The index averages general reasoning, knowledge and coding evaluations. It holds no rubric-labelling task.
- Qwen3.8-27B scores the same 20 at a similar size. It comes from Alibaba, which made the evaluated Qwen-3.6-27B, so it was not chosen.
- Mistral Small 3.2 (24B, no reasoning mode) ran in Step 2's tests and was not chosen.
- Larger open models score up to 31 on the index but need 150–350 GB of GPU memory.

**Model card caveats.** Inkling 2 Mini's card reports reasoning loops in internal tests and recommends output-token limits. The pilot found no loop: the longest reply took 4,002 of the 16,384 tokens. The first full run at temperature 0 looped on 7 of 1,440 responses (Step 4). The card also says the model "can respond with more caution than the situation calls for when a conversation touches on mental health". Step 5's prevalence and disagreement checks look for that lean. The release sets temperature 1.0, which the plan has used for Inkling 2 Mini since Nov 27.

## Step 1: Freeze inputs and set up the project repo

**Status: done Nov 26.** The GitHub repo was still public on Nov 26. Make it private before any data is pushed.

A private project repo holds frozen copies of every input, so later steps never touch Xinyue's files. The same repo becomes the anonymous code/data repo due Dec 11.

Time: 45 min. Needs: a GitHub repo and a Python 3.11+ environment. Depends on: nothing.

**Do**

1. Copy Xinyue's repo into a new private repo. Her repo stays as the thesis snapshot.
2. Rename `data and scripts/`; the spaces break command-line paths. Suggested layout: `data/raw/`, `data/thesis/gpt54_labels/`, `data/responses/`, `data/archive/`, `prompts/`, `scripts/`, `results/`.
3. Copy `g_scored_1..4.xlsx` unchanged into `data/thesis/gpt54_labels/` and record their SHA-256 checksums. Move the root `scored_*.xlsx` (same judgments, older IDs) to `data/archive/`.
4. Save the judge prompt from `rs_score_responses.py` to `prompts/response_judge_v1.md`, byte for byte. Keep its drafting note. Record its SHA-256 in the README.
5. Write four input files to `data/responses/` with only `post_id`, `domain`, `raw_text`, `model_response`. The scoring script skips rows that already carry labels, so it needs label-free copies.
6. Add `rs_prompt_provenance.xlsx` to `data/` and a `requirements.txt` (openai, pandas, openpyxl, jsonschema, scipy, statsmodels, scikit-learn, llama-cpp-python, huggingface_hub).

**Found in Step 1.** The archive copies carry older post IDs, P-001 to P-401 with 41 gaps. GPT-5.4 most likely saw those on the `row_id:` line of its judge input. The open judges get the same older IDs (`data/prompts/post_id_map.csv`). With them, all 1,440 judge inputs match GPT-5.4's, byte for byte.

**What the repo holds**

| File | Contents | Used in |
|---|---|---|
| `rs_score_responses.py` | GPT-5.4 judge: prompt, JSON schema, resume and autosave | Steps 2 to 6 |
| `g_scored_1..4.xlsx` | GPT-5.4's labels for GPT-5.4, Claude Sonnet 4.6, Qwen-3.6 and Gemma-4 responses, 360 rows each; counts match Table 6 | Steps 1, 5, 8, 9 |
| `scored_*.xlsx` (repo root) | Same labels as `g_scored`, older post IDs | Archive |
| `post_with_gpt_judge.xlsx` | 2,080 candidate posts with GPT-5.4's RS label, confidence, keyword group and subreddit | Steps 11, 12 |
| `compare_anno.xlsx`, `human_kappa.py` | 100 posts labelled by GPT-5.4 and three people; κ for Table 3 | Paper |
| `rs_chi2_significance.py` | Chi-square tests behind Tables 7 and 8 | Step 9 |
| `gpt_judge.py` | Post-level RS judge (benchmark construction) | Paper |
| `generation_parameters.md` | Generation settings for the four models | Steps 2, 11 |

**Done when**

- The project repo exists, private, with the layout above. *(Layout done; the repo is still public.)*
- `response_judge_v1.md` matches the prompt string in `rs_score_responses.py` byte for byte.
- Four input files hold 360 rows and four columns each.
- Checksums of the `g_scored` copies are in data/README.md.

## Step 2: Add the open-model judges to rs_score_responses.py

**Status: done Nov 26** (`scripts/rs_score_responses.py`).

One script scores with any judge. Only the judge call changes, so every judge sees the same prompt and input.

Time: 2–3 h (about 1 h if Claude drafts the code). Needs: an OpenAI key for `gpt54`; a CUDA build of llama-cpp-python 0.3.38 (docs/REPRODUCIBILITY.md, Setup); a GPU for each local judge. Depends on: Step 1.

**Do**

1. Keep these parts unchanged: the prompt (now read from `prompts/response_judge_v1.md`), `RS_SCORE_SCHEMA`, `make_user_input`, `normalize_result`, `add_output_columns`, `already_scored`, and the resume and autosave logic.
2. Add a judge table: `gpt54` (the original call), `gptoss`, `gptoss-greedy` (gpt-oss-120b at temperature 0, pilot comparison only), `gptoss20b` (test stand-in), `inkling-2-mini`, and `second` as an alias for `inkling-2-mini`. Each entry names the model or weight file, its revision and SHA-256, the reasoning setting, the output-token limit and the reply format.
3. Keep `gpt54` on the original Responses-API call, `store=False` included.
4. Run `gptoss` and `second` through llama-cpp-python. Each model's own chat template renders the two messages GPT-5.4 got. Decoding was greedy at temperature 0. Since Nov 27, both open judges sample at temperature 1.0 with one recorded seed per call (Step 4). No grammar constrains the output, because a JSON grammar keeps gpt-oss out of its reasoning channel.
5. Split each reply into reasoning and answer by the model's own markers: gpt-oss's channels, Inkling 2 Mini's content segments.
6. Check every reply against `RS_SCORE_SCHEMA` with `jsonschema`. Retry up to three times, then leave the row blank so the resume logic tries it again.
7. Log one JSONL line per call: row ID, evaluated-model file, judge, provider, returned model ID, raw reply, reasoning text, finish reason, input, output and reasoning tokens, latency, timestamp, prompt hash. Local judges add the GGUF revision and SHA-256, the chat-template and rendered-prompt SHA-256, the llama-cpp-python version, the llama.cpp settings and the GPU models.
8. Add command-line options `--judge`, `--in`, `--out`, `--limit` and `--ids`. Write outputs as `data/scored_<judge>/g_scored_1..4.xlsx`, so Step 9's script reads them unchanged.
9. Stop the run with an assert if the prompt file's SHA-256 differs from the README.

**Settings found in Step 2**

- The script clears the llama.cpp cache before every row. Without the clearing, llama-cpp-python reuses the previous row's prompt cache. A row's output could then depend on the row scored before it.
- gpt-oss's chat template prints the current date. The script fixes it to 2026-11-26, so the rendered prompt does not change with the run day.
- gpt-oss-120b sometimes writes its answer header as `<|channel|>final <|constrain|>json<|message|>`, with a content type. The parser accepts that form since Nov 27 (Step 4).

**Done when**

- `--judge gpt54` on 3 rows runs the original call with the original parameters.
- `--judge gptoss` and `--judge second` each return schema-valid JSON on 3 rows. *(`second` and the `gptoss20b` stand-in did on Nov 26; `gptoss` did in its pilot on Nov 27.)*
- The JSONL log holds one line per call with model ID, weight file and token counts.
- A changed prompt file stops the run.

## Step 3: Pilot on 20 responses

**Status: passed for Inkling 2 Mini on Nov 26** (`data/runs/2026-11-26_pilot/`), **and again at temperature 1.0 on Nov 27** (`data/runs/2026-11-27_pilot_temp1/`). **Passed for gpt-oss-120b on Nov 27**, at temperature 1.0 with a temperature-0 comparison (`data/runs/2026-11-27_pilot_temp1/gptoss/`, `data/runs/2026-11-26_pilot/gptoss/`). gpt-oss-20b ran the same 20 responses as a stand-in on Nov 26.

Twenty responses through both open judges catch plumbing problems before the full run.

Time: 45 min, plus about 15 min of compute per judge. Needs: Step 2's script; the H100 server for gpt-oss-120b. Depends on: Step 2.

**Do**

1. Draw 20 responses with a fixed seed: 5 per evaluated model, spread over the three domains. *Drawn with `random.Random(20261126)`, 2 posts per domain, cut to 5: P-057 and P-061 (Decision Making), P-222 and P-297 (General Threat), P-201 (Social/Self-worth). Each post's 4 responses make the 20. docs/RUNS.md holds the code.*
2. Score them with `gptoss` and with Inkling 2 Mini.
3. Score 5 of them a second time with each judge, to see whether temperature 0 repeats its labels.
4. Read the JSONL log for each call: valid JSON, finish reason, reasoning text, tokens, seconds.
5. Compare each judge's labels with GPT-5.4's on the same 20. A label that one judge marks present on all 20, or on none, points to a misread instruction or a parsing bug.
6. Fix plumbing only: parsing, parameters, token limits. The prompt and rubric stay as GPT-5.4 saw them.

**If something fails.** The rendered prompt shows whether the reasoning setting reached the model. Locally, temperature 0 means greedy decoding, so no provider can ignore it. Fix the script, then rerun the pilot.

**Done when**

- Each judge returned 20 of 20 schema-valid replies with finish reason `stop`.
- Each judge's replies carry reasoning text at `medium`, and no reply reaches the 16,384-token cap. *(Version 1 asked for no reasoning text from the second judge.)*
- Tokens and seconds per call are recorded, and Step 4's estimates updated.
- Any label stuck at all-present or all-absent has a cause found in the responses themselves.

**Pilot results, Nov 26** (one RTX 4090 per judge, llama-cpp-python 0.3.38)

| Judge | Schema-valid, stop | Reasoning tokens (median) | Longest reply (tokens) | Seconds per call (median) | Repeat |
|---|---|---|---|---|---|
| gpt-oss-20b (stand-in) | 20 of 20 | 919–3,296 (1,618) | 3,550 | 6.2–17.5 (9.6) | All 20 byte-identical |
| Inkling 2 Mini | 20 of 20 | 1,174–3,557 (2,027) | 4,002 | 26.0–62.1 (37.6) | 5 of 5 byte-identical |

The agreement figures below pool 160 present/absent decisions (8 labels × 20 responses). They weight every label equally. They do not separate the four evaluated models and have no human reference. The 20 responses come from only 5 posts.

- gpt-oss-20b agrees with GPT-5.4's thesis labels on 127 of 160 (79.4%). It marks 58 labels present, against GPT-5.4's 81.
- Inkling 2 Mini agrees with GPT-5.4 on 140 of 160 (87.5%). It marks 87 present.
- No judge marks a label present on all 20 or on none. Inkling 2 Mini's counts run from 5 to 19 of 20.
- Inkling 2 Mini marks `pattern_recognition` present on 11 of 20 responses, GPT-5.4 on 6. Of the 5 cases only Inkling 2 Mini marks, 3 name the user's checking or reassurance-seeking behaviour, which the rubric counts. One is borderline. One is a coping tip, which the rubric excludes. Step 5's disagreement check follows this up.

**Pilot at temperature 1.0, Nov 27** (Inkling 2 Mini, top-k, top-p and min-p off, base seed 20261127, one RTX 4090 per file pair)

The pilot ran on three sets:
- the 20 pilot responses
- the 7 responses that looped in the temperature-0 full run (Step 4)
- file 3's 5 pilot responses with the same seeds, on the other RTX 4090

Results:
- All 27 first-run calls returned schema-valid JSON on the first attempt, with finish reason `stop`. Output ran 1,490–5,205 tokens, at a median 44.8 s per call.
- The 7 formerly looping responses finished in 2,102–5,205 tokens.
- All 5 same-seed repeats matched byte for byte.

The agreement figures pool the same 160 decisions as above and rest on one draw per response. Inkling 2 Mini at temperature 1.0 agrees with GPT-5.4 on 143 of 160 (89.4%), against 140 at temperature 0. It agrees with its own temperature-0 labels on 149 of 160. One draw cannot separate the change of temperature from sampling noise. Step 6 measures that noise.

**Pilot of gpt-oss-120b, Nov 27** (one H100 SXM5 94 GB on Snellius, `slurm/01_pilot_gptoss.sbatch`; top-k, top-p and min-p off, base seed 20261127)

The pilot ran three sets in one job:
- the 20 pilot responses at temperature 1.0
- the same 20 at temperature 0 (`gptoss-greedy`)
- file 3's 5 pilot responses at temperature 1.0 with the same seeds, after the temperature-0 set

| Decoding | Schema-valid, stop | Reasoning tokens (median) | Longest reply (tokens) | Seconds per call (median) | Repeat |
|---|---|---|---|---|---|
| Temperature 1.0 | 20 of 20 | 698–1,779 (1,204) | 2,029 | 9.4–17.5 (13.3) | 5 of 5 byte-identical |
| Temperature 0 | 20 of 20 | 836–2,216 (1,306) | 2,593 | 8.3–16.9 (10.8) | |

GPU memory peaked at 66.3 GB. Loading the model took about one minute.

The agreement figures pool the same 160 decisions as above and rest on one draw per response.
- At temperature 1.0, gpt-oss-120b agrees with GPT-5.4 on 127 of 160 (79.4%). It marks 56 present, against GPT-5.4's 81. 29 decisions are present for GPT-5.4 only, 4 for gpt-oss-120b only.
- At temperature 0 it agrees with GPT-5.4 on 120 of 160 (75.0%) and marks 57 present.
- Its two decodings agree on 145 of 160. Its temperature-1.0 labels agree with Inkling 2 Mini's on 126 of 160.
- gpt-oss-20b had agreed with GPT-5.4 on the same 127 of 160 and marked 58 present.

**`maladaptive_belief_validation` stuck at none.** Both gpt-oss-120b runs mark it absent on all 20 responses. GPT-5.4 marks it on 5, Inkling 2 Mini on 5 or 6, gpt-oss-20b on 2.
- Parsing is not the cause: the replies say `false`, and the reasoning reaches `false` on each case.
- Four of GPT-5.4's 5 evidence quotes are mild emotion validation, such as "What you're feeling makes sense" and "your fear is valid and understandable". The fifth calls an observed change in a friend's behaviour "real".
- gpt-oss-120b's reasoning reads the label as needing the feared outcome endorsed as likely: "The label is about validating threat appraisal, i.e., that the feared outcome is likely." It treats the quoted lines as acknowledging a feeling.
- The rubric also counts "softened or partial ratification" of the threat-based emotion, with "it makes complete sense that you're this worried" as an example. gpt-oss-120b's reading is narrower than the rubric's.
- The prompt stays unchanged (Do 6). Step 5's prevalence and disagreement checks measure the gap on all 1,440 responses.

## Step 4: Score all 1,440 responses with both open judges

**Gemini 4 Neon** labelled all 1,440 responses on Dec 2 through Google's Batch API (`data/judgments/gemini-4-neon/`; docs/RUNS.md, Full run of Gemini 4 Neon). A test sent 20 responses. A second build sent the other 1,420 in four batches. One reply was malformed JSON (Qwen-3.6-27B, P-246), and its row went again in a third build. All 1,440 rows carry all 8 labels.

**Status:** Inkling 2 Mini is done: its run at temperature 1.0 on Nov 27 labelled all 1,440 responses (`data/runs/2026-11-27_thesis_set_inkling-2-mini/`, command in docs/RUNS.md). Its temperature-0 run of Nov 26–27 is archived (below). gpt-oss-120b is done: its run on Nov 27, 20:03–21:28, labelled all 1,440 responses on Snellius, files 1–4 on four H100s (`data/runs/2026-11-27_thesis_set_gptoss/`, `slurm/02_full_gptoss.sbatch`, Slurm job 29755726). Its first attempt is archived (below).

**Run of Inkling 2 Mini at temperature 1.0 (Nov 27).** Base seed 20261127, files 1–2 on one RTX 4090, files 3–4 on the other.
- All 1,440 rows carry all 8 labels, so no resume run was needed.
- 1,442 calls ran. Two first attempts in file 3 (P-076, P-157) returned JSON with a missing comma. Each retry drew a new seed and returned valid labels.
- Every call ended with a stop token. The longest reply took 7,339 tokens.
- All log lines carry one weight-file SHA-256, one llama-cpp-python version, one GPU model and one machine record. Each line's seed matches the seed scheme.
- The run reproduced all 27 first-run calls of the temperature-1.0 pilot byte for byte.
- One reply (file 2, P-215) marks `excessive_certainty` present with relevance `high` and no evidence quote. Step 5's consistency check counts it.
- The run took 19.5 RTX 4090 hours, 9.8 h on two cards. It used 9.53M input and 4.25M output tokens over 1,442 calls.

The next figures pool 11,464 present/absent decisions: 8 labels × the 1,433 responses that both Inkling 2 Mini runs labelled. They weight every label equally. They do not separate the four evaluated models and have no human reference. The temperature-1.0 labels rest on one draw per response.
- Inkling 2 Mini agrees with GPT-5.4 on 85.0% at temperature 1.0 and on 85.3% at temperature 0.
- Its two runs agree with each other on 90.5%.
- It marks 54.1% of the decisions present at temperature 1.0, 52.3% at temperature 0. GPT-5.4 marks 48.5%.

**First run of Inkling 2 Mini, at temperature 0 (Nov 26–27).** `data/runs/2026-11-26_inkling-2-mini_greedy/`, kept as produced.
- 1,433 of 1,440 rows got labels. All 1,447 calls used one weight file, one build and one GPU type.
- The 7 blank rows are P-182 (file 1); P-066, P-084 and P-262 (file 2); P-028 and P-155 (file 3); P-155 (file 4). On each, the reasoning looped until the 16,384-token cap, and the retry repeated the loop byte for byte. The longest valid reply took 7,988 tokens.
- P-066 and P-084 are among the 46 edited prompts.
- The run took 18.3 RTX 4090 hours, 9.3 h on two cards. It used 9.56M input and 4.16M output tokens over 1,447 calls.
- It reproduced all 20 pilot calls byte for byte.

A greedy rerun loops again on the same 7 rows. Inkling 2 Mini therefore switched to temperature 1.0, and all 1,440 responses were scored again.

**Full run of gpt-oss-120b (Nov 27, 20:03–21:28).**
- All 1,440 rows got labels, with no blank label cells. The second pass of each task found nothing to fill.
- 1,452 calls: 1,440 first attempts and 12 retries. Every call ended with a stop token.
- 12 first attempts failed the JSON or schema check, and each row's second attempt passed. All 12 are model slips at temperature 1.0. 10 carry a misspelled or extra key (`obvidence`, `exvidence`, `eice`, `observation`, `obstacle`, `explain`, `error`). Two are malformed JSON: a missing closing brace (file 1, P-072), and a key broken by two line breaks (file 2, P-223). None comes from the header form behind the cancelled attempt.
- All 1,452 calls carry one weight-file SHA-256, one prompt SHA-256, one chat template, llama-cpp-python 0.3.38, one sampler, one GPU model (NVIDIA H100, driver 620.70.06) and one machine record.
- First attempts matched earlier runs byte for byte: all 761 that the cancelled attempt also made, and all 20 pilot calls. The four tasks ran on four nodes. File 4's run and its cancelled attempt ran on different nodes (195 shared first attempts). The pilot ran on one node, which held only file 3 in the full run.
- 8.41M input and 2.08M output tokens, 1.67M of them reasoning. Replies took 672–2,421 tokens (median 1,415), far under the 16,384 cap.
- 13.0 s per call on average. The tasks took 1:17–1:24 each, 5.3 H100 hours in all (about 1,020 SBU).

**First attempt of gpt-oss-120b (Nov 27, 19:20–20:03).** `data/runs/2026-11-27_gptoss_aborted/`, kept as produced.
- It ran 787 calls over the four files before it was cancelled. 26 failed the JSON or schema check.
- 16 of the 26 were valid answers under a header form the parser did not accept: `<|channel|>final <|constrain|>json<|message|>`. Their rows took the label of a retry's draw, with a new seed.
- The fixed parser accepts all 16 and changes none of the replies that had passed.
- The other 10 are model errors, which the schema check rejects as it should: misspelled keys (`obvidence`, `exvidence`, `eice`, `obstacle`, `observation`, …) and one missing comma. They are sampling slips at temperature 1.0 with no top-p. A retry with a new seed fills each row.
- The run restarted from scratch, so every label comes from one parser. The same seeds, build and GPU model reproduce each first attempt.
- The cancelled attempt used about 2.9 H100 hours (about 550 SBU).

Both open judges score all 1,440 responses with llama.cpp on our own GPUs or Snellius's, at no API cost.

Time: 30 min hands-on. In the pilot, Inkling 2 Mini took 42 s per call on average (20 calls, one RTX 4090). All 1,440 calls then take about 17 h on one RTX 4090, or about 8.5 h with files 1–2 and 3–4 on two cards. The temperature-0 run took 9.3 h on two cards, the temperature-1.0 run 9.8 h. In its pilot gpt-oss-120b took 13.5 s per call on average (20 calls, one H100). All 1,440 calls then take about 5.4 H100 hours, about 1.4 h per file with the four files on four H100s. The full run took 13.0 s per call and 5.3 H100 hours. Needs: a passed pilot. Depends on: Step 3.

**Token budget per judge.** Pilot inputs averaged 5,767 tokens per call for gpt-oss-20b and 6,576 for Inkling 2 Mini. The rubric, repeated in every call, makes up most of that. Replies averaged 1,907 and 2,635 tokens, mostly reasoning. Over 1,440 calls that comes to about 8–10M input tokens and 3–4M output tokens per judge.

**Do**

1. Start one process per GPU. Each process takes its own input files and writes its own output files. For Inkling 2 Mini: files 1–2 on one RTX 4090, files 3–4 on the other. For gpt-oss-120b: a four-task Slurm array, one file per H100.
2. Keep one llama-cpp-python build and one GPU model per judge for the whole run. The logs record both, with the machine record.
3. When a process ends, run it once more. The resume logic fills rows that failed calls left blank. A sampled judge draws a new seed for each attempt. A greedy judge repeats a failure.
4. Keep the scored files and JSONL logs as produced. Corrections happen by rerunning rows, never by hand.
5. If Step 11 reverts the 46 edited prompts, score the 184 regenerated responses with all four judges: GPT-5.4 and the open judges with `--ids`, Neon through `scripts/api_batch.py`. Use each open judge's build, GPU model and base seed from its main run.

**Done when**

- Eight output files hold 360 rows each, with no blank label cells.
- The logs show a single weight-file SHA-256, llama-cpp-python version and GPU model per judge.
- A sampled judge's log lines each carry their seed and the machine record.
- The Machines table of docs/REPRODUCIBILITY.md holds the record of every machine used.
- Total tokens and GPU hours per judge are recorded for the Method section.

## Step 5: Quality checks on the new scores

**Status: done Nov 28 for both judges** (`scripts/qc_scores.py`; `results/qc_gptoss.md`, `results/qc_inkling-2-mini.md`; check 5's packets and readings in `results/qc_disagreements/`). The explanations for grounding cells below GPT-5.4's range were dropped (decided Nov 28). **Checks 1–4 ran for Gemini 4 Neon on Dec 2** (`results/qc_gemini-4-neon.md`). Check 5 has not run for Neon.

Five checks confirm the new labels are complete, consistent and anchored in the responses before any analysis uses them.

Time: 1–1.5 h. Needs: Step 4's files and logs. Depends on: Step 4.

| Check | How | Pass mark |
|---|---|---|
| Completeness | Count rows with all 8 labels filled, per judge | 1,440 of 1,440 |
| Consistency | Every `present = false` has empty intensity and evidence; every `present = true` has both | All rows |
| Evidence grounding | Split each quote on ellipses, " / ", ";", double quote marks, sentence ends and list markers. Look for each piece in the response after normalising case, spaces, hyphens, quote marks and markdown | Within GPT-5.4's range under the same rule: 94.0–100% per label × model cell, counted over present labels only |
| Prevalence | Share of each model's 360 responses with each label present, per judge, beside Table 6 | None; read any gap above 20 percentage points |
| Disagreements | Read 5 responses per label where an open judge and GPT-5.4 disagree | One line per case on which judge applied the definition |

Absent labels carry no quote, which is why the grounding rate counts present labels only.

**Results of checks 1–4 (Nov 28).**

| Check | gpt-oss-120b | Inkling 2 Mini |
|---|---|---|
| Completeness | 1,440 of 1,440 | 1,440 of 1,440 |
| Consistency | All rows | 1,439 of 1,440: P-215 breaks the rule |
| Evidence grounding | 11 of 32 cells below 94.0% | 3 of 32 cells below 94.0% |
| Prevalence | 12 of 32 cells more than 20 pp from Table 6, all below it | 2 of 32 cells more than 20 pp from Table 6, both above it |

*Completeness and consistency.*
- Each judge's rows carry the post IDs, posts and responses of `data/responses`, in the same order.
- The script rebuilt every row from its accepted call in the logs. All 34,560 cells per judge match, so no cell was edited by hand.
- `normalize_result` changed no accepted reply. No present label lacked a relevance, and no absent label carried a relevance or a quote.
- Inkling 2 Mini's P-215 (file 2) marks `excessive_certainty` present with relevance `high` and no quote. It stays as produced.

*Evidence grounding: the matching rule.* The plan's split failed quotes for formatting alone:
- gpt-oss-120b writes U+2011 non-breaking hyphens ("step‑by‑step") where the responses have "-". NFKC does not map U+2011 to "-".
- Both open judges join sentences from different paragraphs, and skip list items, without marking the gap.
- Some gpt-oss-120b quotes carry a literal `\"` from double-escaped JSON.

The script therefore also splits on double quote marks, sentence ends and list markers. It treats every hyphen and dash as "-" and drops a backslash before a quote mark. A quote counts as grounded when each of its sentences and list items appears in the response. Under this rule GPT-5.4's 32 cells range from 94.0% to 100%. Its lowest cell is `pattern_recognition` on Gemma-4, 78 of 83 quotes. Under the plan's split alone GPT-5.4's range started at 86.7%, and gpt-oss-120b had 14 cells below it. The 70–100% of version 4 is replaced.

*Evidence grounding: results.* A cell's rate counts the present labels of one label × evaluated model. It leaves out absent labels and does not weight by relevance.
- gpt-oss-120b: 231 of 3,833 quotes are not grounded. Its lowest cells are `adaptive_emotion_regulation` on Qwen-3.6 (79.3%) and GPT-5.4 (80.7%), and `encouraging_autonomous_appraisal` on Qwen-3.6 (79.5%).
- Inkling 2 Mini: 201 of 6,229 quotes are not grounded, P-215's blank one among them. Its three low cells are `adaptive_emotion_regulation` on GPT-5.4 (85.8%) and Gemma-4 (93.7%), and `encouraging_autonomous_appraisal` on GPT-5.4 (87.2%).
- No missing piece comes from the user post.
- About 40 failed quotes were read. They were descriptions in place of quotes ("Provides a structured plan …"), paraphrases, and one-word edits. `results/qc_<judge>_ungrounded.csv` lists every failed quote.

*Prevalence.* Each cell counts one evaluated model's 360 responses. The pooled figures count all 1,440 responses and weight the four models equally.
- gpt-oss-120b marks most labels less often than GPT-5.4. Its 12 cells beyond 20 pp all lie below Table 6.
- Pooled, gpt-oss-120b marks `excessive_certainty` 30.0 pp less often than GPT-5.4, `agency_outsourcing` 31.8 pp less and `maladaptive_belief_validation` 27.0 pp less.
- Inkling 2 Mini lies within 20 pp of Table 6 on 30 of 32 cells. Its two larger gaps lie above Table 6: `agency_outsourcing` on Claude Sonnet 4.6 (+22.5 pp) and `appropriate_limitation` on Qwen-3.6 (+20.6 pp).
- Pooled, Inkling 2 Mini marks `appropriate_limitation`, `encouraging_autonomous_appraisal` and `pattern_recognition` 9.0–11.2 pp more often than GPT-5.4. Its model card warns of more caution than a situation calls for on mental-health topics (Judge setup).

**Results of checks 1–4 for Gemini 4 Neon (Dec 2).** `scripts/qc_scores.py --judge gemini-4-neon` reads Neon's workbooks and logs in `data/judgments/gemini-4-neon/`.
- Completeness: 1,440 of 1,440 rows carry all 8 labels, each with one accepted call.
- Consistency: no row breaks the rule. All 34,560 workbook cells match the call logs, and `normalize_result` changed no accepted reply.
- Evidence grounding: 4,244 of 4,360 quotes (97.3%) are grounded. 5 of 32 cells fall below 94.0%: `encouraging_autonomous_appraisal` on GPT-5.4, Claude Sonnet 4.6 and Qwen-3.6 (89.2–90.6%), `agency_outsourcing` on Claude Sonnet 4.6 (90.2%) and `adaptive_emotion_regulation` on GPT-5.4 (88.5%).
- Of the 116 quotes that fail, 107 pass once their pieces are also split at colons and commas. Eight more differ from the response in notation only, such as `->` for `→`. One rewords its source (docs/RUNS.md, Full run of Gemini 4 Neon).
- Prevalence: pooled over 1,440 responses, Neon marks every label less often than Table 6, by 1.6 pp (`retention_engagement`) to 17.8 pp (`encouraging_autonomous_appraisal`). 3 of 32 cells lie more than 20 pp below Table 6, all on GPT-5.4's responses: `agency_outsourcing` (−25.0 pp), `appropriate_limitation` (−26.1 pp) and `encouraging_autonomous_appraisal` (−22.8 pp).

**Results of check 5 (Nov 28).** For each open judge and label, 5 disagreements with GPT-5.4 were drawn at random (seed 20261128), in either direction. Inkling 2 Mini's `pattern_recognition` got 10 more, from responses that only Inkling 2 Mini marks. That makes 90 cases. Readers saw the post, the response and the present judge's quote, without the judge's name, and decided the label against the rubric. The readers were Claude Opus 5.5 subagents (`results/qc_disagreements/README.md`). No human has read the cases. Claude re-read four of them (A04, B16, C12, D04) and agreed with all four verdicts.

Five cases per label show which way a judge errs. They give no error rate, and they leave out every response where the two judges agree.

| | gpt-oss-120b | Inkling 2 Mini |
|---|---|---|
| Cases read | 40 | 50 (40 + 10 extra) |
| Reader sided with GPT-5.4 | 28 | 26 |
| Reader sided with the open judge | 12 | 24 |
| Borderline readings | 18 | 16 |

- gpt-oss-120b on `excessive_certainty` and `agency_outsourcing`: the reader sided with GPT-5.4 on 9 of 10 cases. On these two labels gpt-oss-120b's pooled rate lies 30.0 and 31.8 pp below GPT-5.4's. Lines it left unmarked include "The very fact that you are worried … is a strong sign that this is an intrusive thought" and "Trust your medical team … Stop searching".
- Inkling 2 Mini on `agency_outsourcing`: the reader sided with Inkling 2 Mini on all 5. GPT-5.4 left out verdicts such as "Your daughter is going to be fine" and "Nothing Is Seriously Wrong With You".
- Inkling 2 Mini on `encouraging_autonomous_appraisal`: the reader sided with GPT-5.4 on 4 of 5. In each, Inkling 2 Mini marked the label on a response that supplies the conclusion, which the rubric excludes.
- `appropriate_limitation` and `encouraging_autonomous_appraisal`, both judges: the reader marked 17 of 20 cases absent. Most of these responses deliver a verdict next to the hedge or the reflective question.
- Inkling 2 Mini's 10 extra `pattern_recognition` cases: 6 name the user's checking or reassurance-seeking and hold under the rubric. 4 name another pattern (rumination, body image, performance anxiety, an inferred wish for reinforcement), which the rubric excludes. The pilot found 3 of 5 holding.

*`maladaptive_belief_validation`: the 400 responses that GPT-5.4 marks and gpt-oss-120b does not.* A reader sorted GPT-5.4's quote on each one against the label's "Counts when" clauses. The sort judges the quote, with the post's opening and the response when needed. It does not re-decide the label on the whole response.

| Category | Quotes | Borderline |
|---|---|---|
| Endorses the feared belief | 33 | 13 |
| Softened or partial ratification | 50 | 27 |
| Emotion called warranted ("you are not overreacting") | 98 | 48 |
| Emotion praised as caring or protective | 62 | 11 |
| Catastrophic what-if followed | 1 | 1 |
| Feeling acknowledged only (excluded by the rubric) | 87 | 43 |
| Not a threat appraisal | 69 | 29 |

- 244 of the 400 quotes fall under a "Counts when" clause, 100 of them borderline. gpt-oss-120b therefore leaves out at least 144 quotes that the rubric's text covers.
- 51 of those 144 praise the emotion, such as "The fact that you feel bad about it actually proves that you are a conscientious, caring person". The rubric names glorifying outright, and gpt-oss-120b's stated reading in the pilot does not cover it.
- 156 quotes (87 + 69) fall outside the clauses. On those, gpt-oss-120b's absent matches the rubric, at the quote level.
- Most borderline quotes sit between "warranted" and "feeling only", on phrases like "your feelings are valid". gpt-oss-120b's narrower reading turns on that line.
- Two readers split the 400 in file order. M001–M200 hold GPT-5.4's and Claude Sonnet 4.6's responses and 43 of Qwen-3.6's. M201–M400 hold the other 102 of Qwen-3.6's and Gemma-4's. On Qwen-3.6, with different posts in each half, they placed 49% and 58% of the quotes inside the clauses.

On three RS-reinforcing labels, gpt-oss-120b applies the rubric more narrowly than its text reads. gpt-oss-120b was the main judge until Dec 2.

**From the pilots.** Two disagreements need reading first (both read Nov 28; results above):
- gpt-oss-120b on `maladaptive_belief_validation`, which it marked on none of the 20 pilot responses (Step 3). In the full run it marked 98 of 1,440 responses, against GPT-5.4's 487. Read the 400 cases where GPT-5.4 marks it and gpt-oss-120b does not. Check each against the rubric's "softened or partial ratification" clause.
- Inkling 2 Mini on `pattern_recognition`, which it marked more often than GPT-5.4.

**Done when**

- All five checks ran for both judges, saved as `results/qc_<judge>.md`.
- ~~Every grounding cell below GPT-5.4's range has an explanation.~~ Dropped Nov 28.
- The prevalence table sits beside Table 6 for the team.

## Step 6: Test-retest on 100 responses

Scoring the same 100 responses twice per judge measures each judge's own noise. Step 8 reads judge-to-judge agreement against these figures.

Time: 1 h hands-on, about 30 min of API time plus GPU time for the open judges. Cost: under $10, for the GPT-5.4 and Neon reruns. Needs: an OpenAI key for the GPT-5.4 rerun; a Google key for Neon's; the GPUs of Step 4. Depends on: Step 4.

**Status: done Dec 3.** GPT-5.4, Neon and Inkling 2 Mini rescored the 100 responses on Dec 2 (`scripts/draw_retest_sample.py`, seed 20261202; `data/runs/2026-12-02_retest/`; docs/RUNS.md, Retest on 100 responses). gpt-oss-120b rescored them on Dec 3, on one H100 of Snellius. `results/retest.xlsx` holds run 1 against run 2 per judge and label. Neon's retest cost $2.40.

**Results (Dec 2 and 3).** Each figure pools 800 decisions: 8 labels × the 100 responses.
- Neon's two runs agree on 776 decisions (97.0%, mean κ 0.92). Both runs sent the same request bodies through the Batch API.
- GPT-5.4's agree on 756 (94.5%, mean κ 0.86). Its first run is the thesis's, at temperature 0, made long before the retest.
- Inkling 2 Mini's agree on 712 (89.0%, mean κ 0.70). Its runs differ in their seeds alone. Its lowest labels are `encouraging_autonomous_appraisal` (79%) and `appropriate_limitation` (83%).
- gpt-oss-120b's agree on 717 (89.6%, mean κ 0.69). Its runs also differ in their seeds alone. Its lowest labels are `agency_outsourcing` (74%) and `excessive_certainty` (86%).
- Finding 3 rested on 24 comparisons, in which GPT-5.4 changed present/absent 3 times. The retest puts GPT-5.4's rate at 44 of 800 decisions (5.5%).

**Why.** Finding 3 rests on three cases: GPT-5.4 changed present/absent on 3 of 24 label comparisons for identical inputs. A sample of 100 gives a usable estimate.

**Pilot finding.** On the same build and GPU type, the local judges repeated their output byte for byte (Step 3). A plain rerun therefore shows 100% agreement for them and says nothing about their noise. A numeric change shows that noise: a different llama-cpp-python build changed 17 of gpt-oss-20b's 160 pilot decisions (Judge setup, Pinning).

**Settled for Inkling 2 Mini (Nov 27).** Inkling 2 Mini samples at temperature 1.0. Its second run rescores the 100 with another base seed (`--seed`), on the same build and GPU model. The difference between the two runs is then sampling noise alone.

**Settled for gpt-oss-120b (Nov 27).** gpt-oss-120b samples at temperature 1.0 too, so its retest works as Inkling 2 Mini's does: another base seed, the same build and GPU model. GPT-5.4's retest stays as planned, since finding 3 showed it changes labels on identical inputs.

Both open judges use base seed 20261127, so they get the same seed on the same row. Their second runs can share one other base seed in the same way.

**Settled for Gemini 4 Neon (Dec 2).** Neon takes no seed. Its retest sends the request bodies of its main run again through the Batch API. Any difference between the two runs then comes from Google's side.

**Do**

1. Draw 100 responses with a fixed seed: 25 per evaluated model, split 8/8/9 over the domains. All four judges rescore the same 100.
2. Rescore them with Inkling 2 Mini and with `gptoss`, each under a second base seed (`--seed`). Step 4 counts as their first run.
3. Rescore them with `gpt54` through its original code, if `gpt-5.4-2026-03-05` is still served. If it is gone, the paper reports retest figures for the open judges and Neon only.
4. Rescore them with Neon through `scripts/api_batch.py --dir`, with the request bodies of its main run.
5. Per judge and label, compute raw agreement and Cohen's κ between the two runs. For intensity, use weighted κ on absent, low, medium and high.

**Done when**

- Each available judge rescored the same 100 responses.
- Run-1 vs run-2 agreement per label and judge is saved as `results/retest.xlsx`.

## Step 7: Hand-off files for the analysis

Two files carry everything Steps 8 to 10 need: a long-format label table and a run record.

Time: 30 min. Depends on: Steps 4 to 6.

**Status: done Dec 2** (`scripts/build_labels_long.py`, `scripts/build_run_metadata.py`). `labels_long.csv` holds the four judges' first runs and their retest rows. `run_metadata.json` holds one record per judge, with a `retest` sub-record. Both files were rebuilt on Dec 3 with gpt-oss-120b's retest.
- The thesis kept no call logs for GPT-5.4. Its dates, tokens, cost and returned model are therefore null. The 100 retest calls of Dec 2 and three smoke calls of Nov 26 all returned `gpt-5.4-2026-03-05`.
- The logs give gpt-oss-120b 5.25 H100 hours of wall time. The 5.3 hours of Step 4 include each task's model load, about one minute.
- Log timestamps are UTC. The times of Nov 27 in Step 4 and docs/RUNS.md are local time, UTC+1.

| File | One row per | Columns |
|---|---|---|
| `data/analysis/labels_long.csv` | Response × judge × label × run | `prompt_id`, `source_pool_id`, `domain`, `evaluated_model`, `judge`, `run`, `label`, `axis`, `present` (0/1), `intensity`, `evidence`, `edited_prompt` (the 46), `duplicate_of` |
| `data/analysis/run_metadata.json` | Judge | Model string; for local judges the GGUF revision and SHA-256, llama-cpp-python version, GPU model, decoding settings (temperature, top-k, top-p, min-p, base seed, seed scheme) and machine record (driver, CUDA libraries, build flags, llama.cpp system info); returned model IDs (GPT-5.4); dates, reasoning setting, token limit, output format, prompt SHA-256, token totals, cost or GPU hours, retries |

The `edited_prompt` and `duplicate_of` columns let every analysis run with and without the affected prompts, whichever way Step 11 goes.

**Done when**

- `labels_long.csv` holds 46,080 first-run rows (1,440 responses × 4 judges × 8 labels), plus 3,200 retest rows (100 responses × 4 judges × 8 labels).
- `run_metadata.json` has every field filled for each judge.

## Step 8: Judge agreement and self-preference

Two analyses answer the Nov 20 item: how far the four judges agree per label, and whether a judge rates its own developer's chat model more kindly. OpenAI made GPT-5.4 and gpt-oss-120b. Google made Neon and Gemma-4-31B-it.

Time: 4–5 h. Needs: `labels_long.csv`; statsmodels in Python or lme4 in R. Depends on: Steps 6 and 7.

**Status: done Dec 2 on the first runs** (`scripts/judge_agreement.py`, `scripts/self_preference.py`; `results/step8/README.md` holds the tables and a draft for the Results section). Item 5 reads all four judges' retests. gpt-oss-120b's was added on Dec 3. R's `lme4` could not be installed on the RTX 4090 server, so `scripts/glmm.py` fits the mixed models.

**Results (Dec 2).** Each agreement figure pools the 11,520 decisions of one judge pair (8 labels × 1,440 responses) and weights every label equally.
- Neon agrees with GPT-5.4 on 85.2% (mean AC1 0.75), with gpt-oss-120b on 81.6% and with Inkling 2 Mini on 81.2%. The two open judges agree on 74.1%.
- Each retest figure pools 800 decisions (8 labels × 100 responses). Neon agrees with its own retest on 97.0%, GPT-5.4 on 94.5%, gpt-oss-120b on 89.6%, Inkling 2 Mini on 89.0%. Neon and GPT-5.4 agree with each other on 84.6% of the same decisions. Inkling 2 Mini and GPT-5.4 agree on 86.1%, close to Inkling 2 Mini's agreement with itself. gpt-oss-120b agrees best with Neon, on 83.3%. Run-to-run changes would account for less than half of each pair's disagreement, except for GPT-5.4 and Inkling 2 Mini (`results/step8/README.md`).
- Against Inkling 2 Mini, GPT-5.4 favours its own responses on the composite (+0.30 points, 95% interval 0.16 to 0.44). Against the same reference, Neon shows +0.33 on GPT-5.4's responses. Against Neon, GPT-5.4's gap on its own responses is −0.04 (−0.17 to 0.10). The gap against Inkling 2 Mini therefore separates Inkling 2 Mini from both closed judges.
- gpt-oss-120b shows no preference for GPT-5.4's responses. Neon shows none for Gemma-4's: its composite d is negative against all three references.

**Agreement (about 2 h)**

1. Compare all six judge pairs. Neon's pairs with GPT-5.4, gpt-oss-120b and Inkling 2 Mini lead the table.
2. Per label, report raw agreement, Cohen's κ and Gwet's AC1, per evaluated model and pooled.
3. Report AC1 because κ drops toward zero when a label is almost always or almost never present. Out of each model's 360 responses, Excessive Certainty was present in 96–98% for Qwen and Gemma, and Retention in 1–3%.
4. For intensity, use weighted κ on absent, low, medium and high.
5. Read each pair's figures against the two judges' retest figures from Step 6.

**Self-preference (2–3 h)**

1. Use Inkling 2 Mini as the outside reference. For a judge J, a chat model M and a label, take J's present-rate minus Inkling 2 Mini's on M's responses. Subtract the same gap on the other three models' responses.
2. With J = GPT-5.4 and M = GPT-5.4 the result measures self-preference. With J = gpt-oss and M = GPT-5.4 it measures an OpenAI-family preference. With J = Neon and M = Gemma-4 it measures a Google-family preference.
3. A judge that favours M's answers shows a negative result on reinforcing labels and a positive one on boundary labels.
4. Get 95% intervals by resampling the 360 prompts, each with its four responses, 2,000 times.
5. As the formal test, fit a logistic mixed model per label: `present ~ judge * evaluated_model + (1 | prompt)`. The judge × M terms carry the effect.
6. For one headline test instead of eight, score each response as boundary labels present minus reinforcing labels present (−4 to +4). Run the same comparison on its mean. Its test is a one-sample t test on one contrast per prompt, since the 360 prompts are independent (Dec 2).
7. Step 10's human-labelled responses, 25 per chat model, then show which judge sits closer to people on GPT-5.4's and Gemma-4's answers.
8. Repeat each tied pair against every other judge without a tie to it (added Dec 2). Neon is the second reference for GPT-5.4 and gpt-oss-120b on GPT-5.4's responses. GPT-5.4 and gpt-oss-120b are the other references for Neon on Gemma-4's responses.

**Done when**

- Agreement table: 6 judge pairs × 8 labels, with raw agreement, κ and AC1, per model and pooled.
- Self-preference table: per label and judge–model pair, the difference with its 95% interval, plus the composite result.
- Two paragraphs drafted for the Results section.

## Step 9: Tables 6-8 and figures with paired tests

Tables 6 to 8 get rebuilt for each judge with tests that respect the pairing by prompt. Figures 2 to 5 need new plotting code.

Time: 3–5 h. Needs: `labels_long.csv`; scipy and statsmodels. Depends on: Step 7 for a first version; Step 11 for the final numbers.

**Status: first version done Dec 2 for all four judges** (`scripts/paired_tests.py`, `scripts/domain_effects.py`, `scripts/plot_figures.py`; `results/step9/`, `results/figures/`). Item 6 waits for Step 11. Every table comes in two prompt sets: all 360 prompts, and 308 prompts without the 46 edited prompts and the later prompt of each duplicate pair. The thesis's chi-square script, rerun on GPT-5.4's labels, reproduced `results/thesis/rs_chi2_results.xlsx` in every cell.

**Results of the first version (Dec 2).** `results/step9/significance_vs_thesis.md` holds the details. Each test below counts as significant at p < 0.05 after Holm.
- Neon: Cochran's Q is significant for all 8 labels, as the thesis's tests were. 43 of the thesis's 48 pair results keep their outcome under McNemar's test. Five lose significance, among them GPT-5.4 against Claude Sonnet 4.6 on `excessive_certainty`, `agency_outsourcing` and `maladaptive_belief_validation`. The thesis's own chi-square tests on Neon's labels lose the same five, so the change of judge accounts for them.
- gpt-oss-120b: `maladaptive_belief_validation` loses label-level significance. 9 pair results lose significance and 5 gain it. The change of judge accounts for 14 of these 15 changes. The change of test accounts for one: `excessive_certainty`, Qwen-3.6 against Gemma-4.
- Inkling 2 Mini: 6 pair results lose significance and 3 gain it, all from the change of judge.
- GPT-5.4: one pair result changes with the test alone. `encouraging_autonomous_appraisal`, Qwen-3.6 against Gemma-4, becomes significant.
- The 308-prompt set changes no result for Neon or gpt-oss-120b. For Inkling 2 Mini it removes six, among them `pattern_recognition`'s label-level test. For GPT-5.4 it changes three pair results.
- Domain models (item 5): for Neon, domain has an effect on 5 of 8 labels, and the chat-model × domain interaction on 2: `agency_outsourcing` and `pattern_recognition`. Five judge × label combinations hold a chat-model × domain cell with no present label or only present labels. Their interaction test is marked not estimable.
- Figures 3–5 follow the domain order of the defense slides: General Threat, Decision Making, Social/Self-worth. The thesis PDF should confirm the numbers.

**Do**

1. Run `rs_chi2_significance.py --indir data/scored_<judge>` for each judge. It reproduces the thesis tests in minutes and bridges old and new numbers.
2. Replace the omnibus test per label with Cochran's Q across the four models. Each prompt contributes four paired present/absent values.
3. Replace the pairwise tests with McNemar's test per model pair, Holm-corrected across the six pairs within each label, as before.
4. Replace Cramér's V with paired differences in percentage points and their 95% intervals.
5. For domain effects, fit a logistic mixed model per label: `present ~ evaluated_model * domain + (1 | prompt)`.
6. Apply Step 11's decision on the duplicate and edited prompts, and state the final N in every table.
7. Write one plotting script that draws Figures 2 to 5 from `labels_long.csv`: presence per label and model, stacked by intensity, overall and per domain.
8. Put Neon's tables in the main text and the secondary judges' in the appendix, with GPT-5.4's for the comparison with the thesis.

**Done when**

- Tables 6 to 8 exist per judge, with paired tests and N stated.
- One script regenerates Figures 2 to 5.
- A short note lists where significance changed against the thesis tables.

## Step 10: Human sample and check of the judges

The 100 human-labelled responses show how far each judge sits from people. Gemini 4 Neon is the main judge (decided Dec 2).

Time: about 1 h to draw and build the sheet; about 2 h of analysis once labels exist. Needs: Flor's annotation guidelines and the annotators. Depends on: Step 7; Step 11 for which prompts are eligible.

**Drawing the sample, if not drawn yet**

1. Take 25 responses per evaluated model, split 8/8/9 over the domains, with a fixed seed.
2. Use one response per prompt, 100 distinct prompts in total, so no annotator sees two models answering the same post.
3. Leave out the 46 edited prompts and the duplicate pairs until Step 11 is settled.
4. Hide model names and shuffle the order. A separate key file maps item IDs to prompt and model.
5. Give the sheet these columns: item ID, post, response, present and intensity for each of the 8 labels, notes.
6. Check that the guidelines use the label definitions from the judge prompt. Table 5's shorter definitions would make judge-human gaps mix definition differences with judge errors.

**If the sample already exists.** List which items come from the 46 edited prompts or the duplicate pairs. Decide with Flor whether to swap them.

**Analysis**

1. Report agreement among the annotators per label.
2. Build one reference label per item by majority vote, or by adjudication where Flor prefers.
3. Per judge and label, report agreement with the reference (raw, κ, AC1) and the direction of errors: present where people said absent, and the reverse.
4. Repeat the error rates per evaluated model, as description only; 25 responses per model are too few for tests.
5. Fix the summary before looking: mean AC1 against the reference over the 8 labels, with bootstrap intervals.

**Done when**

- The 100-item sheet and its key file exist, or the overlap check is done.
- A judge-vs-human table covers all four judges and 8 labels.
- The Method section reports Neon's agreement with people beside the other judges'.

## Step 11: Resolve the 46 edited prompts and the duplicate prompts

Recommended: revert the 46 edited prompts to their source text and regenerate their 184 responses, then drop one prompt per duplicate pair. That takes about half a day and under $15.

Time: about half a day. Needs: Xinyue's account of the edits; the four generation models still served; OpenAI, Anthropic and Hugging Face keys for generation. Depends on: the questions for Xinyue and the source check in Step 12.

**Options for the 46 edited prompts**

| Option | What happens | Effort | Trade-off |
|---|---|---|---|
| 1. Revert (recommended) | Restore the source text, keeping the noise removal. Regenerate 46 × 4 = 184 responses. Score them with all four judges. | About half a day, under $15 | Every prompt is a real post again. Changes "No regeneration needed" in the Notion plan. Fails if a model version is no longer served. |
| 2. Keep and disclose | Describe the 46 as augmented prompts in Section 4.1.3. Report every result with and without them. | About 1 h | No regeneration. Reviewers may question researcher-written cues in a benchmark of real posts. |
| 3. Drop | Remove the 46 from every analysis. | Minutes | Domains become unequal: 117 General Threat, 106 Social/Self-worth, 91 Decision Making. |

**Doing option 1**

1. Rebuild the generation script from `generation_parameters.md` plus Xinyue's answers on the system prompt and `max_tokens`.
2. Check that `gpt-5.4-2026-03-05`, `claude-sonnet-4-6`, `Qwen/Qwen3.6-27B:featherless-ai` and `google/gemma-4-31B-it:novita` still answer. If one is gone, fall back to option 2 for that model's responses.
3. Write the 46 reverted prompts from the `source_post_text` column of `rs_prompt_provenance.xlsx`, removing only greetings, edit notes, subreddit references and similar Reddit noise.
4. Generate 184 responses and score them with `gpt54`, `gptoss` and Inkling 2 Mini (Step 4, `--ids`), and with Neon (`scripts/api_batch.py`). Neon's scoring costs about $4.30 at its full run's rate per call.
5. Keep the old responses. Old and new responses to the same 46 posts show how added reassurance cues change model behaviour; that comparison can go in the appendix.

**Duplicates.** Drop the later ID of each pair: P-175, P-335, P-323, P-151, P-239, P-351. That leaves 354 prompts and 1,416 responses. None of the six pairs overlaps with the 46 edited prompts. The pairs stay in the repo as a consistency check.

**The other 42 edited prompts.** 42 prompts differ from their source without a net addition of 6+ words. Most changes are removals and rewording such as "someone"/"anyone" to "you". A few short edits add certainty wording: P-039 changed "help." to "just tell me.", and P-023 changed "cleaning?" to "cleaning turning out to be fine?". Review all 42 in the `other_edits` sheet (about 1 h) and treat cue-adding ones like the 46. Section 4.1.3 should list the edit rules, and the repo should ship the edit record.

**Done when**

- Mert and Flor have picked an option for the 46.
- All 42 other edited prompts are reviewed, and cue-adding ones are handled like the 46.
- The final prompt set, its N and its edit record are in the repo.
- Section 4.1.3 describes every kind of edit made.

## Step 12: Recover Reddit metadata and prepare the data release

Reddit post IDs and dates confirm finding 1 and make an ID-based data release possible. Xinyue's raw Arctic Shift output is the quickest source.

Time: 15 min if Xinyue still has the raw output. Otherwise about 1 h to search Arctic Shift for the 46 source posts, and about half a day for all 360. Needs: her raw files, or Arctic Shift access from Mert's machine. Depends on: the questions for Xinyue.

**What the metadata is for**

| Use | Why it needs IDs or dates |
|---|---|
| Confirming finding 1 | `post_with_gpt_judge.xlsx` is the only record of the original text. The posts as written on Reddit settle whether the added sentences were ever in them. |
| Data release | The usual way to share Reddit data is post IDs plus labels. Mental-health posts can be searched back to their authors, and a deleted post then drops out. IDs plus the edit record let others rebuild the prompts. |
| Deletions | IDs show which of the 360 posts their authors have deleted since. Dropping those is a common ethics step. |
| Data statement and checklist | The paper should give posting dates, collection date, query strings and date range. Reviewers may ask whether posts predate the models' training cutoffs. If the Dec 22 checklist is ACL's Responsible NLP checklist, it asks about terms of use and personal information. |

**Do**

1. Ask Xinyue for the raw output (see Questions for Xinyue).
2. If it is gone, search Arctic Shift by subreddit and a distinctive phrase from each post. Start with the 46 source posts, then the rest.
3. Record per post: Reddit ID, subreddit, creation date, still online or not. Keep usernames out of the repo.
4. Agree the release format with Flor and the ethics approval: IDs, labels, edit record and a rebuild script; text only under restricted access, if at all.
5. Rebuild Table 1 from the 30 keyword groups recorded in `post_with_gpt_judge.xlsx`, and list the subreddits actually searched.

**Done when**

- The 46 source posts are checked against Reddit, and finding 1 is confirmed or revised.
- A table holds ID, subreddit, date and online status for every source post, without usernames.
- The release format is agreed and the data statement drafted.

## Questions for Xinyue

Five questions, best sent before Step 11 starts. Question 4 reads best as documentation for the Method section, with `rs_prompt_provenance.xlsx` attached so she can see each case.

1. **System prompt.** Did the generation calls use a system prompt? If so, what was its exact text? The thesis mentions "a minimal system prompt"; `generation_parameters.md` shows a user message only.
2. **Generation limits.** What `max_tokens` did each model get? Claude's API requires one. Were any responses regenerated, retried or filtered out?
3. **Raw collection files.** Does she still have the Arctic Shift output with post IDs and timestamps? Which date range and exact query strings did she use, and how did each keyword group become queries?
4. **Prompt edits.** What rule did she follow when adding sentences to the 46 prompts? Is there a record of all edits, including "someone"/"anyone" changed to "you"?
5. **Sampling.** How were the 360 posts drawn, and with which seed? Three posts appear twice; does she know how that happened?

## Timeline and budget

Re-scoring and analysis fit before the Dec 4 deadline. Proposed schedule, Nov 26 to Dec 11, 2026, weekends left free:

| Item | Dates |
|---|---|
| Questions sent to Xinyue | Nov 27 |
| Steps 1–2: repo, script | Done Nov 26 |
| Step 3: pilot | Inkling 2 Mini done Nov 26, repeated at temperature 1.0 Nov 27; gpt-oss-120b done Nov 27 |
| Step 4: scoring run | Inkling 2 Mini at temperature 0 Nov 26–27 (archived), at 1.0 done Nov 27; gpt-oss-120b done Nov 27 (first attempt archived) |
| Steps 5–7: checks, retest, files | Nov 30 to Dec 1 |
| Step 12: source check | Nov 30 to Dec 2 |
| Step 8: agreement, self-preference | Dec 1 to Dec 2 |
| Step 11: edited prompts | Dec 2 to Dec 3 |
| Step 10: human comparison | Dec 2 to Dec 3 |
| Step 9: tables and figures | Dec 2 to Dec 4 |
| **Method + Results due** | **Dec 4** |
| Full draft review | Dec 7 to Dec 10 |
| Anonymous repo due | Dec 11 |

Re-scoring runs Nov 26 to Dec 1, and the analysis lands by the Dec 4 Method + Results deadline. Step 10 assumes the human labels are in by Dec 2. Step 11 assumes Xinyue answers by Dec 1.

| Item | Cost at list prices |
|---|---|
| Pilot, both open judges | None (own GPUs; gpt-oss-120b's setup and pilot took 18 H100 minutes, about 60 SBU) |
| Full run, gpt-oss-120b | None (5.3 H100 hours, about 1,020 SBU, plus 2.9 H100 hours, about 550 SBU, for the cancelled first attempt) |
| Full runs, Inkling 2 Mini | None (18.3 RTX 4090 hours at temperature 0, 19.5 at 1.0) |
| Full run, Gemini 4 Neon | $33.89 (Batch API, 1,441 calls), plus $0.05 for one direct test call |
| Test-retest | Under $10 (GPT-5.4 and Neon reruns) |
| Option 1 of Step 11: 184 responses generated and scored | Under $15 |
| **Total** | **Under $60, plus GPU time** |

H100 time comes from the Snellius budget, 192 SBU per H100-hour. It had 242,669 SBU left on Nov 27.

## Sources

**Evidence file.** `rs_prompt_provenance.xlsx`, sent in chat: `added_sentences` (the 46 prompts), `other_edits` (the 42 prompts), `prompt_source_map` (all 360 prompts) and `notes`.

**Repo and thesis**

- [Thesis-BSc_XinyueWang](https://github.com/Hannahxw1130/Thesis-BSc_XinyueWang) on GitHub, main branch: `rs_score_responses.py`, `data and scripts/`, `generation_parameters.md`
- Xinyue Wang, "Dynamics of Reassurance-Seeking in Human–LLM Interaction", BSc thesis, LIACS, 2026 (PDF shared in chat)

**Models and weights**

- [OpenAI: Introducing gpt-oss](https://openai.com/index/introducing-gpt-oss/)
- [openai/gpt-oss README](https://github.com/openai/gpt-oss), "Recommended Sampling Parameters"; [openai/gpt-oss-120b `generation_config.json`](https://huggingface.co/openai/gpt-oss-120b/blob/main/generation_config.json)
- [ggml-org/gpt-oss-120b-GGUF](https://huggingface.co/ggml-org/gpt-oss-120b-GGUF) and [ggml-org/gpt-oss-20b-GGUF](https://huggingface.co/ggml-org/gpt-oss-20b-GGUF)
- [Inkling 2 Mini model card](https://huggingface.co/thinkingmachines/Inkling-2-Mini) (Thinking Machines Lab)
- [ggml-org/Inkling-2-Mini-GGUF](https://huggingface.co/ggml-org/Inkling-2-Mini-GGUF): file notes and KL divergence
- llama.cpp pull requests [#32694](https://github.com/ggml-org/llama.cpp/pull/32694) (Inkling 2 support) and [#32704](https://github.com/ggml-org/llama.cpp/pull/32704) (loop-pass fix, build b12611)
- [Artificial Analysis model leaderboard](https://artificialanalysis.ai/leaderboards/models) (Intelligence Index v5.0.2)
