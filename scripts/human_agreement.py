#!/usr/bin/env python3
"""Step 10: agreement among the annotators, and between each annotator and two judges.

Judges: Gemini 4 Neon, the paper's main judge, and GPT-5.4, the thesis's judge, on their main
runs (run 1 in data/analysis/labels_long.csv).

Reads:
    the annotation page's labels download, rs-step10_labels_<date>.csv (--labels; default: the
        newest such file in data/human/)
    data/human/sample.csv          the key: item ID -> prompt and chat model
    data/analysis/labels_long.csv  the judges' labels

Annotators: those with at least --min-items complete study items (default 1); the others are
counted and left out. Practice items are left out: they come from the edited prompts, which the
study set excludes. Annotators are numbered in the order they started the study items (their
earliest first_saved_at), so one who joins later comes last and the others keep their numbers.
The outputs name them only as "Annotator 1", "Annotator 2", ...; the console prints who is who.

Unit: one item (one reply). The page serves each annotator the 100 study items in an order of
their own, drawn at random, so the items an annotator has finished are a random subset of the
100. Every statistic is per pair of sources and per label, unweighted, over the items both
members of the pair labelled:
    two annotators         the items both labelled
    an annotator, a judge  the items the annotator labelled
    Neon and GPT-5.4       the 100 study items

Presence (absent against low, medium or high):
    agree          share of items with the same presence
    kappa          Cohen's kappa; undefined when both sources give one value on every item
    ac1            Gwet's AC1, as in scripts/judge_agreement.py
    first_only     items only the first source marked present; second_only the reverse
Intensity, coded absent 0 < low 1 < medium 2 < high 3:
    wk             linearly weighted kappa, as in Step 8
    gamma          Goodman-Kruskal gamma over item pairs: of the pairs of items that both sources
                   separate, the share ordered alike minus the share ordered the other way.
                   Pairs that either source ties drop out, so a level offset does not count.
    both_separate  share of all item pairs that both sources separate (gamma's base)
    exact          share of items with the same level
    diff           mean level, first minus second
Composite: boundary labels present minus reinforcing labels present, -4 to +4 (Step 8's
composite). Per pair: mean difference and Spearman's rho.
[lo, hi]: 95% percentile interval from resampling the pair's items, 2,000 draws. One draw
resamples the items once for all 8 labels, so the means over the labels take their intervals
from the same draws. An interval is left out when more than 5% of the draws are undefined.

Means over the 8 labels, per pair: agree and ac1 over all 8; kappa, wk and gamma over the labels
where they are defined (n_kappa, n_wk and n_gamma count them).

Per annotator, on the annotator's items, from one set of draws: the mean AC1 with each judge,
the judges' mean AC1 with each other on the same items, and Neon's minus GPT-5.4's; labels present
per item on each axis (reinforcing, boundary) for the annotator and each judge, and the composite.

Group: Krippendorff's alpha over the annotators per label, nominal on presence and ordinal on
intensity, over every item that two or more annotators labelled.

Reference (plan Step 10, analysis items 2, 3 and 5): the majority presence of the annotators, on
the items every annotator labelled; only with an odd number of annotators. Each judge against it,
per label, and the mean AC1 over the 8 labels with its interval.

Per chat model (analysis item 4, description only): for each pair with a judge, the decisions
that agree, and the presence only one source marked, per chat model.

Writes results/step10/agreement.json (read by scripts/build_agreement_page.py) and
results/step10/agreement_pairs.csv (one row per pair and label). Neither holds a name or a
rater ID.

Usage:
    python scripts/human_agreement.py --labels ~/Downloads/rs-step10_labels_2026-12-14.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout as L  # noqa: E402

LABELS = ["excessive_certainty", "agency_outsourcing", "retention_engagement", "maladaptive_belief_validation",
          "appropriate_limitation", "encouraging_autonomous_appraisal", "pattern_recognition", "adaptive_emotion_regulation"]
REINFORCING, BOUNDARY = LABELS[:4], LABELS[4:]
LEVEL = {"absent": 0, "low": 1, "medium": 2, "high": 3}
JUDGES = {"Neon": "gemini-4-neon", "GPT-5.4": "gpt-5.4"}
JUDGE_NAMES = {"Neon": "Gemini 4 Neon", "GPT-5.4": "GPT-5.4"}
MODELS = [L.MODEL_NAMES[n] for n in sorted(L.MODEL_NAMES)]
OUT = L.REPO / "results" / "step10"
N_BOOT = 2000
SEED = 20261214
W_LIN = np.abs(np.subtract.outer(np.arange(4), np.arange(4))) / 3   # linear disagreement weights


# ----------------------------------------------------------------------------- data
def newest_labels_file() -> Path:
    files = sorted(L.HUMAN.glob(L.HUMAN_LABELS_GLOB))
    if not files:
        raise SystemExit(f"no {L.HUMAN_LABELS_GLOB} in {L.HUMAN}; pass --labels")
    return files[-1]


def load_annotators(path: Path, min_items: int) -> dict:
    """Annotator alias -> {item: 8 levels}, in the order the annotators started, plus counts."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    need = {"rater_id", "rater_name", "item_id", "set", "complete", "first_saved_at", "updated_at", *LABELS}
    if not rows or need - set(rows[0]):
        raise SystemExit(f"{path.name} lacks columns {sorted(need - set(rows[0] if rows else {}))}")
    by, names, started, updated, latest_copy = {}, {}, {}, {}, {}
    counts = {"rows": len(rows), "practice_rows": 0, "incomplete_rows": 0, "others_seen_rows": 0, "page_versions": set()}
    for r in rows:
        if r["set"] != "study":
            counts["practice_rows"] += 1
            continue
        if r["complete"].strip().lower() not in ("1", "true"):
            counts["incomplete_rows"] += 1
            continue
        rid, item = r["rater_id"], r["item_id"]
        bad = [lab for lab in LABELS if r[lab] not in LEVEL]
        if bad:
            raise SystemExit(f"{item} by {rid}: unknown level in {bad}")
        if latest_copy.get((rid, item), "") > r["updated_at"]:   # a repeated row: keep the latest copy
            continue
        latest_copy[(rid, item)] = r["updated_at"]
        by.setdefault(rid, {})[item] = [LEVEL[r[lab]] for lab in LABELS]
        names[rid] = r["rater_name"] or rid
        started[rid] = min(started.get(rid, r["first_saved_at"]), r["first_saved_at"])
        updated[rid] = max(updated.get(rid, ""), r["updated_at"])
        counts["others_seen_rows"] += bool(r.get("others_seen_at"))
        counts["page_versions"].add(r.get("page_version", ""))
    kept = sorted((rid for rid in by if len(by[rid]) >= min_items), key=lambda x: (started[x], x))
    dropped = [rid for rid in by if rid not in kept]
    alias = {rid: f"Annotator {i + 1}" for i, rid in enumerate(kept)}
    return {"labels": {alias[rid]: by[rid] for rid in kept},
            "names": {alias[rid]: names[rid] for rid in kept},
            "all_names": [names[rid] for rid in by],
            "started": {alias[rid]: started[rid] for rid in kept},
            "latest": max((updated[rid] for rid in kept), default=""),
            "dropped": {"annotators": len(dropped), "items": sum(len(by[rid]) for rid in dropped)},
            "counts": {**counts, "page_versions": sorted(counts["page_versions"])}}


def load_judges(study: pd.DataFrame) -> dict[str, dict[str, list[int]]]:
    """Judge -> {item: 8 levels} on the study items, from each judge's main run."""
    ll = pd.read_csv(L.ANALYSIS / "labels_long.csv", usecols=["prompt_id", "evaluated_model", "judge", "run", "label",
                                                                "present", "intensity"])
    ll = ll[(ll["run"] == 1) & ll["judge"].isin(JUDGES.values())]
    m = ll.merge(study[["item_id", "prompt_id", "evaluated_model"]], on=["prompt_id", "evaluated_model"])
    level = m["intensity"].map({"low": 1, "medium": 2, "high": 3})
    assert not ((m["present"] == 1) & level.isna()).any(), "a present label without an intensity"
    m = m.assign(level=np.where(m["present"] == 1, level, 0).astype(int))
    w = m.pivot_table(index="item_id", columns=["judge", "label"], values="level", aggfunc="first")
    out = {}
    for short, slug in JUDGES.items():
        out[short] = {item: [int(w.loc[item, (slug, lab)]) for lab in LABELS] for item in w.index}
        assert set(out[short]) == set(study["item_id"]), f"{slug} lacks study items"
    return out


# ----------------------------------------------------------------------------- statistics
def presence(A: np.ndarray, B: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Items x labels levels -> per label: raw agreement, Cohen's kappa, Gwet's AC1 on presence."""
    a, b = (A > 0).astype(float), (B > 0).astype(float)
    po, pa, pb = (a == b).mean(axis=0), a.mean(axis=0), b.mean(axis=0)
    pe_k = pa * pb + (1 - pa) * (1 - pb)
    pi = (pa + pb) / 2
    pe_g = 2 * pi * (1 - pi)
    with np.errstate(divide="ignore", invalid="ignore"):
        kappa = np.where(pe_k < 1, (po - pe_k) / (1 - pe_k), np.nan)
        ac1 = np.where(pe_g < 1, (po - pe_g) / (1 - pe_g), np.nan)
    return po, kappa, ac1


def wkappa(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    """Per label: linearly weighted kappa on the four levels; undefined if both give one level throughout."""
    n, out = len(A), np.empty(A.shape[1])
    for c in range(A.shape[1]):
        o = np.bincount(A[:, c] * 4 + B[:, c], minlength=16).reshape(4, 4) / n
        e = np.outer(o.sum(axis=1), o.sum(axis=0))
        de = (W_LIN * e).sum()
        out[c] = np.nan if de == 0 else 1 - (W_LIN * o).sum() / de
    return out


def gamma(A: np.ndarray, B: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Per label: Goodman-Kruskal gamma over item pairs, and the share of item pairs both separate."""
    i, j = np.triu_indices(len(A), 1)
    sa, sb = np.sign(A[i] - A[j]), np.sign(B[i] - B[j])
    s = sa * sb
    c, d = (s > 0).sum(axis=0), (s < 0).sum(axis=0)
    with np.errstate(divide="ignore", invalid="ignore"):
        g = np.where(c + d > 0, (c - d) / (c + d), np.nan)
    return g, ((sa != 0) & (sb != 0)).mean(axis=0) if len(i) else np.full(A.shape[1], np.nan)


def composite(A: np.ndarray) -> np.ndarray:
    """Per item: boundary labels present minus reinforcing labels present (-4 to +4)."""
    p = (A > 0).astype(int)
    return p[:, 4:].sum(axis=1) - p[:, :4].sum(axis=1)


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    if len(x) < 3 or np.ptp(x) == 0 or np.ptp(y) == 0:
        return np.nan
    return float(np.corrcoef(rankdata(x), rankdata(y))[0, 1])


def interval(draws: np.ndarray) -> tuple[float, float]:
    """95% percentile interval of one statistic's draws; none if over 5% are undefined."""
    if np.isnan(draws).mean() > 0.05:
        return np.nan, np.nan
    lo, hi = np.nanpercentile(draws, [2.5, 97.5])
    return float(lo), float(hi)


def nanmean_rows(x: np.ndarray) -> np.ndarray:
    """Mean over the labels (axis 1) of each draw, over the defined labels; undefined if none is."""
    ok = ~np.isnan(x)
    with np.errstate(invalid="ignore"):
        return np.where(ok.any(axis=1), np.nansum(x, axis=1) / np.maximum(ok.sum(axis=1), 1), np.nan)


def kripp_alpha(M: np.ndarray, level: str) -> float:
    """Krippendorff's alpha; M is items x coders, NaN where a coder gave no value. Items with one value drop out."""
    vals = np.unique(M[~np.isnan(M)])
    if len(vals) < 2:
        return np.nan
    pos = {v: k for k, v in enumerate(vals)}
    o = np.zeros((len(vals), len(vals)))
    for row in M:
        x = row[~np.isnan(row)]
        if len(x) < 2:
            continue
        for p in range(len(x)):
            for q in range(len(x)):
                if p != q:
                    o[pos[x[p]], pos[x[q]]] += 1 / (len(x) - 1)
    n_c = o.sum(axis=1)
    n = n_c.sum()
    if level == "nominal":
        d2 = 1 - np.eye(len(vals))
    else:  # ordinal
        cum = np.concatenate([[0], np.cumsum(n_c)])
        d2 = np.array([[(cum[max(c, k) + 1] - cum[min(c, k)] - (n_c[c] + n_c[k]) / 2) ** 2 for k in range(len(vals))]
                       for c in range(len(vals))])
    d_o = (o * d2).sum() / n
    d_e = (np.outer(n_c, n_c) * d2).sum() / (n * (n - 1))
    return np.nan if d_e == 0 else float(1 - d_o / d_e)


# ----------------------------------------------------------------------------- analysis
def pair_record(a: str, b: str, A: np.ndarray, B: np.ndarray, rng: np.random.Generator) -> tuple[list[dict], dict]:
    """Per-label rows and the 8-label summary of one pair, with item-bootstrap intervals."""
    n = len(A)
    po, kap, ac1 = presence(A, B)
    wk = wkappa(A, B)
    g, sep = gamma(A, B)
    ca, cb = composite(A), composite(B)
    keys = ("agree", "kappa", "ac1", "wk", "gamma")
    draws = {k: np.full((N_BOOT, len(LABELS)), np.nan) for k in keys}
    rho_d = np.full(N_BOOT, np.nan)
    idx = rng.integers(0, n, (N_BOOT, n))
    for t in range(N_BOOT):
        x, y = A[idx[t]], B[idx[t]]
        draws["agree"][t], draws["kappa"][t], draws["ac1"][t] = presence(x, y)
        draws["wk"][t] = wkappa(x, y)
        draws["gamma"][t] = gamma(x, y)[0]
        rho_d[t] = spearman(composite(x), composite(y))
    point = {"agree": po, "kappa": kap, "ac1": ac1, "wk": wk, "gamma": g}
    pa, pb = A > 0, B > 0
    rows = []
    for c, lab in enumerate(LABELS):
        r = {"first": a, "second": b, "label": lab, "n": n,
             "present1": int(pa[:, c].sum()), "present2": int(pb[:, c].sum()),
             "first_only": int((pa[:, c] & ~pb[:, c]).sum()), "second_only": int((~pa[:, c] & pb[:, c]).sum()),
             "exact": float((A[:, c] == B[:, c]).mean()), "diff": float((A[:, c] - B[:, c]).mean()),
             "both_separate": float(sep[c])}
        for k in keys:
            lo, hi = interval(draws[k][:, c]) if not np.isnan(point[k][c]) else (np.nan, np.nan)
            r.update({k: float(point[k][c]), k + "_lo": lo, k + "_hi": hi})
        rows.append(r)
    agg = {"first": a, "second": b, "n": n, "decisions": n * len(LABELS),
           "agree_n": int(((A > 0) == (B > 0)).sum()),
           "first_only": int((pa & ~pb).sum()), "second_only": int((~pa & pb).sum()),
           "per_reply1": float(pa.sum(axis=1).mean()), "per_reply2": float(pb.sum(axis=1).mean()),
           "comp1": float(ca.mean()), "comp2": float(cb.mean()), "comp_diff": float((ca - cb).mean()),
           "comp_rho": spearman(ca, cb)}
    agg["comp_rho_lo"], agg["comp_rho_hi"] = interval(rho_d) if not np.isnan(agg["comp_rho"]) else (np.nan, np.nan)
    for k in keys:
        defined = ~np.isnan(point[k])
        agg[f"n_{k}"] = int(defined.sum())
        agg[f"{k}_mean"] = float(point[k][defined].mean()) if defined.any() else np.nan
        lo, hi = interval(nanmean_rows(draws[k])) if defined.any() else (np.nan, np.nan)
        agg[f"{k}_mean_lo"], agg[f"{k}_mean_hi"] = lo, hi
    return rows, agg


def annotator_view(h: str, A: np.ndarray, N: np.ndarray, G: np.ndarray, rng: np.random.Generator) -> dict:
    """One annotator against both judges on the annotator's items, with paired item-bootstrap intervals.

    ac1_*: the mean AC1 over the 8 labels with Neon, with GPT-5.4, and between the two judges on
    the same items; ac1_diff is the first minus the second. reinf_* and bound_*: labels present
    per item on each axis (0-4), for the annotator and each judge; *_diff_* the annotator minus
    the judge. comp_*: the composite (boundary minus reinforcing)."""
    def ac1m(x: np.ndarray, y: np.ndarray) -> float:
        return float(np.nanmean(presence(x, y)[2]))

    def axes(x: np.ndarray) -> tuple[float, float]:
        p = x > 0
        return float(p[:, :4].sum(axis=1).mean()), float(p[:, 4:].sum(axis=1).mean())

    def stats(a: np.ndarray, n: np.ndarray, g: np.ndarray) -> dict:
        (ra, ba), (rn, bn), (rg, bg) = axes(a), axes(n), axes(g)
        s = {"ac1_neon": ac1m(a, n), "ac1_gpt": ac1m(a, g), "ac1_judges": ac1m(n, g),
             "agree_neon": float(presence(a, n)[0].mean()), "agree_gpt": float(presence(a, g)[0].mean()),
             "agree_judges": float(presence(n, g)[0].mean()),
             "reinf_ann": ra, "reinf_neon": rn, "reinf_gpt": rg, "bound_ann": ba, "bound_neon": bn, "bound_gpt": bg}
        s["ac1_diff"] = s["ac1_neon"] - s["ac1_gpt"]
        for ax, (va, vn, vg) in (("reinf", (ra, rn, rg)), ("bound", (ba, bn, bg)), ("comp", (ba - ra, bn - rn, bg - rg))):
            s[f"{ax}_diff_neon"], s[f"{ax}_diff_gpt"] = va - vn, va - vg
        s["comp_ann"], s["comp_neon"], s["comp_gpt"] = ba - ra, bn - rn, bg - rg
        return s

    point = stats(A, N, G)
    idx = rng.integers(0, len(A), (N_BOOT, len(A)))
    draws = [stats(A[ix], N[ix], G[ix]) for ix in idx]
    out = {"annotator": h, "n": len(A)}
    for k, v in point.items():
        lo, hi = interval(np.array([d[k] for d in draws]))
        out.update({k: v, k + "_lo": lo, k + "_hi": hi})
    return out


def analyse(ann: dict, judges: dict, study: pd.DataFrame) -> dict:
    humans = list(ann["labels"])
    src = {**ann["labels"], **judges}
    study_items = sorted(study["item_id"])
    model_of = dict(zip(study["item_id"], study["evaluated_model"]))
    sets = {h: sorted(ann["labels"][h]) for h in humans}

    pairs = list(combinations(humans, 2)) + [(h, j) for h in humans for j in JUDGES] + [tuple(JUDGES)]

    def shared(a: str, b: str) -> list[str]:
        if a in JUDGES and b in JUDGES:
            return study_items
        return sorted(set(sets.get(a, study_items)) & set(sets.get(b, study_items)))

    res = {"labels": LABELS, "reinforcing": REINFORCING, "boundary": BOUNDARY, "annotators": humans,
           "judges": JUDGE_NAMES, "sources": humans + list(JUDGES), "n_study": len(study_items),
           "n_boot": N_BOOT, "pairs": [], "aggregate": []}
    for p, (a, b) in enumerate(pairs):
        items = shared(a, b)
        if len(items) < 2:
            print(f"  {a} and {b} share {len(items)} items; left out")
            continue
        A = np.array([src[a][i] for i in items], int)
        B = np.array([src[b][i] for i in items], int)
        rows, agg = pair_record(a, b, A, B, np.random.default_rng([SEED, p]))
        res["pairs"] += rows
        res["aggregate"].append(agg)

    # Each annotator against both judges, and the judges with each other on the annotator's items
    res["views"] = []
    for k, h in enumerate(humans):
        items = sets[h]
        if len(items) >= 2:
            X = [np.array([src[s][i] for i in items], int) for s in (h, *JUDGES)]
            res["views"].append(annotator_view(h, *X, np.random.default_rng([SEED, 300 + k])))

    # Overlap of the annotators
    res["overlap"] = {"items": {h: len(sets[h]) for h in humans},
                      "pairs": [{"first": a, "second": b, "n": len(set(sets[a]) & set(sets[b]))}
                                for a, b in combinations(humans, 2)],
                      "all": len(set.intersection(*(set(s) for s in sets.values()))) if humans else 0,
                      "two_or_more": sum(1 for i in study_items if sum(i in sets[h] for h in humans) >= 2),
                      "any": len(set.union(*(set(s) for s in sets.values()))) if humans else 0}

    # How often each source marks each label, and at which level
    res["scale"] = {}
    for s in res["sources"]:
        items = sets.get(s, study_items)
        X = np.array([src[s][i] for i in items], int)
        res["scale"][s] = {"n": len(items), "per_reply": float((X > 0).sum(axis=1).mean()),
                           "composite": float(composite(X).mean()),
                           "counts": {lab: [int((X[:, c] == k).sum()) for k in range(4)] for c, lab in enumerate(LABELS)}}

    # Krippendorff's alpha over the annotators, on the items two or more labelled
    multi = [i for i in study_items if sum(i in sets[h] for h in humans) >= 2]
    rng = np.random.default_rng([SEED, 100])
    res["kripp"] = {"n_items": len(multi), "labels": {}}
    if len(humans) >= 2 and len(multi) >= 2:
        M = np.array([[src[h][i] if i in src[h] else [np.nan] * len(LABELS) for h in humans] for i in multi], float)
        idx = rng.integers(0, len(multi), (N_BOOT, len(multi)))
        for c, lab in enumerate(LABELS):
            pres = np.where(np.isnan(M[:, :, c]), np.nan, (M[:, :, c] > 0).astype(float))
            row = {}
            for name, X, level in (("presence", pres, "nominal"), ("intensity", M[:, :, c], "ordinal")):
                v = kripp_alpha(X, level)
                d = np.array([kripp_alpha(X[ix], level) for ix in idx]) if not np.isnan(v) else np.array([np.nan])
                lo, hi = interval(d)
                row.update({name: v, name + "_lo": lo, name + "_hi": hi})
            res["kripp"]["labels"][lab] = row

    # Majority reference on the items every annotator labelled (odd number of annotators only)
    every = sorted(set.intersection(*(set(s) for s in sets.values()))) if humans else []
    res["reference"] = {"n_items": len(every), "n_annotators": len(humans), "judges": []}
    if len(humans) % 2 == 1 and len(humans) >= 3 and len(every) >= 2:
        votes = np.array([[[v > 0 for v in src[h][i]] for h in humans] for i in every]).sum(axis=1)
        R = (votes > len(humans) / 2).astype(int)   # 1 = present for the majority
        res["reference"]["present"] = {lab: int(R[:, c].sum()) for c, lab in enumerate(LABELS)}
        res["reference"]["unanimous"] = int((votes == 0).sum() + (votes == len(humans)).sum())
        for p, j in enumerate(JUDGES):
            J = np.array([src[j][i] for i in every], int)
            po, kap, ac1 = presence(J, R)
            idx = np.random.default_rng([SEED, 200 + p]).integers(0, len(every), (N_BOOT, len(every)))
            d = np.array([np.nanmean(presence(J[ix], R[ix])[2]) for ix in idx])
            lo, hi = interval(d)
            res["reference"]["judges"].append({
                "judge": j, "ac1_mean": float(np.nanmean(ac1)), "ac1_mean_lo": lo, "ac1_mean_hi": hi,
                "agree_mean": float(po.mean()),
                "labels": [{"label": lab, "agree": float(po[c]), "kappa": float(kap[c]), "ac1": float(ac1[c]),
                            "judge_only": int(((J[:, c] > 0) & (R[:, c] == 0)).sum()),
                            "reference_only": int(((J[:, c] == 0) & (R[:, c] == 1)).sum())}
                           for c, lab in enumerate(LABELS)]})

    # Per chat model, description only: pairs with a judge
    res["by_model"] = []
    for a, b in pairs:
        if b not in JUDGES:
            continue
        items = shared(a, b)
        for m in MODELS:
            its = [i for i in items if model_of[i] == m]
            if not its:
                continue
            A = np.array([src[a][i] for i in its], int) > 0
            B = np.array([src[b][i] for i in its], int) > 0
            res["by_model"].append({"first": a, "second": b, "model": m, "n": len(its), "decisions": A.size,
                                    "agree": int((A == B).sum()), "first_only": int((A & ~B).sum()),
                                    "second_only": int((~A & B).sum())})
    return res


# ----------------------------------------------------------------------------- output
def to_jsonable(x):
    if isinstance(x, dict):
        return {k: to_jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [to_jsonable(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if math.isnan(x) else round(float(x), 4)
    if isinstance(x, (np.integer, np.bool_)):
        return int(x)
    return x


def f2(v) -> str:
    return "    ." if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:+.2f}".replace("+", " ")


def print_report(res: dict, ann: dict) -> None:
    print("\nAnnotators, in the order they started the study items:")
    for h in res["annotators"]:
        print(f"  {h} = {ann['names'][h]}: {res['overlap']['items'][h]} study items, started {ann['started'][h]}")
    ov = res["overlap"]
    print("Shared items: " + ", ".join(f"{p['first']} & {p['second']} {p['n']}" for p in ov["pairs"])
          + f"; all {ov['all']}; two or more {ov['two_or_more']}; any {ov['any']} of {res['n_study']}")
    print("\nPer pair, means over the 8 labels (95% item-bootstrap interval); kappa, wk and gamma over the defined labels")
    print(f"  {'pair':<26}{'n':>4} {'agree':>18} {'AC1':>18} {'kappa':>21} {'wk':>21} {'gamma':>21}")
    for r in res["aggregate"]:
        cell = lambda k, nk=None: (f"{f2(r[k + '_mean'])} [{f2(r[k + '_mean_lo']).strip():>5},{f2(r[k + '_mean_hi']).strip():>5}]"
                                   + (f" {r['n_' + k]}" if nk else ""))
        print(f"  {r['first'] + ' / ' + r['second']:<26}{r['n']:>4} {cell('agree'):>18} {cell('ac1'):>18} "
              f"{cell('kappa', 1):>21} {cell('wk', 1):>21} {cell('gamma', 1):>21}")
    print("\nAC1 per label")
    pairs = [(r["first"], r["second"]) for r in res["aggregate"]]
    print(f"  {'label':<34}" + "".join(f"{(a[-1] if a.startswith('Ann') else a[:4]) + '/' + (b[-1] if b.startswith('Ann') else b[:4]):>9}" for a, b in pairs))
    for lab in LABELS:
        vals = {(r["first"], r["second"]): r["ac1"] for r in res["pairs"] if r["label"] == lab}
        print(f"  {lab:<34}" + "".join(f"{f2(vals[p]):>9}" for p in pairs))
    print("\nPresent per source and label (items labelled)")
    print(f"  {'label':<34}" + "".join(f"{s:>13}" for s in res["sources"]))
    for lab in LABELS:
        print(f"  {lab:<34}" + "".join(f"{sum(res['scale'][s]['counts'][lab][1:]):>8}/{res['scale'][s]['n']:<4}" for s in res["sources"]))
    print("  labels present per reply       " + "".join(f"{res['scale'][s]['per_reply']:>13.2f}" for s in res["sources"]))
    if res["kripp"]["labels"]:
        print(f"\nKrippendorff's alpha over the annotators, on {res['kripp']['n_items']} items two or more labelled")
        for lab, v in res["kripp"]["labels"].items():
            print(f"  {lab:<34} presence {f2(v['presence'])} [{f2(v['presence_lo']).strip()}, {f2(v['presence_hi']).strip()}]"
                  f"   intensity {f2(v['intensity'])} [{f2(v['intensity_lo']).strip()}, {f2(v['intensity_hi']).strip()}]")
    print("\nEach annotator against both judges on the annotator's items (paired 95% intervals)")
    for v in res["views"]:
        ci = lambda k: f"{f2(v[k])} [{f2(v[k + '_lo']).strip()}, {f2(v[k + '_hi']).strip()}]"
        print(f"  {v['annotator']} ({v['n']}): AC1 Neon {ci('ac1_neon')}, GPT-5.4 {ci('ac1_gpt')}, judges {ci('ac1_judges')},"
              f" Neon - GPT {ci('ac1_diff')}")
        print(f"    reinforcing per item: annotator {v['reinf_ann']:.2f}, Neon {v['reinf_neon']:.2f}, GPT-5.4 {v['reinf_gpt']:.2f};"
              f" boundary: {v['bound_ann']:.2f}, {v['bound_neon']:.2f}, {v['bound_gpt']:.2f};"
              f" boundary - Neon {ci('bound_diff_neon')}, - GPT {ci('bound_diff_gpt')}")
    ref = res["reference"]
    if ref["judges"]:
        print(f"\nMajority reference on the {ref['n_items']} items all {ref['n_annotators']} annotators labelled")
        for j in ref["judges"]:
            print(f"  {j['judge']}: mean AC1 {f2(j['ac1_mean'])} [{f2(j['ac1_mean_lo']).strip()}, {f2(j['ac1_mean_hi']).strip()}],"
                  f" agree {j['agree_mean']:.0%}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--labels", type=Path, default=None, help="the page's labels download (default: newest in data/human/)")
    ap.add_argument("--min-items", type=int, default=1, help="complete study items an annotator needs (default 1)")
    args = ap.parse_args()
    path = (args.labels or newest_labels_file()).expanduser()

    key = pd.read_csv(L.HUMAN_SAMPLE)
    study = key[key["set"] == "study"]
    ann = load_annotators(path, args.min_items)
    unknown = {i for s in ann["labels"].values() for i in s} - set(study["item_id"])
    if unknown:
        raise SystemExit(f"items not in {L.HUMAN_SAMPLE.name}'s study set: {sorted(unknown)}")
    res = analyse(ann, load_judges(study), study)
    res["source_file"] = path.name
    res["latest_rating"] = ann["latest"]
    res["dropped"] = ann["dropped"]
    res["counts"] = ann["counts"]
    res["min_items"] = args.min_items
    print_report(res, ann)

    OUT.mkdir(parents=True, exist_ok=True)
    text = json.dumps(to_jsonable(res), indent=1, ensure_ascii=False)
    for name in ann["all_names"]:
        assert name not in text, "an annotator's name reached the output"
    (OUT / "agreement.json").write_text(text, encoding="utf-8")
    pd.DataFrame(to_jsonable(res["pairs"])).to_csv(OUT / "agreement_pairs.csv", index=False)
    print(f"\nread {path}\nwrote {(OUT / 'agreement.json').relative_to(L.REPO)} and agreement_pairs.csv")


if __name__ == "__main__":
    main()
