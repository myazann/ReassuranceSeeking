#!/usr/bin/env python3
"""Self-preference (Step 8): does a judge rate its own developer's chat model more kindly?

For a judge J, a reference judge R, a chat model M and a label:

    d = [rate_J(M) - rate_R(M)] - [rate_J(others) - rate_R(others)]

rate_X(M) is the share of M's 360 responses that judge X marks present. "others" pools the other
three chat models' 1,080 responses. d is in percentage points. A judge that favours M's
responses marks reinforcing labels less often on them (d < 0) and boundary labels more often
(d > 0).

Pairs with a tie (FAMILY): GPT-5.4 on GPT-5.4 (self-preference), gpt-oss-120b on GPT-5.4 (OpenAI
family), Gemini 4 Neon on Gemma-4-31B-it (Google family). The plan's reference is Inkling 2 Mini,
which has no tie to any chat model. Each pair is also measured against every other judge without
a tie to it (UNTIED), because d moves with R as much as with J. The grid sheet gives d for every
ordered judge pair and chat model, so tied pairs can be read against untied ones.

Composite: per response, boundary labels present minus reinforcing labels present (-4 to +4).
Its d favours M when positive.

Inference, per (J, R, M) and label or composite:
    - 95% percentile interval from 2,000 bootstrap resamples of the 360 prompts (seed 20261202).
      A resampled prompt brings its four responses and every judge's labels on them.
    - Prompt-level t test: d equals the mean over prompts of one contrast per prompt,
      (x_J,M - x_R,M) - mean over the other models of (x_J,m - x_R,m). Prompts are independent,
      so a one-sample t test on the 360 contrasts tests d (359 degrees of freedom).
    - Labels only, the plan's formal test: a logistic mixed model per label,
      present ~ judge * evaluated_model + (1 | prompt), on all four judges' first runs
      (scripts/glmm.py; reference levels Inkling 2 Mini and Claude Sonnet 4.6). The contrast is d
      on the log-odds scale. Holm correction over the 8 labels within each (J, R, M).

A difference in percentage points depends on how close a rate sits to 0 or 100%. Where a chat
model's rate is near either end (excessive_certainty and agency_outsourcing on Qwen and Gemma,
retention_engagement on Qwen and Gemma), d and the log-odds contrast can disagree.

Writes results/step8/self_preference.xlsx (sheets: family, grid).

Usage:
    python scripts/self_preference.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import glmm  # noqa: E402
import layout as L  # noqa: E402
from rs_score_responses import LABELS  # noqa: E402

REPO = L.REPO
JUDGES = ["gemini-4-neon", "gpt-5.4", "gpt-oss-120b", "inkling-2-mini"]
PLAN_REFERENCE = "inkling-2-mini"
MODELS = [L.MODEL_NAMES[n] for n in sorted(L.MODEL_NAMES)]
REF_MODEL = "Claude Sonnet 4.6"
REINFORCING, BOUNDARY = LABELS[:4], LABELS[4:]
ITEMS = LABELS + ["composite"]
FAMILY = [("gpt-5.4", "GPT-5.4", "self-preference"), ("gpt-oss-120b", "GPT-5.4", "OpenAI family"),
          ("gemini-4-neon", "Gemma-4-31B-it", "Google family")]
DEVELOPER = {"gemini-4-neon": "Google", "gpt-5.4": "OpenAI", "gpt-oss-120b": "OpenAI", "inkling-2-mini": "Thinking Machines Lab",
             "GPT-5.4": "OpenAI", "Claude Sonnet 4.6": "Anthropic", "Qwen-3.6-27B": "Alibaba", "Gemma-4-31B-it": "Google"}
SEED, RESAMPLES = 20261202, 2000
OUT = REPO / "results" / "step8" / "self_preference.xlsx"


def untied(judge: str, model: str) -> list[str]:
    """Reference judges sharing a developer with neither the judge nor the chat model; the plan's first."""
    refs = [r for r in JUDGES if r != judge and DEVELOPER[r] not in (DEVELOPER[judge], DEVELOPER[model])]
    return sorted(refs, key=lambda r: r != PLAN_REFERENCE)


def did(x: np.ndarray, j: int, r: int) -> np.ndarray:
    """x[judge, model, ...] -> d[model, ...] for judge j against reference r."""
    diff = x[j] - x[r]
    return diff - (diff.sum(axis=0, keepdims=True) - diff) / (len(MODELS) - 1)


def weights(judge: str, model: str) -> dict[str, float]:
    """Log-odds contrast of a judge against Inkling 2 Mini (the GLMM's reference level) for model vs the rest."""
    if judge == PLAN_REFERENCE:
        return {}
    return {f"judge[{judge}]:model[{m}]": (1.0 if m == model else -1.0 / (len(MODELS) - 1))
            for m in MODELS if m != REF_MODEL}


def design(frame: pd.DataFrame) -> pd.DataFrame:
    Xj = glmm.dummies(frame["judge"], PLAN_REFERENCE, "judge")
    Xm = glmm.dummies(frame["evaluated_model"], REF_MODEL, "model")
    return pd.concat([pd.Series(1.0, index=frame.index, name="Intercept"), Xj, Xm, glmm.interact(Xj, Xm)], axis=1)


def main() -> None:
    d = pd.read_csv(REPO / "data" / "analysis" / "labels_long.csv")
    d = d[d["run"] == 1]
    prompts = sorted(d["prompt_id"].unique())
    assert len(prompts) == 360 and set(d["judge"]) == set(JUDGES)
    cube = (d.set_index(["judge", "evaluated_model", "prompt_id", "label"])["present"]
             .reindex(pd.MultiIndex.from_product([JUDGES, MODELS, prompts, LABELS])))
    assert not cube.isna().any()
    P = cube.to_numpy(dtype=float).reshape(len(JUDGES), len(MODELS), len(prompts), len(LABELS))
    S = P[..., [LABELS.index(l) for l in BOUNDARY]].sum(-1) - P[..., [LABELS.index(l) for l in REINFORCING]].sum(-1)
    X = np.concatenate([P, S[..., None]], axis=-1)          # (judge, model, prompt, item); item 8 = composite

    # point estimates, prompt-level contrasts and bootstrap, for every ordered judge pair
    rates = X.mean(axis=2)
    rng = np.random.default_rng(SEED)
    idx = [rng.integers(0, len(prompts), len(prompts)) for _ in range(RESAMPLES)]
    boot_rates = np.stack([X[:, :, i].mean(axis=2) for i in idx])   # (resample, judge, model, item)

    # the plan's formal test: one logistic mixed model per label
    fits = {}
    for label in LABELS:
        part = d[d["label"] == label].reset_index(drop=True)
        fits[label] = glmm.fit(part["present"], design(part), part["prompt_id"])
        print(f"fitted {label}: prompt sigma {fits[label].sigma:.2f}")

    rows = []
    for a, j in enumerate(JUDGES):
        for r_i, r in enumerate(JUDGES):
            if r == j:
                continue
            point = did(rates, a, r_i)                                    # (model, item)
            boot = np.stack([did(br, a, r_i) for br in boot_rates])       # (resample, model, item)
            lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
            contrast = did(X, a, r_i)                                     # (model, prompt, item): per-prompt contrast
            for b, m in enumerate(MODELS):
                tie = next((t for jj, mm, t in FAMILY if jj == j and mm == m), "")
                for k, item in enumerate(ITEMS):
                    axis = "composite" if item == "composite" else ("reinforcing" if item in REINFORCING else "boundary")
                    scale = 1.0 if item == "composite" else 100.0
                    c = contrast[b, :, k]
                    t_p = float(stats.ttest_1samp(c, 0.0).pvalue) if c.std() > 0 else float("nan")
                    dd = point[b, k] * scale
                    row = {"judge": j, "reference": r, "evaluated_model": m, "tie": tie,
                           "reference_untied": r in untied(j, m), "plan_reference": r == PLAN_REFERENCE,
                           "label": item, "axis": axis, "unit": "points (-4 to +4)" if item == "composite" else "pp",
                           "judge_on_M": rates[a, b, k] * scale, "reference_on_M": rates[r_i, b, k] * scale,
                           "judge_on_others": np.delete(rates[a, :, k], b).mean() * scale,
                           "reference_on_others": np.delete(rates[r_i, :, k], b).mean() * scale,
                           "d": dd, "ci_low": lo[b, k] * scale, "ci_high": hi[b, k] * scale,
                           "interval_excludes_0": bool(lo[b, k] > 0 or hi[b, k] < 0),
                           "direction": "none" if dd == 0 else ("favours M" if ((dd < 0) if axis == "reinforcing" else (dd > 0)) else "against M"),
                           "prompt_t_p": t_p}
                    if item != "composite":
                        w = {**weights(j, m)}
                        for name, wt in weights(r, m).items():
                            w[name] = w.get(name, 0.0) - wt
                        est, se, z, p = fits[item].contrast(w)
                        row.update({"logodds_contrast": est, "logodds_se": se, "logodds_p": p})
                    rows.append(row)
    grid = pd.DataFrame(rows)
    grid["logodds_p_holm"] = np.nan
    labels_only = grid[grid["label"] != "composite"]
    for _, g in labels_only.groupby(["judge", "reference", "evaluated_model"]):
        grid.loc[g.index, "logodds_p_holm"] = multipletests(g["logodds_p"], method="holm")[1]
    family = pd.concat([grid[(grid["judge"] == j) & (grid["evaluated_model"] == m) & grid["reference_untied"]]
                        for j, m, _ in FAMILY])
    family = family.assign(_o=family["reference"] != PLAN_REFERENCE).sort_values(["tie", "_o", "reference"], kind="stable").drop(columns="_o")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(OUT) as xw:
        family.to_excel(xw, sheet_name="family", index=False)
        grid.to_excel(xw, sheet_name="grid", index=False)

    pd.set_option("display.width", 230)
    cols = ["label", "d", "ci_low", "ci_high", "direction", "prompt_t_p", "logodds_contrast", "logodds_p_holm"]
    for j, m, tie in FAMILY:
        for r in untied(j, m):
            print(f"\n{tie}: {j} on {m}'s responses, against {r}{' (plan reference)' if r == PLAN_REFERENCE else ''}")
            g = family[(family["judge"] == j) & (family["evaluated_model"] == m) & (family["reference"] == r)]
            print(g[cols].round(3).to_string(index=False))
    c = grid[(grid["label"] == "composite") & (grid["reference"] == PLAN_REFERENCE)]
    print(f"\ncomposite d against {PLAN_REFERENCE}, every judge x chat model (points):")
    print(c.pivot(index="judge", columns="evaluated_model", values="d").round(3).to_string())
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
