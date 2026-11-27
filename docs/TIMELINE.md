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

## Differences between the two

- Mert's main experiments moved from Nov 16–27 to Nov 27 – Dec 4. The Dec 4 and Dec 11 deadlines did not move.
- The Nov 13 entry named one outside judge (Mistral, Llama or DeepSeek). The plan uses gpt-oss-120b as the main open judge. A second open judge from outside OpenAI, Anthropic, Google and Alibaba checks it. On Nov 26 the second judge became Inkling 2 Mini (Thinking Machines Lab).
- The Nov 27 entry makes the judge closest to the humans the main judge. The plan keeps gpt-oss unless it sits clearly further from the human labels than another judge (Step 10: mean AC1 over the 8 labels, decision rule fixed before looking).
- The plan has no step for the Nov 22 mitigation run (reassurance-aware system prompt).
- The Nov 13 entry says no regeneration is needed. The plan's recommended option for the 46 edited prompts (Step 11, option 1) regenerates 184 responses.
