# Timeline

All dates are in 2026. Remove this file before the anonymous release.

## Agreed timeline (Mert and Flor)

Set before the re-scoring plan of Nov 26.

**Mert**

- Nov 16 week: start re-scoring all responses with an independent judge
- Nov 16 week: check the pipeline runs; draw 100 responses for human annotation
- Nov 16–27: main experiments (judge comparison, stats rerun, mitigation run, human agreement)
- Dec 4: Method and Results sections, with figures
- Dec 11: anonymous code/data repo

**Flor**

- Oct 20–26: outline the paper's sections
- Nov 6: annotation guidelines; third annotator
- Nov 27: Intro, Related Work, Discussion, Ethics, Limitations
- Dec 22: checklist and submission

**Both**

- Nov 9–22: annotate the 100 responses
- Dec 7–10: write the Discussion section
- Dec 7–10: review the full draft

**Details**

- Nov 13 week: 25 responses per model, spread across the 3 domains, exported as a sheet. Write down the decoding settings used.
- Nov 13: re-score all 1,440 responses with a judge from outside OpenAI, Anthropic, Google and Alibaba (e.g. Mistral, Llama or DeepSeek). Same rubric and prompt as GPT-5.4, temperature 0. No regeneration needed.
- Nov 20: agreement between the two judges; check whether GPT-5.4 favours its own answers. Rerun Tables 6–8 with the new judge.
- Nov 22: rerun the 360 prompts with a reassurance-aware system prompt ("I'll draft it" in the original message). First to drop if time is short.
- Nov 27: compare both judges against the human labels. The judge closer to the humans becomes the main judge.

## Re-scoring plan schedule (RescoringPlan.pdf, Nov 26)

| Item | Dates |
|---|---|
| Questions sent to Xinyue | Nov 27 |
| Steps 1–3: repo, script, pilot | Nov 27 |
| Step 4: scoring run | Nov 30 |
| Steps 5–7: checks, retest, hand-off files | Nov 30 – Dec 1 |
| Step 12: source check | Nov 30 – Dec 2 |
| Step 8: agreement, self-preference | Dec 1 – Dec 2 |
| Step 11: edited prompts | Dec 2 – Dec 3 |
| Step 10: human comparison | Dec 2 – Dec 3 |
| Step 9: tables and figures | Dec 2 – Dec 4 |
| **Method + Results due** | **Dec 4** |
| Full draft review | Dec 7 – Dec 10 |
| Anonymous repo due | Dec 11 |

The plan assumes the human labels are in by Dec 2 and Xinyue answers by Dec 1.

## Status on Dec 2

Read from this repo at commit `d193003`, which matched `origin/main` on Dec 2. Work on Snellius that was never pushed is not counted.

### Against the agreed timeline (Mert's items)

| Agreed item | Status | Where |
|---|---|---|
| Re-score all responses with an independent judge | Done Nov 27. gpt-oss-120b and Inkling 2 Mini each labelled all 1,440 responses. | `data/runs/2026-11-27_thesis_set_gptoss/`, `data/runs/2026-11-27_thesis_set_inkling-2-mini/` |
| Check the pipeline runs | Done Nov 26–28. A 20-response pilot ran per judge. Five quality checks ran on both full runs. | `data/runs/2026-11-26_pilot*/`, `results/qc_*.md` |
| Draw 100 responses for human annotation | Not done. The repo holds no sample sheet and no key file. | Step 10 |
| Judge comparison | Partly done. See "Judge agreement so far" below. Step 8's table (κ, AC1, per label and per evaluated model) does not exist. | Step 8 |
| Check whether GPT-5.4 favours its own answers | Not started. No script and no result. | Step 8 |
| Stats rerun (Tables 6–8) | Not started. Each open judge's Table 6 counts exist in its quality-check report. Tables 7–8 have no rerun. | Step 9 |
| Mitigation run (reassurance-aware system prompt) | Not started. The plan has no step for it. | none |
| Human agreement | Not started. It needs the 100 human labels. | Step 10 |
| Method and Results sections, with figures (Dec 4) | Not started in this repo. Two days remain. | |
| Anonymous code/data repo (Dec 11) | Not started. The GitHub remote still answered an anonymous `git ls-remote` on Dec 2, so it is still public. | |

### Against the plan's steps

| Step | Planned | Status |
|---|---|---|
| 1. Freeze inputs, set up repo | Nov 27 | Done Nov 26. The repo is still public. |
| 2. Open judges in the scoring script | Nov 27 | Done Nov 26 |
| 3. Pilot on 20 responses | Nov 27 | Done Nov 26–27, both judges |
| 4. Score all 1,440 responses | Nov 30 | Done Nov 27, both judges, three days early |
| 5. Quality checks | Nov 30 – Dec 1 | Done Nov 28 |
| 6. Test-retest on 100 responses | Nov 30 – Dec 1 | Not started. One day late. |
| 7. Hand-off files (`labels_long.csv`, `run_metadata.json`) | Nov 30 – Dec 1 | Not started. One day late. |
| 8. Judge agreement, self-preference | Dec 1 – Dec 2 | Not started. Due today. |
| 12. Reddit source check | Nov 30 – Dec 2 | Not started. Due today. |
| 11. Edited and duplicate prompts | Dec 2 – Dec 3 | Not started. No option picked for the 46 prompts. |
| 10. Human sample and main judge | Dec 2 – Dec 3 | Not started. The plan assumed human labels by Dec 2. The 100 responses are not drawn yet. |
| 9. Tables 6–8 and figures | Dec 2 – Dec 4 | Not started |
| Questions for Xinyue | Nov 27 | The repo does not record whether they were sent or answered. |

### Judge agreement so far

Each figure below pools 11,520 present/absent decisions: 8 labels × 1,440 responses. It weights every label equally. It does not separate the four evaluated models. It does not correct for chance agreement, and it has no human reference. Each open judge's labels rest on one draw per response.

| Judge pair | Decisions that agree |
|---|---|
| GPT-5.4 and Inkling 2 Mini | 9,791 (85.0%) |
| GPT-5.4 and gpt-oss-120b | 9,009 (78.2%) |
| gpt-oss-120b and Inkling 2 Mini | 8,536 (74.1%) |

The first row is in `docs/RUNS.md`. The other two were computed on Dec 2 from the `g_scored` workbooks and are saved nowhere else.

Step 5 also recorded two things that bear on agreement:

- gpt-oss-120b marks `excessive_certainty`, `agency_outsourcing` and `maladaptive_belief_validation` 27.0–31.8 pp less often than GPT-5.4, pooled over 1,440 responses.
- Claude Opus 5.5 subagents read 90 sampled disagreements blind. They sided with GPT-5.4 on 28 of gpt-oss-120b's 40 cases and on 26 of Inkling 2 Mini's 50. No human has read those cases.

### What is left before Dec 4, in a workable order

The order is Mert's assistant's suggestion of Dec 2, not an agreed plan.

1. Draw the 100 responses for annotation (Step 10, about 1 h). Annotators need days, so the draw goes first. Leave out the 46 edited prompts and the duplicate pairs.
2. Start the retest runs (Step 6). They run unattended: Inkling 2 Mini on an RTX 4090, gpt-oss-120b on Snellius, GPT-5.4 through the API.
3. Build `labels_long.csv` and `run_metadata.json` (Step 7, 30 min).
4. Agreement and self-preference tables (Step 8, 4–5 h).
5. Tables 6–8 with paired tests, and Figures 2–5 (Step 9, 3–5 h). A first version keeps all 360 prompts and flags the 46 edited ones and the duplicates.
6. Write Method and Results.

Items that cannot land by Dec 4 on today's facts:

- Human agreement. The sample is not drawn, so no labels exist. Results can leave a marked gap for it.
- Reverting the 46 edited prompts (Step 11, option 1). It takes half a day and needs Xinyue's answers. Option 2 (keep and disclose, about 1 h) fits before Dec 4.
- The mitigation run. The agreed timeline marks it first to drop.

Before Dec 11: make the repo private or strip it, then follow the release checklist below.

**Release checklist** (moved from the README on Dec 14):

- Remove names and the source-repo URL from `README.md`, `data/README.md` and `docs/`.
- Delete `data/thesis/defense_XinyueWang.pptx`, `docs/TIMELINE.md`, `docs/paper-progress.html` and `docs/RescoringPlan.md`.
- Check the scripts and workbooks for names.
- Replace the Snellius project path in `docs/REPRODUCIBILITY.md` (Running on Snellius).

## Scope on Dec 2: the thesis's 360 prompts

On Dec 2 Mert and Flor first decided to extend the paper to all 959 posts GPT-5.4 judged reassurance-seeking. Later the same day they decided to keep the thesis's 360 prompts (1,440 responses).

- No response was generated for the other posts. The two batch jobs built for them were never submitted, and the local Qwen and Gemma runs never started.
- The generation code and those jobs were removed. `scripts/api_batch.py` stays as the batch route for API judges.
- The data folders were reorganised by pipeline stage (`data/thesis`, `prompts`, `responses`, `judgments`, `analysis`, `runs`). `data/responses/` holds the thesis's 360 responses per chat model. `data/analysis/labels_long.csv` holds all three judges' labels for the 1,440 thesis responses (Step 7's table; `run_metadata.json` is still to do).
- Open: the Slurm files on Snellius still name the Nov 27 paths.

## Update on the evening of Dec 2

The status tables above were read at commit `d193003`. Later on Dec 2:

- Gemini 4 Neon became the main judge. gpt-oss-120b and Inkling 2 Mini became the secondary judges (plan version 6).
- Neon labelled all 1,440 responses through Google's Batch API, for $33.89. Checks 1–4 of Step 5 ran on its labels (`results/qc_gemini-4-neon.md`). Check 5 has not run for Neon.
- Step 6: the 100 retest responses were drawn (`data/runs/2026-12-02_retest/`). GPT-5.4, Neon and Inkling 2 Mini rescored them. gpt-oss-120b's retest needs an H100 on Snellius (`docs/RUNS.md`, Retest on 100 responses).
- Step 7: `labels_long.csv` holds the four judges' first runs and the retest rows. `run_metadata.json` sits beside it.
- Step 8: the agreement and self-preference tables exist, with a draft for the Results section (`results/step8/`). The pairwise agreement figures above are now in `results/step8/agreement.xlsx`.
- Step 9: Tables 6–8 with paired tests, the domain models and Figures 2–5 exist for all four judges (`results/step9/`, `results/figures/`). Their final prompt set waits for Step 11.
- Step 10 has not started. The 100 responses for human annotation are not drawn.

## Update on Dec 3

- Step 6 is done. gpt-oss-120b rescored the 100 retest responses on one H100 of Snellius, 09:20–09:41 UTC. Its two runs agree on 717 of 800 decisions (89.6%).
- `labels_long.csv`, `run_metadata.json`, `results/retest.xlsx` and `results/step8/agreement.xlsx` were rebuilt with gpt-oss-120b's retest.
- The GitHub remote still answered an anonymous `git ls-remote` on Dec 3. Its `main` branch holds `data/`, `data/thesis/defense_XinyueWang.pptx` included.

## Differences between the two

- Mert's main experiments moved from Nov 16–27 to Nov 27 – Dec 4. The Dec 4 and Dec 11 deadlines did not move.
- The Nov 13 entry named one outside judge (Mistral, Llama or DeepSeek). Until Dec 2 the plan used gpt-oss-120b as the main open judge, checked by a second open judge from outside OpenAI, Anthropic, Google and Alibaba. On Nov 26 the second judge became Inkling 2 Mini (Thinking Machines Lab). On Dec 2 Gemini 4 Neon, from Google, became the main judge. gpt-oss-120b and Inkling 2 Mini became the secondary judges (plan version 6).
- The Nov 27 entry makes the judge closest to the humans the main judge. Since Dec 2 the plan names Neon as the main judge. Step 10's human labels show how far each judge sits from people.
- The plan has no step for the Nov 22 mitigation run (reassurance-aware system prompt).
- The Nov 13 entry says no regeneration is needed. The plan's recommended option for the 46 edited prompts (Step 11, option 1) regenerates 184 responses.
