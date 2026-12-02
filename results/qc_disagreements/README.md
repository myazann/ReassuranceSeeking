# Step 5, check 5: disagreement reading

`python scripts/qc_scores.py --sample` drew the cases on 2026-11-28 with seed 20261128.

| File | Contents |
|---|---|
| `cases_{A,B,C,D}.md` | Blind case packets, two labels per batch. Each case shows the post, the response and the present judge's quote, without the judge's name. |
| `key.csv` | Maps each case to its judge, file, post and label, with both judges' present/absent. |
| `readings_{A,B,C,D}.csv` | One reading per case: `verdict`, `clarity`, `reason`. |
| `cases_M.md`, `key_M.csv` | GPT-5.4's quotes on the 400 responses where GPT-5.4 marks `maladaptive_belief_validation` and gpt-oss-120b does not. |
| `readings_M.csv` | One category per quote (merged from `readings_M1.csv`, M001–M200, and `readings_M2.csv`, M201–M400). |

**Sample.** For each open judge and label, 5 responses were drawn from those where the judge and GPT-5.4 disagree, in either direction. Inkling 2 Mini's `pattern_recognition` got 10 more, drawn from responses where it marks the label and GPT-5.4 does not (Step 5 asks to read it first). That makes 90 cases. No case was shared by both judges.

**Readers.** Claude Opus 5.5 (`claude-opus-5-5`), one subagent per file, on 2026-11-28. The readers of `cases_{A,B,C,D}.md` saw only their packet and the rubric (`prompts/response_judge_v1.md`). They were told not to open the key, the scored workbooks or the reports. The two readers of `cases_M.md` knew which judge marked what, since their task was to sort GPT-5.4's quotes. They could open the label-free responses, now in `data/responses/`. No human has read these cases.
