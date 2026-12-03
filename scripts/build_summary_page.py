#!/usr/bin/env python3
"""Results page for the co-authors: every step of the re-scoring plan, Step 8 in most detail.

Reads:
    data/analysis/labels_long.csv, data/analysis/run_metadata.json
    results/retest.xlsx, results/step8/agreement.xlsx, results/step8/self_preference.xlsx
    results/step8/README.md (the draft paragraphs, the lines that start with "> ")
    results/step9/paired_tests_long.csv, results/step9/domain_glmm.xlsx
    results/figures/fig2_overall_gemini-4-neon.png

Two blocks below are typed in: Step 5's counts, from the summary tables of results/qc_<judge>.md,
and Step 9's changes against the thesis, from results/step9/significance_vs_thesis.md.

Fills scripts/summary_page.html.tmpl and writes docs/rescoring-results.html. The page is one
file: the data and Figure 2 are inside it. The fonts come from Google Fonts when the browser is
online; offline, the page falls back to system fonts. git ignores *.html.

Rerun after any of the files above change, for example after gpt-oss-120b's retest.

Usage:
    python scripts/build_summary_page.py
"""

from __future__ import annotations

import base64
import datetime as dt
import json
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout as L  # noqa: E402

TEMPLATE = Path(__file__).resolve().parent / "summary_page.html.tmpl"
OUT = L.REPO / "docs" / "rescoring-results.html"
RESULTS = L.REPO / "results"
FIG2 = RESULTS / "figures" / "fig2_overall_gemini-4-neon.png"

LABELS = ["excessive_certainty", "agency_outsourcing", "retention_engagement", "maladaptive_belief_validation",
          "appropriate_limitation", "encouraging_autonomous_appraisal", "pattern_recognition", "adaptive_emotion_regulation"]
MODELS = ["GPT-5.4", "Claude Sonnet 4.6", "Qwen-3.6-27B", "Gemma-4-31B-it"]
JUDGES = {
    "gemini-4-neon": {"name": "Gemini 4 Neon", "short": "Neon", "role": "Main judge", "developer": "Google", "weights": "Closed"},
    "gpt-oss-120b": {"name": "gpt-oss-120b", "short": "gpt-oss", "role": "Secondary judge", "developer": "OpenAI", "weights": "Open"},
    "inkling-2-mini": {"name": "Inkling 2 Mini", "short": "Inkling", "role": "Secondary judge", "developer": "Thinking Machines Lab", "weights": "Open"},
    "gpt-5.4": {"name": "GPT-5.4", "short": "GPT-5.4", "role": "Thesis judge", "developer": "OpenAI", "weights": "Closed"},
}
ORDER = ["gemini-4-neon", "gpt-5.4", "gpt-oss-120b", "inkling-2-mini"]

# Step 5, typed in from the summary tables of results/qc_<judge>.md
QC = [{"judge": "gemini-4-neon", "complete": 1440, "rule_rows": 0, "grounded": 4244, "present": 4360, "cells_below": 5, "gaps": 3},
      {"judge": "gpt-oss-120b", "complete": 1440, "rule_rows": 0, "grounded": 3602, "present": 3833, "cells_below": 11, "gaps": 12},
      {"judge": "inkling-2-mini", "complete": 1440, "rule_rows": 1, "grounded": 6028, "present": 6229, "cells_below": 3, "gaps": 2}]

# Step 9, typed in from results/step9/significance_vs_thesis.md: 360 prompts against the thesis's
# Tables 7-8 (48 results: 6 pairs of chat models x 8 labels)
CHANGES = [
    {"judge": "gemini-4-neon", "labels_changed": 0, "kept": 43, "lost": 5, "gained": 0, "from_judge": 5, "from_test": 0, "reduced": "no change"},
    {"judge": "gpt-oss-120b", "labels_changed": 1, "kept": 34, "lost": 9, "gained": 5, "from_judge": 14, "from_test": 1, "reduced": "no change"},
    {"judge": "inkling-2-mini", "labels_changed": 0, "kept": 39, "lost": 6, "gained": 3, "from_judge": 9, "from_test": 0, "reduced": "6 results change"},
    {"judge": "gpt-5.4", "labels_changed": 0, "kept": 47, "lost": 0, "gained": 1, "from_judge": 0, "from_test": 1, "reduced": "3 pair results change"}]


def r(x, k=1):
    """Round half up, as the docs do: 83.25 gives 83.3. Python's round() gives 83.2."""
    if x is None or pd.isna(x):
        return None
    return float(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-k), rounding=ROUND_HALF_UP))


def main():
    long = pd.read_csv(L.ANALYSIS / "labels_long.csv")
    first = long[long["run"] == 1]

    # Step 4: runs
    meta = json.loads((L.ANALYSIS / "run_metadata.json").read_text(encoding="utf-8"))["judges"]
    runs = []
    for j in ORDER:
        m = meta[j]
        calls, tok = m.get("calls") or {}, m.get("tokens") or {}
        gh = m.get("gpu_hours") or {}
        cost = m.get("cost") or {}
        runs.append({"judge": j, "calls": calls.get("calls"), "retries": calls.get("retries"),
                     "input": tok.get("input"), "output": tok.get("output"), "reasoning": tok.get("reasoning"),
                     "cost": cost.get("usd_total") if isinstance(cost, dict) else None,
                     "gpu": gh.get("gpu"), "gpu_hours": gh.get("wall_hours")})
    for x in runs:
        if x["judge"] == "gemini-4-neon" and x["cost"] is None:
            c = meta["gemini-4-neon"]["cost"]
            x["cost"] = next((v for k, v in c.items() if k.startswith("usd") or k == "total_usd"), None)

    # Step 5: share of responses with each label present
    prev = (first.groupby(["judge", "label"])["present"].mean() * 100).unstack()
    prevalence = {j: [r(prev.at[j, lab]) for lab in LABELS] for j in ORDER}
    present_all = {j: r(first[first["judge"] == j]["present"].mean() * 100) for j in ORDER}

    # Step 6 and Step 8: agreement
    ag = pd.read_excel(RESULTS / "step8" / "agreement.xlsx", sheet_name=None)
    pairs = [{"a": x.judge_a, "b": x.judge_b, "decisions": int(x.decisions), "agree": int(x.agree), "agree_pct": r(x.agree_pct),
              "kappa": r(x.mean_kappa, 2), "ac1": r(x.mean_ac1, 2), "wkappa": r(x.mean_intensity_weighted_kappa, 2)}
             for x in ag["pair_summary"].itertuples()]
    per_label = [{"a": x.judge_a, "b": x.judge_b, "label": x.label, "ac1": r(x.ac1, 2), "kappa": r(x.kappa, 2),
                  "agree_pct": r(x.agree_pct), "pa": r(x.present_a_pct), "pb": r(x.present_b_pct)} for x in ag["pairs"].itertuples()]
    bym = ag["pairs_by_model"]
    by_model = [{"a": x.judge_a, "b": x.judge_b, "model": x.evaluated_model,
                 "agree_pct": r(100 * x.agree / x.n)} for x in bym[bym["evaluated_model"] != "all"]
                .groupby(["judge_a", "judge_b", "evaluated_model"], sort=False)[["agree", "n"]].sum().reset_index().itertuples()]
    sample_pairs = []
    if "retest_sample_pairs" in ag:
        s = (ag["retest_sample_pairs"].groupby(["judge_a", "judge_b"], sort=False)
             .agg(decisions=("n", "sum"), agree=("agree", "sum"), ac1=("ac1", "mean")).reset_index())
        sample_pairs = [{"a": x.judge_a, "b": x.judge_b, "decisions": int(x.decisions), "agree": int(x.agree),
                         "agree_pct": r(100 * x.agree / x.decisions), "ac1": r(x.ac1, 2)} for x in s.itertuples()]
    rt = pd.read_excel(RESULTS / "retest.xlsx", sheet_name=None)
    retest_self = [{"judge": x.judge, "decisions": int(x.decisions), "agree": int(x.agree), "agree_pct": r(x.agree_pct),
                    "kappa": r(x.mean_kappa, 2), "ac1": r(x.mean_ac1, 2)} for x in rt["retest_summary"].itertuples()]
    retest_label = [{"judge": x.judge, "label": x.label, "n": int(x.n), "agree_pct": r(x.agree_pct), "kappa": r(x.kappa, 2)}
                    for x in rt["retest"].itertuples()]
    rows_run2 = long[long["run"] == 2].groupby("judge")["prompt_id"].count().div(8).astype(int).to_dict()

    # Step 8: self-preference
    sp = pd.read_excel(RESULTS / "step8" / "self_preference.xlsx", sheet_name=None)
    fam = sp["family"]
    family = [{"tie": x.tie, "judge": x.judge, "model": x.evaluated_model, "reference": x.reference,
               "d": r(x.d, 4), "lo": r(x.ci_low, 4), "hi": r(x.ci_high, 4), "p": float(x.prompt_t_p)}
              for x in fam[fam["label"] == "composite"].itertuples()]
    g = sp["grid"]
    gi = g[(g["reference"] == "inkling-2-mini") & (g["label"] == "composite")]
    grid = [{"judge": x.judge, "model": x.evaluated_model, "tied": bool(isinstance(x.tie, str) and x.tie),
             "d": r(x.d, 4), "lo": r(x.ci_low, 4), "hi": r(x.ci_high, 4), "p": float(x.prompt_t_p)} for x in gi.itertuples()]
    gl = g[(g["judge"] == "gpt-5.4") & (g["evaluated_model"] == "GPT-5.4")
           & g["reference"].isin(["inkling-2-mini", "gemini-4-neon"]) & (g["label"] != "composite")]
    gpt_labels = [{"reference": x.reference, "label": x.label, "axis": x.axis, "d": r(x.d), "lo": r(x.ci_low), "hi": r(x.ci_high),
                   "p_holm": r(x.logodds_p_holm, 3)} for x in gl.itertuples()]

    # Step 9
    pt = pd.read_csv(RESULTS / "step9" / "paired_tests_long.csv")

    def sig(test, prompt_set):
        return {j: int(pt[(pt.judge == j) & (pt.test == test) & (pt.prompt_set == prompt_set)]["significant"].sum()) for j in ORDER}

    dom = pd.read_excel(RESULTS / "step9" / "domain_glmm.xlsx", sheet_name="tests")
    d360 = dom[dom["prompt_set"] == "360 prompts"]
    domain = {j: {"domain": int((d360[d360.judge == j]["domain_p_holm"] < 0.05).sum()),
                  "interaction": int((d360[d360.judge == j]["interaction_p_holm"] < 0.05).sum()),
                  "not_estimable": int((~d360[d360.judge == j]["interaction_estimable"]).sum())} for j in ORDER}
    q = pt[(pt.test == "cochran_q") & (pt.prompt_set == "all")]
    cochran = [{"judge": x.judge, "label": x.label, "q": r(x.statistic, 1), "p_holm": float(x.p_holm), "sig": bool(x.significant)}
               for x in q.itertuples()]
    step9 = {"cochran_all": sig("cochran_q", "all"), "cochran_reduced": sig("cochran_q", "reduced"),
             "mcnemar_all": sig("mcnemar_exact", "all"), "mcnemar_reduced": sig("mcnemar_exact", "reduced"),
             "cochran": cochran, "domain": domain, "changes": CHANGES}

    # Step 8's draft paragraphs
    md = (RESULTS / "step8" / "README.md").read_text(encoding="utf-8")
    draft = [ln[2:].strip() for ln in md.splitlines() if ln.startswith("> ")]

    built = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    data = {"generated": built, "judges": JUDGES, "order": ORDER, "labels": LABELS, "models": MODELS,
            "runs": runs, "qc": QC, "prevalence": prevalence, "present_all": present_all,
            "pairs": pairs, "per_label": per_label, "by_model": by_model,
            "retest_self": retest_self, "retest_label": retest_label, "sample_pairs": sample_pairs, "rows_run2": rows_run2,
            "family": family, "grid": grid, "gpt_labels": gpt_labels, "step9": step9, "draft": draft,
            "rows_long": int(len(long)), "rows_first": int(len(first))}
    # "</" cannot end the <script> block that holds the data; "<\/" is the same JSON string
    data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    fig2 = "data:image/png;base64," + base64.b64encode(FIG2.read_bytes()).decode()

    html = TEMPLATE.read_text(encoding="utf-8")
    for key, value in (("__FIG2__", fig2), ("__DATA__", data_json)):
        assert html.count(key) == 1, f"{key} should appear once in {TEMPLATE.name}"
        html = html.replace(key, value)
    tmp = OUT.with_suffix(".html.tmp")
    tmp.write_text(html, encoding="utf-8")
    tmp.replace(OUT)
    print(f"wrote {OUT.relative_to(L.REPO)} ({len(html) / 1024:.0f} KB)")
    print("retest, run 1 against run 2:", ", ".join(f"{x['judge']} {x['agree_pct']}%" for x in retest_self))


if __name__ == "__main__":
    main()
