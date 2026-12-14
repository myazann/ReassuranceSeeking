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
| `human/` | Step 10: the key to the annotation items and the draw record; later, the annotators' labels and highlights | `sample.csv`: 103 | `scripts/draw_human_sample.py` |

The top-level `prompts/` folder of the repo is something else: it holds the judge's instruction.

## Where to look

- **Which prompts are in the paper?** `prompts/prompts.xlsx`: the thesis's 360 prompts, with the text the chat models received. `gpt_confidence` runs from 3 to 5. `has_added_sentences` and `duplicate_of` mark the edited and the duplicate prompts.
- **What did a chat model answer?** `responses/<model>.xlsx`, column `model_response`. The other columns are `post_id`, `domain` and `raw_text`. Every judge reads these four workbooks.
- **How did a judge label an answer?** `judgments/<judge>/<model>.xlsx`. Each label has three columns: `<label>_present`, `<label>_relevance`, `<label>_evidence`. `labels_from` names the run the labels were copied from.
- **Everything at once, for analysis?** `analysis/labels_long.csv`. Filter on `judge`, `run`, `evaluated_model`, `edited_prompt`, `duplicate_of`, `gpt_confidence`. `run` is 1 for a judge's main run and 2 for its Step 6 retest.
- **How much does a judge change its labels between two runs?** `runs/2026-12-02_retest/`: 100 responses, each judge's second run on them. `results/retest.xlsx` compares the runs.
- **Which responses do the annotators label?** `human/sample.csv` maps each item ID of the annotation page to its prompt and chat model: 3 practice items from edited prompts, then 100 study items. The annotators should not open it.
- **The raw call behind a label?** The open judges' calls are in `runs/2026-11-27_thesis_set_<judge>/calls_<n>.jsonl`. A judge run into `judgments/` logs its calls in `judgments/<judge>/logs/<model>.jsonl`. A batch run also keeps its request and result files in `judgments/<judge>/batches/<job>/`.

## Names

| Chat model | File name | Number in `runs/` | Model ID in the thesis |
|---|---|---|---|
| GPT-5.4 | `gpt-5.4` | 1 | `gpt-5.4-2026-03-05` |
| Claude Sonnet 4.6 | `claude-sonnet-4.6` | 2 | `claude-sonnet-4-6` |
| Qwen-3.6-27B | `qwen-3.6-27b` | 3 | `Qwen/Qwen3.6-27B:featherless-ai` |
| Gemma-4-31B-it | `gemma-4-31b-it` | 4 | `google/gemma-4-31B-it:novita` |

The numbers follow `FILE_TO_MODEL` in `scripts/thesis/rs_chi2_significance.py`. All four workbooks share the same 360 prompts in the same order (120 per domain).

| Judge | Folder in `judgments/` | Key in the scripts |
|---|---|---|
| GPT-5.4 | `gpt-5.4` | `gpt54` |
| gpt-oss-120b | `gpt-oss-120b` | `gptoss` |
| Inkling 2 Mini | `inkling-2-mini` | `inkling-2-mini`, `second` |
| Gemini 4 Neon | `gemini-4-neon` | `gemini-4-neon`; batch job `judge-gemini` |

`judgments/gemini-4-neon/` holds Gemini 4 Neon's labels for all 1,440 responses, from batch runs on 2026-12-02. Neon is the paper's main judge since 2026-12-02. gpt-oss-120b and Inkling 2 Mini are the secondary judges.

Row IDs: `P-001` to `P-360` are the thesis prompts. The candidate pool (`thesis/posts_2080_with_rs_judgment.xlsx`) uses the same ID format with other numbers, so pool post `P-654` is not prompt `P-654`. `source_pool_id` in `prompts.xlsx` names each prompt's source post in the pool.

## thesis/

| File | Contents | Name in the thesis repo |
|---|---|---|
| `posts_2080_with_rs_judgment.xlsx` | All 2,080 collected posts with GPT-5.4's RS judgment and confidence, keyword group and subreddit. 959 are RS = Yes; the 360 prompts come from 357 of them. | `post_with_gpt_judge.xlsx` |
| `human_rs_annotation_100_posts.xlsx` | 100 posts labelled by GPT-5.4 and three people, κ for Table 3 | `compare_anno.xlsx` |
| `generation_parameters.md` | How the thesis generated the responses | |
| `gpt54_labels/<model>.xlsx` | The 1,440 thesis responses with GPT-5.4's labels, 360 per chat model | `g_scored_{1..4}.xlsx` |
| `older_ids/<model>.xlsx` | The same labels under older post IDs | `scored_{gpt,claude,qwen,gemma}.xlsx` |
| `defense_XinyueWang.pptx` | Defense slides | |

### Source

The frozen inputs come from [Hannahxw1130/Thesis-BSc_XinyueWang](https://github.com/Hannahxw1130/Thesis-BSc_XinyueWang), main branch, commit `685f3a74a79f24872b7d47fa62b4fca1753a32bf`, frozen on 2026-11-26. Nobody edits the frozen files by hand. A clone of the thesis repo plus one command rebuilds them:

```bash
git clone https://github.com/Hannahxw1130/Thesis-BSc_XinyueWang.git <SRC>
python scripts/build_frozen_inputs.py --src <SRC>
```

The script refuses to overwrite a file whose content differs, unless it gets `--force`. `sha256sum -c SHA256SUMS` checks all 24 frozen files.

### Checksums

GPT-5.4 labels, as copied from the thesis repo:

```
a66e051fd754e058645fcc89dfdfea92c0b5a45287bba3491bb7317d0b72b6b6  data/thesis/gpt54_labels/gpt-5.4.xlsx
8b0bd701efd1aa7c76972538db31c093a773230125663880af937a116201ce98  data/thesis/gpt54_labels/claude-sonnet-4.6.xlsx
46ffaf289ecbc3fdc9a88746c96f10103aec6fc8310f441728edcc28e1701525  data/thesis/gpt54_labels/qwen-3.6-27b.xlsx
f519ff9c8b5ae24dc59bd8bb8a70e4793eb6cfada7a6ba018d59001113bff4ce  data/thesis/gpt54_labels/gemma-4-31b-it.xlsx
```

### Notes on the frozen inputs

**Judge prompt.** `prompts/response_judge_v1.md` is `SYSTEM_PROMPT` of the thesis's `rs_score_responses.py` (`scripts/thesis/`), saved byte for byte. The file holds 23,934 bytes (3,563 whitespace-separated words). It keeps the leading and trailing newline of the Python string. It also keeps the drafting note in the `pattern_recognition` example. Read it with `open(path, encoding="utf-8", newline="")` to get the exact string GPT-5.4 received.

**Post IDs.** The archive copies carry older IDs, P-001 to P-401 with 41 gaps. The `g_scored` files renumber them P-001 to P-360, so 239 of 360 IDs differ. Every other column matches cell for cell. The archive files were uploaded on 2026-07-09 together with `rs_score_responses.py`. The `g_scored` files followed on 2026-10-12. GPT-5.4 therefore most likely saw the older IDs on the `row_id:` line of its judge input. `data/prompts/post_id_map.csv` holds both IDs.

## prompts/

| File | Contents | Written by |
|---|---|---|
| `prompts.xlsx` | The thesis's 360 prompts as sent to the chat models, with each prompt's source post, GPT-5.4's confidence, and the edit and duplicate flags | `scripts/build_prompts.py` |
| `prompt_provenance.xlsx` | Each thesis prompt's source post; the 46 prompts with added sentences; the 42 other edits | earlier analysis |
| `post_id_map.csv` | Thesis `post_id` next to the older ID | `scripts/build_frozen_inputs.py` |

## human/

Step 10's human check of Gemini 4 Neon. `scripts/draw_human_sample.py` drew the items on 2026-12-03, and `scripts/build_annotation_page.py` builds the annotation page from them. The first draw that day had 12 practice items. Mert cut the practice set to 3 the same day. The study items kept their IDs.

| File | Contents |
|---|---|
| `sample.csv` | One row per item: `item_id`, `set` (practice or study), `prompt_id`, `file`, `evaluated_model`, `domain`, `edited_prompt`, `duplicate_of` |
| `draw.json` | Seeds, the balance rule's tolerance of 3, the number of tries, Neon's present counts in the accepted draws, and each set's positions in the item-ID stream |

The page's Progress tab downloads two files. `rs-step10_labels_<date>.csv` has one row per annotator and item. Annotators see each other's highlights on an item once they have set all eight labels on it. They can still change their labels afterwards. `others_seen_at` is the time an annotator first saw another annotator's highlight on the item. The `_before_others` columns hold that annotator's labels and Borderline ticks at that moment. They stay blank when the annotator never saw another annotator's highlight on the item. `rs-step10_highlights_<date>.csv` has one row per passage an annotator highlighted, with any comment they wrote. Its `part` column names the post or the reply. `start` and `end` count characters in the text as the page shows it. In a reply the page counts after rendering its markdown. `quote` holds the highlighted characters. `shown` holds the same words with the line breaks the annotator saw. Both files belong in this folder once all three annotators have finished.

## runs/

[docs/RUNS.md](../docs/RUNS.md) describes each run. Files here keep the names they were produced under: `g_scored_<n>.xlsx`, `calls_<n>.jsonl`. The Nov 27 runs read the four workbooks now in `responses/`, then named `data/inputs/responses_<n>.xlsx`. That name is still each call's `evaluated_file` and part of its seed.

| Folder | Contents |
|---|---|
| `2026-12-02_retest/` | Step 6: 100 drawn responses (`sample.csv` and four response workbooks of 25 rows), and each judge's second run on them under `judgments/<judge>/` |
| `2026-11-27_thesis_set_gptoss/` | gpt-oss-120b on the 1,440 thesis responses |
| `2026-11-27_thesis_set_inkling-2-mini/` | Inkling 2 Mini on the 1,440 thesis responses |
| `2026-11-26_inkling-2-mini_greedy/` | Inkling 2 Mini's first run at temperature 0; 7 rows blank |
| `2026-11-27_gptoss_aborted/` | gpt-oss-120b's cancelled first attempt |
| `2026-11-26_smoke/`, `2026-11-26_pilot/`, `2026-11-27_pilot_temp1/` | Three-row tests and the 20-response pilots |
