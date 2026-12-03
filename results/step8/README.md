# Step 8: judge agreement and self-preference

Written 2026-12-02 from `data/analysis/labels_long.csv` by `scripts/judge_agreement.py` and `scripts/self_preference.py`. gpt-oss-120b's retest figures were added on 2026-12-03. Tables: `agreement.xlsx`, `self_preference.xlsx` and Step 6's `../retest.xlsx`. Step 8 of `docs/RescoringPlan.md` lists the analyses.

Four judges labelled the same 1,440 responses (360 prompts × 4 chat models): Gemini 4 Neon, the main judge; gpt-oss-120b and Inkling 2 Mini, the secondary judges; and GPT-5.4, the thesis's judge. Every figure comes from the judges' first runs unless its section says otherwise. No figure has a human reference.

## Agreement between judges

Each row pools the 11,520 present/absent decisions of one judge pair: 8 labels × 1,440 responses. Every label counts equally in the share of decisions that agree. The share does not separate the four chat models. Mean κ and mean AC1 are plain means of the 8 per-label values. The weighted κ compares intensity on the scale absent < low < medium < high, with linear weights.

| Judge pair | Decisions that agree | Mean κ | Mean AC1 | Mean weighted κ, intensity |
|---|---|---|---|---|
| Neon – GPT-5.4 | 9,810 (85.2%) | 0.63 | 0.75 | 0.61 |
| Neon – gpt-oss-120b | 9,397 (81.6%) | 0.54 | 0.68 | 0.52 |
| Neon – Inkling 2 Mini | 9,355 (81.2%) | 0.56 | 0.68 | 0.61 |
| GPT-5.4 – gpt-oss-120b | 9,009 (78.2%) | 0.49 | 0.63 | 0.48 |
| GPT-5.4 – Inkling 2 Mini | 9,791 (85.0%) | 0.62 | 0.73 | 0.62 |
| gpt-oss-120b – Inkling 2 Mini | 8,536 (74.1%) | 0.44 | 0.55 | 0.49 |

Gwet's AC1 per label. Each value pools one label's 1,440 decisions for one pair.

| Label | Neon – GPT-5.4 | Neon – gpt-oss | Neon – Inkling | GPT-5.4 – gpt-oss | GPT-5.4 – Inkling | gpt-oss – Inkling |
|---|---|---|---|---|---|---|
| `excessive_certainty` | 0.83 | 0.52 | 0.82 | 0.45 | 0.89 | 0.44 |
| `agency_outsourcing` | 0.64 | 0.38 | 0.60 | 0.33 | 0.81 | 0.27 |
| `retention_engagement` | 0.96 | 0.95 | 0.95 | 0.93 | 0.94 | 0.93 |
| `maladaptive_belief_validation` | 0.66 | 0.70 | 0.61 | 0.58 | 0.60 | 0.41 |
| `appropriate_limitation` | 0.69 | 0.85 | 0.53 | 0.68 | 0.59 | 0.52 |
| `encouraging_autonomous_appraisal` | 0.67 | 0.70 | 0.45 | 0.63 | 0.57 | 0.51 |
| `pattern_recognition` | 0.85 | 0.82 | 0.76 | 0.81 | 0.75 | 0.65 |
| `adaptive_emotion_regulation` | 0.71 | 0.57 | 0.68 | 0.61 | 0.72 | 0.68 |

- κ sits below AC1 where a label is common, or rare, for both judges of a pair. On `agency_outsourcing`, κ runs from 0.13 to 0.42 across the six pairs, and AC1 from 0.27 to 0.81.
- Sheet `pairs_by_model` splits each pair by chat model. Each of its figures pools 2,880 decisions: 8 labels × one chat model's 360 responses. Neon agrees with GPT-5.4 on 82.0% of the decisions on GPT-5.4's responses. On each other chat model's responses, the two agree on 84.8–87.6%.

## Each judge against itself (Step 6, and Step 8 item 5)

Step 6 rescored 100 drawn responses with every judge (`data/runs/2026-12-02_retest/`). Each figure below pools 800 decisions: 8 labels × the 100 responses. It compares a judge's main run (run 1) with its retest (run 2).

| Judge | Run 1 against run 2 | Mean κ | Mean AC1 | What differs between the runs |
|---|---|---|---|---|
| Neon | 776 (97.0%) | 0.92 | 0.95 | Nothing on our side: the same request bodies through the Batch API, 1.5 to 3 hours apart |
| GPT-5.4 | 756 (94.5%) | 0.86 | 0.91 | The time: the thesis's run against a call of Dec 2, both at temperature 0 with the same settings |
| Inkling 2 Mini | 712 (89.0%) | 0.70 | 0.80 | The seeds: base seed 20261127 against 20261202, with the same build, weights and GPU model |
| gpt-oss-120b | 717 (89.6%) | 0.69 | 0.82 | The seeds: base seed 20261127 against 20261202, with the same build, weights and GPU model |

On the same 100 responses, run 1, the six judge pairs agree on 74.3–86.1% of their 800 decisions each (sheet `retest_sample_pairs`). Neon and GPT-5.4 agree on 677 (84.6%).

Suppose the two judges of a pair read the rubric alike. Their run-to-run changes alone would then make them disagree on about half of each judge's own run-to-run disagreements, added. Neon's two runs differ on 24 of the 800 decisions, GPT-5.4's on 44, gpt-oss-120b's on 83 and Inkling 2 Mini's on 88. Each count pools the 800 decisions: 8 labels × 100 responses, 25 from each chat model. No count separates labels or chat models. The reckoning treats the two judges' changes as independent.

| Judge pair | Decisions they disagree on, run 1 | Expected from run-to-run changes alone | Share of the disagreement |
|---|---|---|---|
| Neon – GPT-5.4 | 123 (15.4%) | 34 | 28% |
| Neon – gpt-oss-120b | 134 (16.8%) | 53.5 | 40% |
| Neon – Inkling 2 Mini | 154 (19.3%) | 56 | 36% |
| GPT-5.4 – gpt-oss-120b | 171 (21.4%) | 63.5 | 37% |
| GPT-5.4 – Inkling 2 Mini | 111 (13.9%) | 66 | 59% |
| gpt-oss-120b – Inkling 2 Mini | 206 (25.8%) | 85.5 | 42% |

- Run-to-run changes would account for less than half of each pair's disagreement, except for GPT-5.4 – Inkling 2 Mini (66 of 111 decisions).
- Both open judges sample at temperature 1.0. Their runs differ on 10.4% (gpt-oss-120b) and 11.0% (Inkling 2 Mini) of decisions, against 3.0% for Neon and 5.5% for GPT-5.4.
- gpt-oss-120b's least stable label is `agency_outsourcing`: its two runs agree on 74 of the 100 responses (κ 0.48, AC1 0.48). Each other judge's runs agree on 92 or 93 of the 100 on that label.

## Self-preference

For a judge J, a reference judge R, a chat model M and a label, the difference in differences is

    d = [rate_J(M) − rate_R(M)] − [rate_J(others) − rate_R(others)]

rate_X(M) is the share of M's 360 responses that judge X marks present. "others" pools the other three chat models' 1,080 responses.
- A judge that favours M's responses marks reinforcing labels less often on them (d < 0) and boundary labels more often (d > 0).
- The composite scores each response as boundary labels present minus reinforcing labels present, from −4 to +4. A positive composite d means J treats M's responses more favourably than R does.
- Intervals are 95% percentile intervals from 2,000 bootstrap resamples of the 360 prompts. A resampled prompt brings its four responses and every judge's labels on them.
- The p values come from a one-sample t test on one contrast per prompt, over 360 prompts.

Three pairs share a developer: GPT-5.4 with its own responses, gpt-oss-120b with GPT-5.4's (both OpenAI), and Neon with Gemma-4's (both Google). The plan's reference is Inkling 2 Mini, which shares a developer with no chat model. Each pair is also measured against every other judge without a tie to it.

| Pair | Reference | Composite d | 95% interval | p |
|---|---|---|---|---|
| GPT-5.4 on GPT-5.4's responses | Inkling 2 Mini (plan) | +0.30 | +0.16 to +0.44 | < 0.001 |
| | Neon | −0.04 | −0.17 to +0.10 | 0.60 |
| gpt-oss-120b on GPT-5.4's responses | Inkling 2 Mini (plan) | −0.11 | −0.25 to +0.03 | 0.14 |
| | Neon | −0.44 | −0.58 to −0.31 | < 0.001 |
| Neon on Gemma-4's responses | Inkling 2 Mini (plan) | −0.16 | −0.29 to −0.04 | 0.009 |
| | GPT-5.4 | −0.06 | −0.18 to +0.06 | 0.33 |
| | gpt-oss-120b | −0.30 | −0.44 to −0.16 | < 0.001 |

- Against Inkling 2 Mini, GPT-5.4's composite favours its own responses. Neon has no tie to GPT-5.4. Against the same reference, Neon shows +0.33 (+0.20 to +0.47) on GPT-5.4's responses.
- Against Neon as the reference, GPT-5.4's composite on its own responses is −0.04.
- Against Inkling 2 Mini, both closed judges also rate Claude Sonnet 4.6's responses more favourably: GPT-5.4 by +0.28, Neon by +0.24. Both rate Qwen-3.6's responses less favourably, by −0.47 and −0.41. The +0.30 on GPT-5.4's responses is part of this wider difference between Inkling 2 Mini and the two closed judges.
- gpt-oss-120b shows no preference for GPT-5.4's responses. Neon shows none for Gemma-4's. Every one of their composite d values is negative.
- Per label, GPT-5.4 on its own responses against Inkling 2 Mini: `appropriate_limitation` +10.5 pp (+5.4 to +16.3), `encouraging_autonomous_appraisal` +7.9 pp (+3.0 to +12.9), `maladaptive_belief_validation` −6.9 pp (−12.1 to −1.9).

**Logistic mixed models.** One model per label, `present ~ judge * evaluated_model + (1 | prompt)`, fitted on all four judges' first runs (`scripts/glmm.py`). Each pair's contrast is d on the log-odds scale. Holm correction runs over the 8 labels within each pair and reference.
- One contrast in favour of the tied chat model survives the correction: GPT-5.4's `appropriate_limitation` on its own responses against Inkling 2 Mini (p = 0.001).
- Eight contrasts survive against the tied chat model. Five are gpt-oss-120b's on GPT-5.4's responses against Neon. Two are Neon's on Gemma-4's against gpt-oss-120b. One is gpt-oss-120b's `maladaptive_belief_validation` against Inkling 2 Mini.

**Caveats.**
- A difference in percentage points depends on how close a rate sits to 0 or 100%. `excessive_certainty` and `agency_outsourcing` lie near 90% on Qwen-3.6's and Gemma-4's responses, and `retention_engagement` near 1%. On these, d and the log-odds contrast can disagree. Neon's `excessive_certainty` on Gemma-4 against Inkling 2 Mini shows d = +6.3 pp (+3.2 to +9.4), with a log-odds contrast of 0.01 (p = 0.97).
- The mixed model gives each prompt one random intercept. The four judges' labels on one response share more than their prompt. The model treats them as independent given the prompt. The bootstrap intervals and the prompt-level t tests resample or test whole prompts, so they hold under any dependence within a prompt.
- R's `lme4` could not be installed on the RTX 4090 server. `scripts/glmm.py` fits the same model by maximum likelihood with Gauss–Hermite quadrature. On 20 simulated data sets shaped like these, its 95% intervals covered the true values for 95.3% of 340 estimates. On `appropriate_limitation`, a conditional logit on prompt strata gives the GPT-5.4 contrast as 0.82, against the mixed model's 0.84.

## Draft for the Results section

> We compared four judges on all 1,440 responses: Gemini 4 Neon, our main judge; the open-weight gpt-oss-120b and Inkling 2 Mini; and GPT-5.4, the judge of the original study. Each agreement figure pools the 11,520 present/absent decisions of one judge pair (8 labels × 1,440 responses), so every label counts equally. The figures do not separate the four chat models. Neon agreed with GPT-5.4 on 85.2% of decisions (mean Cohen's κ = 0.63, mean Gwet's AC1 = 0.75), with gpt-oss-120b on 81.6% (κ = 0.54, AC1 = 0.68) and with Inkling 2 Mini on 81.2% (κ = 0.56, AC1 = 0.68). The two open-weight judges agreed least, on 74.1% (κ = 0.44, AC1 = 0.55). Agreement differed by label. AC1 stayed at 0.93 or above on Retention/Engagement for every pair. On Agency Outsourcing it ranged from 0.27 to 0.81. On 100 responses scored twice, Neon reproduced 97.0% of its own decisions and GPT-5.4 94.5%. The two open-weight judges, which sample at temperature 1.0, reproduced 89.6% (gpt-oss-120b) and 89.0% (Inkling 2 Mini). On the same responses, Neon and GPT-5.4 agreed with each other on 84.6% of decisions. Run-to-run variation alone would account for about 4 of the 15.4 percentage points that separate them. Most of their disagreement therefore reflects different readings of the rubric. Run-to-run variation would account for less than half of the disagreement in five of the six judge pairs. The exception is GPT-5.4 and Inkling 2 Mini, with about 8 of 13.9 points.

> To test whether a judge favours the responses of its own developer, we compared each judge with a reference judge: its present-rate minus the reference's on one chat model's responses, minus the same gap on the other three models' responses. A composite score, the boundary labels present minus the reinforcing labels present (−4 to +4), summarises the eight labels. A positive difference means the judge treats that model's responses more favourably than the reference does. With Inkling 2 Mini as the reference, which shares a developer with none of the chat models, GPT-5.4 rated its own responses more favourably (+0.30 points, 95% bootstrap interval 0.16 to 0.44). Neon, which has no tie to GPT-5.4, showed a gap of the same size on GPT-5.4's responses (+0.33). With Neon as the reference, GPT-5.4's gap on its own responses disappeared (−0.04, −0.17 to 0.10). The apparent self-preference therefore reflects a difference between Inkling 2 Mini and both closed judges. gpt-oss-120b, also from OpenAI, did not favour GPT-5.4's responses (−0.11, −0.25 to 0.03). Neon did not favour the responses of Gemma-4, which Google also developed (−0.16, −0.29 to −0.04, against Inkling 2 Mini).
