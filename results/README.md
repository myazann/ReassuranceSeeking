# results/

Reports, tables and figures, by plan step. The table names the script that wrote each one.

| Path | Contents | Written by |
|---|---|---|
| `qc_{gptoss,inkling-2-mini}.md` | Quality checks 1–5 per open judge, on the thesis set | `scripts/qc_scores.py` |
| `qc_gemini-4-neon.md` | Quality checks 1–4 on Gemini 4 Neon's labels; check 5 has not run for Neon | `scripts/qc_scores.py` |
| `qc_{gptoss,inkling-2-mini,gemini-4-neon}_ungrounded.csv` | Evidence quotes that failed the grounding check, with their missing pieces | `scripts/qc_scores.py` |
| `retest.xlsx` | Step 6: each judge's run 1 against run 2 on the 100 retest responses, per label | `scripts/judge_agreement.py` |
| `step8/` | Step 8: `agreement.xlsx` (six judge pairs, per label and chat model), `self_preference.xlsx`, and `README.md` with the summary and a draft for the Results section | `scripts/judge_agreement.py`, `scripts/self_preference.py` |
| `step9/` | Step 9: per judge, Table 6 and the paired tests (`paired_tests_<judge>.xlsx`), the thesis's chi-square tests rerun (`thesis_chi2_<judge>.xlsx`), the domain models (`domain_glmm.xlsx`), and `significance_vs_thesis.md` | `scripts/paired_tests.py`, `scripts/domain_effects.py` |
| `step10/` | Step 10: `agreement.json` (every pair of annotators and judges, per label and as means over the eight labels, with intervals; read by the agreement page) and `agreement_pairs.csv` (one row per pair and label). Annotators appear only as Annotator 1, 2, 3 | `scripts/human_agreement.py` |
| `figures/` | Figures 2–5 per judge, PNG at 300 dpi and PDF; Neon's are the main text's | `scripts/plot_figures.py` |
| `qc_disagreements/` | Check 5: blind case packets, their key, the readings, and the sort of GPT-5.4's `maladaptive_belief_validation` quotes | Step 5 |
| `thesis/rs_chi2_results.xlsx` | Thesis chi-square output | thesis repo |
