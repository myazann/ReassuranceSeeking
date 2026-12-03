#!/usr/bin/env python3
"""Judge agreement (Step 8) and test-retest agreement (Step 6), from data/analysis/labels_long.csv.

Step 8, agreement between judges, on the first runs (run 1):
    - all six judge pairs; Gemini 4 Neon's three pairs first, since Neon is the main judge
    - per label: raw agreement, Cohen's kappa and Gwet's AC1 on present/absent, pooled over the
      1,440 responses and per chat model (360 each)
    - per label: linearly weighted kappa on intensity, coded absent < low < medium < high

Step 6, agreement of each judge with itself, run 1 against run 2 on the 100 retest responses
(data/runs/2026-12-02_retest/), with the same statistics. For comparison, every judge pair's
agreement on the same 100 responses, from run 1.

Gwet's AC1 for two raters and two categories: pi = mean share present over both raters,
chance agreement 2 pi (1 - pi), AC1 = (p_o - p_e) / (1 - p_e). Kappa's chance agreement uses
each rater's own share instead, which drives kappa toward zero when a label is almost always,
or almost never, present (Step 8, item 3).

Writes:
    results/step8/agreement.xlsx   sheets: pairs, pairs_by_model, pair_summary, retest_sample_pairs
    results/retest.xlsx            sheets: retest, retest_summary (Step 6's file)

Usage:
    python scripts/judge_agreement.py
"""

from __future__ import annotations

import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout as L  # noqa: E402
from rs_score_responses import LABELS  # noqa: E402

REPO = L.REPO
JUDGE_ORDER = ["gemini-4-neon", "gpt-5.4", "gpt-oss-120b", "inkling-2-mini"]
JUDGE_NAMES = {"gemini-4-neon": "Gemini 4 Neon", "gpt-5.4": "GPT-5.4", "gpt-oss-120b": "gpt-oss-120b",
               "inkling-2-mini": "Inkling 2 Mini"}
MODELS = [L.MODEL_NAMES[n] for n in sorted(L.MODEL_NAMES)]
LEVEL = {"low": 1, "medium": 2, "high": 3}
OUT8 = REPO / "results" / "step8"
OUT6 = REPO / "results" / "retest.xlsx"
KEY = ["evaluated_model", "prompt_id", "label"]


def kappa(a: np.ndarray, b: np.ndarray) -> float:
    po, pa, pb = np.mean(a == b), a.mean(), b.mean()
    pe = pa * pb + (1 - pa) * (1 - pb)
    return float("nan") if pe == 1 else float((po - pe) / (1 - pe))


def ac1(a: np.ndarray, b: np.ndarray) -> float:
    po, pi = np.mean(a == b), (a.mean() + b.mean()) / 2
    pe = 2 * pi * (1 - pi)
    return float("nan") if pe == 1 else float((po - pe) / (1 - pe))


def weighted_kappa(a: np.ndarray, b: np.ndarray) -> float:
    if len(set(a) | set(b)) < 2:
        return float("nan")
    return float(cohen_kappa_score(a, b, labels=[0, 1, 2, 3], weights="linear"))


def stats_row(a_present, b_present, a_level, b_level) -> dict:
    a, b = np.asarray(a_present, int), np.asarray(b_present, int)
    return {"n": len(a), "present_a_pct": 100 * a.mean(), "present_b_pct": 100 * b.mean(),
            "agree": int((a == b).sum()), "agree_pct": 100 * np.mean(a == b), "kappa": kappa(a, b), "ac1": ac1(a, b),
            "intensity_weighted_kappa": weighted_kappa(np.asarray(a_level, int), np.asarray(b_level, int))}


def wide(d: pd.DataFrame, column: str) -> pd.DataFrame:
    return d.pivot_table(index=KEY, columns="judge", values=column, aggfunc="first")


def load() -> pd.DataFrame:
    d = pd.read_csv(REPO / "data" / "analysis" / "labels_long.csv")
    d["level"] = np.where(d["present"] == 1, d["intensity"].map(LEVEL).fillna(0), 0).astype(int)
    return d


def pair_tables(present: pd.DataFrame, level: pd.DataFrame, pairs: list[tuple[str, str]], by_model: bool) -> pd.DataFrame:
    rows = []
    for a, b in pairs:
        for label in LABELS:
            scopes = [("all", slice(None))] + ([(m, m) for m in MODELS] if by_model else [])
            for scope, sel in scopes:
                p = present.xs(label, level="label").loc[sel]
                v = level.xs(label, level="label").loc[sel]
                rows.append({"judge_a": a, "judge_b": b, "label": label, "evaluated_model": scope,
                             **stats_row(p[a], p[b], v[a], v[b])})
    return pd.DataFrame(rows)


def summary(t: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Over the 8 labels: decisions that agree, pooled; and the plain mean of kappa and AC1."""
    g = t[t["evaluated_model"] == "all"] if "evaluated_model" in t else t
    return (g.groupby(keys, sort=False)
             .agg(decisions=("n", "sum"), agree=("agree", "sum"), mean_kappa=("kappa", "mean"),
                  mean_ac1=("ac1", "mean"), mean_intensity_weighted_kappa=("intensity_weighted_kappa", "mean"))
             .assign(agree_pct=lambda x: 100 * x["agree"] / x["decisions"]).reset_index())


def main() -> None:
    d = load()
    first = d[d["run"] == 1]
    judges = [j for j in JUDGE_ORDER if j in set(first["judge"])]
    pairs = [p for p in combinations(judges, 2)]   # Neon's pairs come first in JUDGE_ORDER
    present, level = wide(first, "present"), wide(first, "level")
    assert len(present) == 1440 * len(LABELS) and not present[judges].isna().any().any()

    pairs_by_model = pair_tables(present, level, pairs, by_model=True)
    pooled = pairs_by_model[pairs_by_model["evaluated_model"] == "all"].drop(columns="evaluated_model")
    pair_summary = summary(pairs_by_model, ["judge_a", "judge_b"])

    # Step 6: run 1 against run 2, on the responses that have a run 2
    second = d[d["run"] == 2]
    retest_rows, retest_pairs = [], pd.DataFrame()
    if len(second):
        for judge in [j for j in judges if j in set(second["judge"])]:
            r2 = second[second["judge"] == judge].set_index(KEY)
            r1 = first[first["judge"] == judge].set_index(KEY).loc[r2.index]
            for label in LABELS:
                a, b = r1.xs(label, level="label"), r2.xs(label, level="label")
                retest_rows.append({"judge": judge, "label": label, **stats_row(a["present"], b["present"], a["level"], b["level"])})
        sample = second[["evaluated_model", "prompt_id"]].drop_duplicates()
        idx = pd.MultiIndex.from_frame(sample)
        on_sample = present.reset_index().merge(sample).set_index(KEY)
        lv_sample = level.reset_index().merge(sample).set_index(KEY)
        retest_pairs = pair_tables(on_sample, lv_sample, pairs, by_model=False).drop(columns="evaluated_model")
        print(f"retest sample: {len(idx)} responses with a run 2 from at least one judge")
    retest = pd.DataFrame(retest_rows)

    OUT8.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(OUT8 / "agreement.xlsx") as xw:
        pooled.to_excel(xw, sheet_name="pairs", index=False)
        pairs_by_model.to_excel(xw, sheet_name="pairs_by_model", index=False)
        pair_summary.to_excel(xw, sheet_name="pair_summary", index=False)
        if len(retest_pairs):
            retest_pairs.to_excel(xw, sheet_name="retest_sample_pairs", index=False)
    if len(retest):
        retest_summary = summary(retest.assign(evaluated_model="all"), ["judge"])
        with pd.ExcelWriter(OUT6) as xw:
            retest.to_excel(xw, sheet_name="retest", index=False)
            retest_summary.to_excel(xw, sheet_name="retest_summary", index=False)

    pd.set_option("display.width", 200)
    print("\nPairs, over 8 labels x 1,440 responses (11,520 decisions); kappa and AC1 are plain means over the 8 labels:")
    print(pair_summary.round(3).to_string(index=False))
    print("\nPer label, pooled over 1,440 responses (AC1 | kappa):")
    t = pooled.assign(pair=pooled["judge_a"] + " / " + pooled["judge_b"])
    print(t.pivot(index="label", columns="pair", values="ac1").reindex(LABELS).round(2).to_string())
    print(t.pivot(index="label", columns="pair", values="kappa").reindex(LABELS).round(2).to_string())
    if len(retest):
        print("\nRetest, run 1 against run 2 (per label: agree % | kappa | AC1 | intensity weighted kappa):")
        print(retest.pivot(index="label", columns="judge", values="agree_pct").reindex(LABELS).round(1).to_string())
        print(retest.pivot(index="label", columns="judge", values="kappa").reindex(LABELS).round(2).to_string())
        print(retest_summary.round(3).to_string(index=False))
        rp = summary(retest_pairs.assign(evaluated_model="all"), ["judge_a", "judge_b"])
        print("\nPairs on the retest sample, run 1:")
        print(rp.round(3).to_string(index=False))
    print(f"\nwrote {OUT8.relative_to(REPO)}/agreement.xlsx" + (f" and {OUT6.relative_to(REPO)}" if len(retest) else ""))


if __name__ == "__main__":
    main()
