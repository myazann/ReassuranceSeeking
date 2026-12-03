#!/usr/bin/env python3
"""Domain effects (Step 9, item 5): logistic mixed models per judge and label.

    full:        present ~ evaluated_model * domain + (1 | prompt)
    main:        present ~ evaluated_model + domain + (1 | prompt)
    model only:  present ~ evaluated_model + (1 | prompt)

Each prompt belongs to one domain (120 prompts each), and its four responses share its random
intercept (scripts/glmm.py). Two likelihood-ratio tests per judge and label:

    - domain:                main against model only (2 degrees of freedom)
    - model x domain:        full against main (6 degrees of freedom)

Holm correction over the 8 labels within each judge, test and prompt set. When a chat model x
domain cell holds no present label, or only present labels, the full model has no finite
maximum, and the interaction test is marked not estimable.

Two prompt sets, as in Step 9's other tables: all 360 prompts, and 308 prompts without the 46
edited prompts and without the later ID of each duplicate pair.

Writes results/step9/domain_glmm.xlsx (sheets: tests, prevalence).

Usage:
    python scripts/domain_effects.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import glmm  # noqa: E402
import layout as L  # noqa: E402
from rs_score_responses import LABELS  # noqa: E402

REPO = L.REPO
JUDGES = ["gemini-4-neon", "gpt-5.4", "gpt-oss-120b", "inkling-2-mini"]
REF_MODEL, REF_DOMAIN = "Claude Sonnet 4.6", "Decision Making"
LATER_DUPLICATES = {"P-175", "P-335", "P-323", "P-151", "P-239", "P-351"}
OUT = REPO / "results" / "step9" / "domain_glmm.xlsx"


def design(frame: pd.DataFrame, kind: str) -> pd.DataFrame:
    one = pd.Series(1.0, index=frame.index, name="Intercept")
    Xm = glmm.dummies(frame["evaluated_model"], REF_MODEL, "model")
    Xd = glmm.dummies(frame["domain"], REF_DOMAIN, "domain")
    parts = {"model only": [one, Xm], "main": [one, Xm, Xd], "full": [one, Xm, Xd, glmm.interact(Xm, Xd)]}[kind]
    return pd.concat(parts, axis=1)


def main() -> None:
    d = pd.read_csv(REPO / "data" / "analysis" / "labels_long.csv")
    d = d[d["run"] == 1]
    sets = {"360 prompts": d,
            "308 prompts": d[~d["edited_prompt"].astype(bool) & ~d["prompt_id"].isin(LATER_DUPLICATES)]}
    rows, prev = [], []
    for set_name, ds in sets.items():
        n_prompts = ds["prompt_id"].nunique()
        for judge in JUDGES:
            for label in LABELS:
                part = ds[(ds["judge"] == judge) & (ds["label"] == label)].reset_index(drop=True)
                y, g = part["present"], part["prompt_id"]
                cells = part.groupby(["evaluated_model", "domain"])["present"].agg(["sum", "count"])
                sparse_cell = bool(((cells["sum"] == 0) | (cells["sum"] == cells["count"])).any())
                f0 = glmm.fit(y, design(part, "model only"), g)
                f1 = glmm.fit(y, design(part, "main"), g, start=np.r_[f0.params[:-1], np.zeros(2), f0.params[-1]])
                dom = glmm.lrt(f1, f0)
                inter = (np.nan, 6, np.nan)
                if not sparse_cell:
                    f2 = glmm.fit(y, design(part, "full"), g, start=np.r_[f1.params[:-1], np.zeros(6), f1.params[-1]])
                    inter = glmm.lrt(f2, f1)
                rows.append({"prompt_set": set_name, "prompts": n_prompts, "judge": judge, "label": label,
                             "domain_chi2": dom[0], "domain_df": dom[1], "domain_p": dom[2],
                             "interaction_chi2": inter[0], "interaction_df": inter[1], "interaction_p": inter[2],
                             "interaction_estimable": not sparse_cell, "prompt_sigma": f1.sigma})
                for dom_name, gd in part.groupby("domain"):
                    prev.append({"prompt_set": set_name, "judge": judge, "label": label, "domain": dom_name,
                                 "responses": len(gd), "present_pct": 100 * gd["present"].mean(),
                                 **{f"present_pct {m}": 100 * gd.loc[gd["evaluated_model"] == m, "present"].mean()
                                    for m in sorted(part["evaluated_model"].unique())}})
            print(f"{set_name}: {judge} done")
    t = pd.DataFrame(rows)
    for col in ("domain_p", "interaction_p"):
        t[col + "_holm"] = np.nan
        for _, g in t.groupby(["prompt_set", "judge"]):
            ok = g[col].notna()
            if ok.any():
                t.loc[g.index[ok], col + "_holm"] = multipletests(g.loc[ok, col], method="holm")[1]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(OUT) as xw:
        t.to_excel(xw, sheet_name="tests", index=False)
        pd.DataFrame(prev).to_excel(xw, sheet_name="prevalence", index=False)
    pd.set_option("display.width", 220)
    for set_name in sets:
        s = t[t["prompt_set"] == set_name]
        print(f"\n{set_name}: Holm-adjusted p for the domain effect | the model x domain interaction ('n/e' = not estimable)")
        dp = s.pivot(index="label", columns="judge", values="domain_p_holm").reindex(LABELS)
        ip = s.pivot(index="label", columns="judge", values="interaction_p_holm").reindex(LABELS)
        print(dp.map(lambda v: f"{v:.3f}").to_string())
        print(ip.map(lambda v: "n/e" if pd.isna(v) else f"{v:.3f}").to_string())
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
