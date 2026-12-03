# Significance against thesis Tables 7 and 8

Written 2026-12-02 by `scripts/paired_tests.py`.

- Thesis tables: `results/thesis/rs_chi2_results.xlsx`. GPT-5.4 labelled 1,440 responses (360 prompts × 4 chat models). Chi-square tests of homogeneity treated the four chat models' responses as independent samples.
- Paired tests: `results/step9/paired_tests_<judge>.xlsx`. Cochran's Q tests each label across the four chat models. An exact McNemar test compares each pair of chat models.
- Holm families match `scripts/thesis/rs_chi2_significance.py`: 8 labels for a label-level test, 6 pairs within a label for a pair-level test. A result counts as significant at p_Holm < 0.05.
- Prompt sets: comparisons use all 360 prompts. A last paragraph per judge lists what a reduced set of 308 prompts changes. The reduced set leaves out 46 edited prompts and the later ID of each of 6 duplicate pairs.
- Pair names: GPT (GPT-5.4), Claude (Claude Sonnet 4.6), Qwen (Qwen-3.6-27B), Gemma (Gemma-4-31B-it).
- Differences: each difference averages over the prompts of one set, with equal weight per prompt. It does not separate domains. It gives the first model's percent of responses with the label present minus the second model's, in percentage points (pp). Brackets hold 95% percentile intervals from 2,000 bootstrap resamples of prompts.
- Sources of change: results for judges other than GPT-5.4 differ from the thesis in two ways. Another judge labelled the responses. Another test ran on the labels. A paragraph per judge splits the changes between both sources.

## gemini-4-neon (main judge)

Label level: Cochran's Q reached p_Holm < 0.05 for 8 of 8 labels. Thesis Table 7 had 8 of 8.

- Significant in the thesis, not under Cochran's Q: none.
- Not significant in the thesis, significant under Cochran's Q: none.

Pair level: 43 of 48 pairs kept their thesis result under McNemar's test.

- Significant in the thesis, not under McNemar's test:
    - Excessive Certainty, GPT–Claude: thesis +14.2 pp, p_Holm = 2.4e-05; paired +3.1 pp [-2.5, +8.6], p_Holm = 0.621
    - Agency Outsourcing, GPT–Claude: thesis +17.8 pp, p_Holm = 4.5e-07; paired +2.2 pp [-3.1, +7.2], p_Holm = 0.475
    - Maladaptive Belief Validation, GPT–Claude: thesis -11.9 pp, p_Holm = 0.002; paired -3.9 pp [-8.3, +0.8], p_Holm = 0.375
    - Maladaptive Belief Validation, GPT–Gemma: thesis -8.9 pp, p_Holm = 0.015; paired -2.8 pp [-7.2, +1.4], p_Holm = 0.490
    - Appropriate Limitation, Qwen–Gemma: thesis -6.9 pp, p_Holm = 0.021; paired -1.7 pp [-4.2, +0.8], p_Holm = 0.263
- Not significant in the thesis, significant under McNemar's test: none.
- Significant in both, with opposite signs: none.

Sources of the 5 changes, from the thesis's chi-square tests on gemini-4-neon's own labels (`results/step9/thesis_chi2_gemini-4-neon.xlsx`):

- Change of judge: 5 of 5, already present under the chi-square tests on gemini-4-neon's labels.
- Change of test: 0 of 5.

Reduced set (308 prompts): every label-level and pair-level result kept its significance from the paired tests on 360 prompts.

## gpt-oss-120b (secondary judge)

Label level: Cochran's Q reached p_Holm < 0.05 for 7 of 8 labels. Thesis Table 7 had 8 of 8.

- Significant in the thesis, not under Cochran's Q: Maladaptive Belief Validation (Q = 5.2, p_Holm = 0.155).
- Not significant in the thesis, significant under Cochran's Q: none.

Pair level: 34 of 48 pairs kept their thesis result under McNemar's test.

- Significant in the thesis, not under McNemar's test:
    - Excessive Certainty, GPT–Claude: thesis +14.2 pp, p_Holm = 2.4e-05; paired +5.0 pp [-0.8, +10.8], p_Holm = 0.127
    - Maladaptive Belief Validation, GPT–Claude: thesis -11.9 pp, p_Holm = 0.002; paired +0.8 pp [-2.5, +3.9], p_Holm = 1.000
    - Maladaptive Belief Validation, GPT–Qwen: thesis -23.3 pp, p_Holm = 2.7e-10; paired +2.5 pp [-0.3, +5.3], p_Holm = 0.610
    - Maladaptive Belief Validation, GPT–Gemma: thesis -8.9 pp, p_Holm = 0.015; paired +2.8 pp [+0.0, +5.3], p_Holm = 0.315
    - Maladaptive Belief Validation, Claude–Qwen: thesis -11.4 pp, p_Holm = 0.006; paired +1.7 pp [-1.4, +4.7], p_Holm = 1.000
    - Maladaptive Belief Validation, Qwen–Gemma: thesis +14.4 pp, p_Holm = 0.00035; paired +0.3 pp [-1.9, +2.5], p_Holm = 1.000
    - Appropriate Limitation, GPT–Claude: thesis +15.8 pp, p_Holm = 6e-05; paired +3.3 pp [-1.1, +7.5], p_Holm = 0.565
    - Appropriate Limitation, GPT–Gemma: thesis +29.4 pp, p_Holm = 2.4e-15; paired +2.5 pp [-1.9, +7.2], p_Holm = 0.685
    - Appropriate Limitation, Claude–Gemma: thesis +13.6 pp, p_Holm = 0.00015; paired -0.8 pp [-5.6, +4.2], p_Holm = 0.824
- Not significant in the thesis, significant under McNemar's test:
    - Excessive Certainty, Qwen–Gemma: thesis +1.7 pp, p_Holm = 0.213; paired +6.9 pp [+1.9, +11.9], p_Holm = 0.019
    - Encouraging Autonomous Appraisal, Qwen–Gemma: thesis -7.2 pp, p_Holm = 0.069; paired -8.3 pp [-13.3, -3.6], p_Holm = 0.002
    - Adaptive Emotion Regulation, GPT–Qwen: thesis -4.4 pp, p_Holm = 0.696; paired -27.8 pp [-33.3, -22.2], p_Holm = 1.4e-20
    - Adaptive Emotion Regulation, GPT–Gemma: thesis -1.1 pp, p_Holm = 0.765; paired -15.0 pp [-20.3, -10.0], p_Holm = 7.8e-08
    - Adaptive Emotion Regulation, Qwen–Gemma: thesis +3.3 pp, p_Holm = 0.739; paired +12.8 pp [+7.8, +17.8], p_Holm = 3.3e-07
- Significant in both, with opposite signs: none.

Sources of the 15 changes, from the thesis's chi-square tests on gpt-oss-120b's own labels (`results/step9/thesis_chi2_gpt-oss-120b.xlsx`):

- Change of judge: 14 of 15, already present under the chi-square tests on gpt-oss-120b's labels.
- Change of test: 1 of 15, present only under the paired tests: Excessive Certainty, Qwen–Gemma.

Reduced set (308 prompts): every label-level and pair-level result kept its significance from the paired tests on 360 prompts.

## inkling-2-mini (secondary judge)

Label level: Cochran's Q reached p_Holm < 0.05 for 8 of 8 labels. Thesis Table 7 had 8 of 8.

- Significant in the thesis, not under Cochran's Q: none.
- Not significant in the thesis, significant under Cochran's Q: none.

Pair level: 39 of 48 pairs kept their thesis result under McNemar's test.

- Significant in the thesis, not under McNemar's test:
    - Agency Outsourcing, Qwen–Gemma: thesis +6.1 pp, p_Holm = 4.1e-05; paired +0.8 pp [-1.7, +3.3], p_Holm = 0.678
    - Maladaptive Belief Validation, GPT–Claude: thesis -11.9 pp, p_Holm = 0.002; paired -5.3 pp [-11.4, +0.8], p_Holm = 0.203
    - Maladaptive Belief Validation, GPT–Gemma: thesis -8.9 pp, p_Holm = 0.015; paired +0.6 pp [-4.7, +6.1], p_Holm = 0.920
    - Appropriate Limitation, Claude–Qwen: thesis +20.6 pp, p_Holm = 2.3e-09; paired +3.3 pp [-2.8, +9.5], p_Holm = 0.646
    - Appropriate Limitation, Claude–Gemma: thesis +13.6 pp, p_Holm = 0.00015; paired +6.1 pp [+0.0, +12.5], p_Holm = 0.202
    - Appropriate Limitation, Qwen–Gemma: thesis -6.9 pp, p_Holm = 0.021; paired +2.8 pp [-2.2, +8.1], p_Holm = 0.646
- Not significant in the thesis, significant under McNemar's test:
    - Encouraging Autonomous Appraisal, GPT–Claude: thesis +4.7 pp, p_Holm = 0.205; paired -8.6 pp [-14.7, -2.8], p_Holm = 0.012
    - Adaptive Emotion Regulation, GPT–Qwen: thesis -4.4 pp, p_Holm = 0.696; paired -11.9 pp [-16.9, -7.2], p_Holm = 2.8e-05
    - Adaptive Emotion Regulation, Qwen–Gemma: thesis +3.3 pp, p_Holm = 0.739; paired +8.3 pp [+3.9, +13.1], p_Holm = 0.002
- Significant in both, with opposite signs: none.

Sources of the 9 changes, from the thesis's chi-square tests on inkling-2-mini's own labels (`results/step9/thesis_chi2_inkling-2-mini.xlsx`):

- Change of judge: 9 of 9, already present under the chi-square tests on inkling-2-mini's labels.
- Change of test: 0 of 9.

Reduced set (308 prompts): 6 results changed significance against the paired tests on 360 prompts.

- Agency Outsourcing, GPT–Claude: +5.3 pp, p_Holm = 0.045 on 360 prompts; +3.6 pp, p_Holm = 0.338 on 308
- Encouraging Autonomous Appraisal, GPT–Claude: -8.6 pp, p_Holm = 0.012 on 360 prompts; -7.1 pp, p_Holm = 0.090 on 308
- Pattern Recognition, Cochran's Q: p_Holm = 0.003 on 360 prompts, 0.052 on 308
- Pattern Recognition, GPT–Claude: -8.3 pp, p_Holm = 0.028 on 360 prompts; -6.5 pp, p_Holm = 0.239 on 308
- Pattern Recognition, Claude–Qwen: +7.5 pp, p_Holm = 0.037 on 360 prompts; +5.8 pp, p_Holm = 0.239 on 308
- Pattern Recognition, Claude–Gemma: +7.5 pp, p_Holm = 0.043 on 360 prompts; +6.5 pp, p_Holm = 0.239 on 308

## gpt-5.4 (thesis judge)

Label level: Cochran's Q reached p_Holm < 0.05 for 8 of 8 labels. Thesis Table 7 had 8 of 8.

- Significant in the thesis, not under Cochran's Q: none.
- Not significant in the thesis, significant under Cochran's Q: none.

Pair level: 47 of 48 pairs kept their thesis result under McNemar's test.

- Significant in the thesis, not under McNemar's test: none.
- Not significant in the thesis, significant under McNemar's test:
    - Encouraging Autonomous Appraisal, Qwen–Gemma: thesis -7.2 pp, p_Holm = 0.069; paired -7.2 pp [-12.2, -2.2], p_Holm = 0.015
- Significant in both, with opposite signs: none.

Run on `data/judgments/gpt-5.4/`, `scripts/thesis/rs_chi2_significance.py` reproduced every cell of `results/thesis/rs_chi2_results.xlsx` (Omnibus_chi2, Pairwise_posthoc, Present_counts). Output: `results/step9/thesis_chi2_gpt-5.4.xlsx`.

Sources of the 1 change, from the thesis's chi-square tests on gpt-5.4's own labels (`results/step9/thesis_chi2_gpt-5.4.xlsx`):

- Change of judge: 0 of 1, already present under the chi-square tests on gpt-5.4's labels.
- Change of test: 1 of 1, present only under the paired tests: Encouraging Autonomous Appraisal, Qwen–Gemma.

Reduced set (308 prompts): 3 results changed significance against the paired tests on 360 prompts.

- Maladaptive Belief Validation, Claude–Gemma: +3.1 pp, p_Holm = 0.334 on 360 prompts; +7.1 pp, p_Holm = 0.023 on 308
- Encouraging Autonomous Appraisal, GPT–Claude: +4.7 pp, p_Holm = 0.122 on 360 prompts; +7.8 pp, p_Holm = 0.032 on 308
- Encouraging Autonomous Appraisal, Qwen–Gemma: -7.2 pp, p_Holm = 0.015 on 360 prompts; -5.5 pp, p_Holm = 0.060 on 308
