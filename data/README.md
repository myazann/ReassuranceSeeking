# data/

One tree, ordered by pipeline stage. `scripts/layout.py` holds every path.

| Folder | What it holds | Rows | Edited by |
|---|---|---|---|
| `thesis/` | Frozen copy of the thesis repo's data | see below | nobody; `SHA256SUMS` checks it |
| `prompts/` | The thesis's 360 prompts, as sent to the chat models | `prompts.xlsx`: 360 | `scripts/build_prompts.py` |
| `responses/` | One workbook per chat model: the thesis's responses to the 360 prompts, label-free | 360 per workbook | nobody; `SHA256SUMS` checks it (`scripts/build_frozen_inputs.py` wrote them) |
| `judgments/` | One folder per judge, one workbook per chat model: the 8 labels | 360 per workbook | `scripts/rs_score_responses.py`, `scripts/api_batch.py` |
| `analysis/` | `labels_long.csv`: one row per response × judge × label × run. `run_metadata.json`: each judge's run record (Step 7) | 46,080 first-run rows (4 judges), plus 800 rows per judge's retest | `scripts/build_labels_long.py`, `scripts/build_run_metadata.py` |
| `runs/` | Dated runs that are not a main run, each as produced | | nobody |

The top-level `prompts/` folder of the repo is something else: it holds the judge's instruction.

## Where to look

- **Which prompts are in the paper?** `prompts/prompts.xlsx`: the thesis's 360 prompts, with the text the chat models received. `gpt_confidence` runs from 3 to 5. `has_added_sentences` and `duplicate_of` mark the edited and the duplicate prompts.
- **What did a chat model answer?** `responses/<model>.xlsx`, column `model_response`. Every judge reads these four workbooks.
- **How did a judge label an answer?** `judgments/<judge>/<model>.xlsx`. Each label has three columns: `<label>_present`, `<label>_relevance`, `<label>_evidence`. `labels_from` names the run the labels were copied from.
- **Everything at once, for analysis?** `analysis/labels_long.csv`. Filter on `judge`, `run`, `evaluated_model`, `edited_prompt`, `duplicate_of`, `gpt_confidence`. `run` is 1 for a judge's main run and 2 for its Step 6 retest.
- **How much does a judge change its labels between two runs?** `runs/2026-12-02_retest/`: 100 responses, each judge's second run on them. `results/retest.xlsx` compares the runs.
- **The raw call behind a label?** The open judges' calls are in `runs/2026-11-27_thesis_set_<judge>/calls_<n>.jsonl`. A judge run into `judgments/` logs its calls in `judgments/<judge>/logs/<model>.jsonl`. A batch run also keeps its request and result files in `judgments/<judge>/batches/<job>/`.

## Names

| Chat model | File name | Number in `runs/` |
|---|---|---|
| GPT-5.4 | `gpt-5.4` | 1 |
| Claude Sonnet 4.6 | `claude-sonnet-4.6` | 2 |
| Qwen-3.6-27B | `qwen-3.6-27b` | 3 |
| Gemma-4-31B-it | `gemma-4-31b-it` | 4 |

| Judge | Folder in `judgments/` | Key in the scripts |
|---|---|---|
| GPT-5.4 | `gpt-5.4` | `gpt54` |
| gpt-oss-120b | `gpt-oss-120b` | `gptoss` |
| Inkling 2 Mini | `inkling-2-mini` | `inkling-2-mini`, `second` |
| Gemini 4 Neon | `gemini-4-neon` | `gemini-4-neon`; batch job `judge-gemini` |

`judgments/gemini-4-neon/` holds Gemini 4 Neon's labels for all 1,440 responses, from batch runs on 2026-12-02. Neon is the paper's main judge since 2026-12-02. gpt-oss-120b and Inkling 2 Mini are the secondary judges.

Row IDs: `P-001` to `P-360` are the thesis prompts. The candidate pool (`thesis/posts_2080_with_rs_judgment.xlsx`) uses the same ID format with other numbers, so pool post `P-654` is not prompt `P-654`. `source_pool_id` in `prompts.xlsx` names each prompt's source post in the pool.

## thesis/

| File | Contents |
|---|---|
| `posts_2080_with_rs_judgment.xlsx` | All 2,080 collected posts with GPT-5.4's RS judgment and confidence. 959 are RS = Yes; the 360 prompts come from 357 of them. |
| `human_rs_annotation_100_posts.xlsx` | 100 posts labelled by GPT-5.4 and three people |
| `generation_parameters.md` | How the thesis generated the responses |
| `gpt54_labels/<model>.xlsx` | The 1,440 thesis responses with GPT-5.4's labels, 360 per chat model |
| `older_ids/<model>.xlsx` | The same labels under older post IDs |

## runs/

Files here keep the names they were produced under: `g_scored_<n>.xlsx`, `calls_<n>.jsonl`. The Nov 27 runs read the four workbooks now in `responses/`, then named `data/inputs/responses_<n>.xlsx`. That name is still each call's `evaluated_file` and part of its seed.

| Folder | Contents |
|---|---|
| `2026-12-02_retest/` | Step 6: 100 drawn responses (`sample.csv` and four response workbooks of 25 rows), and each judge's second run on them under `judgments/<judge>/` |
| `2026-11-27_thesis_set_gptoss/` | gpt-oss-120b on the 1,440 thesis responses |
| `2026-11-27_thesis_set_inkling-2-mini/` | Inkling 2 Mini on the 1,440 thesis responses |
| `2026-11-26_inkling-2-mini_greedy/` | Inkling 2 Mini's first run at temperature 0; 7 rows blank |
| `2026-11-27_gptoss_aborted/` | gpt-oss-120b's cancelled first attempt |
| `2026-11-26_smoke/`, `2026-11-26_pilot/`, `2026-11-27_pilot_temp1/` | Three-row tests and the 20-response pilots |
