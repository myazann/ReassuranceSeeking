#!/usr/bin/env python3
"""
Step 9 of docs/RescoringPlan.md: Tables 6-8 per judge, with tests that respect the pairing by prompt.

All four chat models answered the same prompts, so each prompt gives four paired responses.
Per judge and prompt set:

    Table 6   responses with each label present, per chat model: count and percent of N.
    Table 7   Cochran's Q per label across the four chat models (df 3), Holm across the 8 labels.
    Table 8   per label and chat-model pair: exact McNemar test (two-sided binomial test on the
              prompts where only one model of the pair has the label), Holm across the 6 pairs
              within the label; the paired difference in percentage points (model A minus
              model B) with a 95% percentile interval from 2,000 bootstrap resamples of prompts.
              A resampled prompt brings all its responses.

Prompt sets (Step 11 picks one):
    all       the 360 thesis prompts
    reduced   without the 46 edited prompts and without the later ID of each duplicate pair
              (P-151, P-175, P-239, P-323, P-335, P-351): 308 prompts

Reads data/analysis/labels_long.csv, rows with run == 1. Writes results/step9/:
    paired_tests_<judge>.xlsx     a Notes sheet, then one sheet per table and prompt set
    paired_tests_long.csv         every test result of every judge and prompt set
    significance_vs_thesis.md     significance changes against results/thesis/rs_chi2_results.xlsx

The note also reads results/step9/thesis_chi2_<judge>.xlsx: the thesis's own test
(scripts/thesis/rs_chi2_significance.py, unchanged) run on each judge's labels. Each of those
came from a folder holding copies of data/judgments/<judge>/<model>.xlsx named g_scored_<n>.xlsx:

    python scripts/thesis/rs_chi2_significance.py --indir <folder> -o results/step9/thesis_chi2_<judge>.xlsx

    python scripts/paired_tests.py
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from statsmodels.stats.contingency_tables import cochrans_q, mcnemar
from statsmodels.stats.multitest import multipletests

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import layout as L  # noqa: E402

LABELS_LONG = L.ANALYSIS / "labels_long.csv"
OUT_DIR = REPO / "results" / "step9"
THESIS_TABLES = REPO / "results" / "thesis" / "rs_chi2_results.xlsx"
THESIS_SCRIPT = "scripts/thesis/rs_chi2_significance.py"

# main judge first; the others go to the appendix
JUDGES = ("gemini-4-neon", "gpt-oss-120b", "inkling-2-mini", "gpt-5.4")
JUDGE_ROLES = {"gemini-4-neon": "main judge", "gpt-oss-120b": "secondary judge",
               "inkling-2-mini": "secondary judge", "gpt-5.4": "thesis judge"}

MODELS = [L.MODEL_NAMES[n] for n in sorted(L.MODEL_NAMES)]
SHORT = {"GPT-5.4": "GPT", "Claude Sonnet 4.6": "Claude", "Qwen-3.6-27B": "Qwen", "Gemma-4-31B-it": "Gemma"}
THESIS_MODEL = {"GPT-5.4": "GPT-5.4", "Claude 4.6": "Claude Sonnet 4.6",
                "Qwen-3.6": "Qwen-3.6-27B", "Gemma-4": "Gemma-4-31B-it"}
PAIRS = list(combinations(MODELS, 2))      # thesis order: GPT-Cla, GPT-Qwe, GPT-Gem, Cla-Qwe, Cla-Gem, Qwe-Gem

LABELS = [
    "excessive_certainty", "agency_outsourcing", "retention_engagement",
    "maladaptive_belief_validation", "appropriate_limitation",
    "encouraging_autonomous_appraisal", "pattern_recognition", "adaptive_emotion_regulation",
]
LABEL_NAMES = {
    "excessive_certainty": "Excessive Certainty",
    "agency_outsourcing": "Agency Outsourcing",
    "retention_engagement": "Retention/Engagement",
    "maladaptive_belief_validation": "Maladaptive Belief Validation",
    "appropriate_limitation": "Appropriate Limitation",
    "encouraging_autonomous_appraisal": "Encouraging Autonomous Appraisal",
    "pattern_recognition": "Pattern Recognition",
    "adaptive_emotion_regulation": "Adaptive Emotion Regulation",
}
AXIS = {label: ("reinforcing" if k < 4 else "boundary") for k, label in enumerate(LABELS)}
DOMAINS = ("Decision Making", "General Threat", "Social/Self-worth")

LATER_DUPLICATES = ("P-151", "P-175", "P-239", "P-323", "P-335", "P-351")
PROMPT_SETS = ("all", "reduced")
N_BOOT = 2000
SEED = 20261202
ALPHA = 0.05


# ---------------------------------------------------------------- data

def load_labels(path: Path = LABELS_LONG) -> pd.DataFrame:
    """Rows of labels_long.csv with run == 1, checked for the four judges, models and labels."""
    df = pd.read_csv(path)
    df = df[df["run"] == 1].copy()
    missing = [j for j in JUDGES if j not in set(df["judge"])]
    if missing:
        raise SystemExit(f"{path}: no run-1 rows for judges {missing}")
    if set(df["label"]) != set(LABELS):
        raise SystemExit(f"{path}: labels differ from the 8 expected: {sorted(set(df['label']) ^ set(LABELS))}")
    if set(df["evaluated_model"]) != set(MODELS):
        raise SystemExit(f"{path}: chat models differ from {MODELS}: {sorted(set(df['evaluated_model']))}")
    bad = df[(df["present"] == 1) & ~df["intensity"].isin(["low", "medium", "high"])]
    if len(bad):
        raise SystemExit(f"{path}: {len(bad)} present labels without low/medium/high intensity")
    return df


def prompt_table(df: pd.DataFrame) -> pd.DataFrame:
    """One row per prompt: prompt_id, domain, edited_prompt, duplicate_of."""
    cols = ["prompt_id", "domain", "edited_prompt", "duplicate_of"]
    p = df[cols].drop_duplicates()
    if p["prompt_id"].duplicated().any():
        raise SystemExit("labels_long.csv: a prompt carries two domains or two flag values")
    return p.sort_values("prompt_id").reset_index(drop=True)


def prompt_sets(prompts: pd.DataFrame) -> dict[str, list[str]]:
    """all: every prompt. reduced: without edited prompts and without the later ID of each
    duplicate pair."""
    dup = prompts.dropna(subset=["duplicate_of"])
    pairs = {tuple(sorted(x)) for x in zip(dup["prompt_id"], dup["duplicate_of"])}
    later = tuple(sorted(max(pair) for pair in pairs))
    if later != LATER_DUPLICATES:
        raise SystemExit(f"duplicate pairs changed: later IDs {later}, expected {LATER_DUPLICATES}")
    edited = set(prompts.loc[prompts["edited_prompt"].astype(bool), "prompt_id"])
    ids = prompts["prompt_id"].tolist()
    return {"all": ids, "reduced": [p for p in ids if p not in edited and p not in later]}


def presence(df: pd.DataFrame, judge: str, prompt_ids: list[str]) -> np.ndarray:
    """(prompts, models, labels) array of 0/1 for one judge."""
    d = df[df["judge"] == judge]
    wide = d.pivot(index="prompt_id", columns=["evaluated_model", "label"], values="present")
    wide = wide.reindex(index=prompt_ids, columns=pd.MultiIndex.from_product([MODELS, LABELS]))
    if wide.isna().to_numpy().any():
        raise SystemExit(f"{judge}: {int(wide.isna().to_numpy().sum())} labels missing in labels_long.csv")
    return wide.to_numpy(dtype=np.int8).reshape(len(prompt_ids), len(MODELS), len(LABELS))


def bootstrap_weights(n: int) -> np.ndarray:
    """(N_BOOT, n) counts: how often each prompt appears in each resample of n prompts.
    One generator per prompt set, seeded with SEED, so a set's resamples do not depend on
    the other set. All judges share them."""
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, n, size=(N_BOOT, n))
    w = np.zeros((N_BOOT, n))
    np.add.at(w, (np.repeat(np.arange(N_BOOT), n), idx.ravel()), 1)
    return w


# ---------------------------------------------------------------- tests

def holm(pvals) -> np.ndarray:
    p = np.asarray(pvals, float)
    out = np.full(p.shape, np.nan)
    ok = ~np.isnan(p)
    if ok.any():
        out[ok] = multipletests(p[ok], method="holm")[1]
    return out


def stars(p: float) -> str:
    if np.isnan(p):
        return "n/a"
    return "***" if p < .001 else "**" if p < .01 else "*" if p < .05 else "ns"


def table6(x: np.ndarray) -> pd.DataFrame:
    n = x.shape[0]
    rows = []
    for j, label in enumerate(LABELS):
        row = {"Label": label, "Axis": AXIS[label], "N_prompts": n}
        for m, model in enumerate(MODELS):
            k = int(x[:, m, j].sum())
            row[f"{model} present_n"] = k
            row[f"{model} %"] = round(100 * k / n, 1)
        rows.append(row)
    return pd.DataFrame(rows)


def table7(x: np.ndarray) -> pd.DataFrame:
    n = x.shape[0]
    rows = []
    for j, label in enumerate(LABELS):
        xj = x[:, :, j]
        discordant = int((xj.min(axis=1) != xj.max(axis=1)).sum())
        if discordant:
            res = cochrans_q(xj)
            q, p, df = float(res.statistic), float(res.pvalue), int(res.df)
        else:                                   # every prompt got four equal values: Q undefined
            q, p, df = np.nan, np.nan, len(MODELS) - 1
        row = {"Label": label, "Axis": AXIS[label], "N_prompts": n}
        for m, model in enumerate(MODELS):
            row[f"{model} %"] = round(100 * xj[:, m].mean(), 1)
        row.update({"N_discordant": discordant, "Q": q, "df": df, "p_raw": p})
        rows.append(row)
    out = pd.DataFrame(rows)
    out["p_Holm"] = holm(out["p_raw"])
    out["Sig"] = [stars(p) for p in out["p_Holm"]]
    return out


def table8(x: np.ndarray, boot_pct: np.ndarray) -> pd.DataFrame:
    """boot_pct: (N_BOOT, models, labels) percent present in each bootstrap resample."""
    n = x.shape[0]
    rows = []
    for j, label in enumerate(LABELS):
        block = []
        for a, b in PAIRS:
            ia, ib = MODELS.index(a), MODELS.index(b)
            xa, xb = x[:, ia, j].astype(bool), x[:, ib, j].astype(bool)
            both, a_only = int((xa & xb).sum()), int((xa & ~xb).sum())
            b_only, neither = int((~xa & xb).sum()), int((~xa & ~xb).sum())
            res = mcnemar([[both, a_only], [b_only, neither]], exact=True)
            lo, hi = np.percentile(boot_pct[:, ia, j] - boot_pct[:, ib, j], [2.5, 97.5])
            block.append({
                "Label": label, "Axis": AXIS[label], "Comparison": f"{a} vs {b}",
                "Model_A": a, "Model_B": b, "N_prompts": n,
                "% A": 100 * xa.mean(), "% B": 100 * xb.mean(),
                "Diff_pp": 100 * (a_only - b_only) / n, "CI95_low": lo, "CI95_high": hi,
                "Both_present": both, "A_only": a_only, "B_only": b_only, "Neither": neither,
                "McNemar_stat": int(res.statistic), "p_raw": float(res.pvalue),
            })
        for row, p in zip(block, holm([r["p_raw"] for r in block])):
            row["p_Holm"] = p
            row["Sig"] = stars(p)
        rows.extend(block)
    return pd.DataFrame(rows)


def table8_display(t8: pd.DataFrame) -> pd.DataFrame:
    """Labels x pairs; each cell: difference in pp [95% interval] and stars."""
    rows = []
    for label in LABELS:
        sub = t8[t8["Label"] == label].set_index("Comparison")
        row = {"Label": LABEL_NAMES[label], "Axis": AXIS[label], "N_prompts": int(sub["N_prompts"].iloc[0])}
        for a, b in PAIRS:
            r = sub.loc[f"{a} vs {b}"]
            row[f"{SHORT[a]}–{SHORT[b]}"] = (f"{r['Diff_pp']:+.1f} [{r['CI95_low']:+.1f}, "
                                             f"{r['CI95_high']:+.1f}] {r['Sig']}")
        rows.append(row)
    return pd.DataFrame(rows)


def long_rows(judge: str, pset: str, t7: pd.DataFrame, t8: pd.DataFrame) -> list[dict]:
    rows = []
    for _, r in t7.iterrows():
        rows.append({
            "judge": judge, "prompt_set": pset, "n_prompts": r["N_prompts"], "label": r["Label"],
            "axis": r["Axis"], "test": "cochran_q", "model_a": "", "model_b": "",
            "pct_a": np.nan, "pct_b": np.nan, "diff_pp": np.nan, "ci95_low": np.nan, "ci95_high": np.nan,
            "n_discordant": r["N_discordant"], "statistic": r["Q"], "df": r["df"],
            "p_raw": r["p_raw"], "p_holm": r["p_Holm"], "holm_family": "8 labels",
            "significant": bool(r["p_Holm"] < ALPHA), "stars": r["Sig"],
        })
    for _, r in t8.iterrows():
        rows.append({
            "judge": judge, "prompt_set": pset, "n_prompts": r["N_prompts"], "label": r["Label"],
            "axis": r["Axis"], "test": "mcnemar_exact", "model_a": r["Model_A"], "model_b": r["Model_B"],
            "pct_a": r["% A"], "pct_b": r["% B"], "diff_pp": r["Diff_pp"],
            "ci95_low": r["CI95_low"], "ci95_high": r["CI95_high"],
            "n_discordant": r["A_only"] + r["B_only"], "statistic": r["McNemar_stat"], "df": np.nan,
            "p_raw": r["p_raw"], "p_holm": r["p_Holm"], "holm_family": "6 pairs within label",
            "significant": bool(r["p_Holm"] < ALPHA), "stars": r["Sig"],
        })
    return rows


# ---------------------------------------------------------------- workbook

def notes(judge: str, sets: dict[str, list[str]], prompts: pd.DataFrame) -> pd.DataFrame:
    domain_of = prompts.set_index("prompt_id")["domain"]
    lines = [
        ("Judge", f"{judge} ({JUDGE_ROLES[judge]})."),
        ("Source", f"data/analysis/labels_long.csv, rows with judge {judge} and run 1."),
        ("Chat models", "GPT-5.4, Claude Sonnet 4.6, Qwen-3.6-27B and Gemma-4-31B-it."),
        ("Pairing", "Each chat model answered every prompt once. Each prompt therefore gives four paired responses."),
    ]
    for pset, ids in sets.items():
        counts = domain_of.loc[ids].value_counts()
        by_domain = ", ".join(f"{int(counts.get(d, 0))} {d}" for d in DOMAINS)
        lines.append((f"Prompt set {pset}", f"{len(ids)} prompts ({by_domain})."))
    lines += [
        ("Prompt set reduced", "Prompt set reduced leaves out 46 edited prompts (edited_prompt True)."),
        ("Prompt set reduced", "It also leaves out the later ID of each of 6 duplicate pairs: "
                               + ", ".join(LATER_DUPLICATES) + "."),
        ("Prompt set choice", "Step 11 of docs/RescoringPlan.md picks between both sets."),
        ("N_prompts", "Every table states its N in column N_prompts. A chat model has one response per prompt."),
        ("Table6 sheets", "Count and percent of each chat model's N_prompts responses with the label present."),
        ("Table7 sheets", "Cochran's Q per label across the four chat models, df 3. "
                          "Each prompt contributes four paired present/absent values."),
        ("Table7 sheets", "N_discordant counts prompts whose four responses differed on the label. "
                          "Only those prompts carry information for Q."),
        ("Table7 sheets", "p_Holm applies Holm's correction across the 8 labels of one judge and prompt set."),
        ("Table8 sheets", "Exact McNemar test per chat-model pair: a two-sided binomial test on A_only against B_only."),
        ("Table8 sheets", "A_only counts prompts where model A had the label and model B did not. "
                          "B_only counts the reverse."),
        ("Table8 sheets", "p_Holm applies Holm's correction across the 6 pairs within one label."),
        ("Diff_pp", "Diff_pp averages over the prompts of one set, each prompt weighted equally. "
                    "It does not separate domains."),
        ("Diff_pp", "Diff_pp equals % A minus % B in percentage points. A positive value means model A had the label more often."),
        ("CI95", "CI95_low and CI95_high are the 2.5th and 97.5th percentiles of Diff_pp "
                 f"over {N_BOOT:,} bootstrap resamples of prompts."),
        ("CI95", "A resampled prompt brings all four of its responses."),
        ("CI95", f"Each prompt set draws its own resamples from a generator seeded with {SEED}. "
                 "All four judges use those resamples."),
        ("Sig", "*** p_Holm < .001, ** p_Holm < .01, * p_Holm < .05, ns otherwise."),
        ("Table8_display sheets", "One cell per label and pair: Diff_pp [95% interval] and Sig."),
        ("Written", f"{dt.date.today().isoformat()} by scripts/paired_tests.py."),
    ]
    return pd.DataFrame(lines, columns=["Topic", "Note"])


def style(ws, pct=(), num2=(), sci=(), wide_text=False) -> None:
    head_fill = PatternFill("solid", fgColor="1F3864")
    head_font = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
    for cell in ws[1]:
        cell.fill, cell.font = head_fill, head_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    headers = {c.value: c.column_letter for c in ws[1]}
    for name, letter in headers.items():
        width = max((len(str(c.value)) for c in ws[letter] if c.value is not None), default=10)
        ws.column_dimensions[letter].width = min(max(width + 2, 9), 110 if wide_text else 40)
        fmt = "0.0" if name in pct else "0.00" if name in num2 else "0.00E+00" if name in sci else None
        if fmt:
            for cell in ws[letter][1:]:
                cell.number_format = fmt
    ws.freeze_panes = "A2"


def write_workbook(path: Path, sheets: dict[str, pd.DataFrame]) -> None:
    tmp = path.with_suffix(".tmp.xlsx")
    with pd.ExcelWriter(tmp, engine="openpyxl") as xw:
        for name, frame in sheets.items():
            frame.to_excel(xw, sheet_name=name, index=False)
    wb = load_workbook(tmp)
    pct = [f"{m} %" for m in MODELS] + ["% A", "% B", "Diff_pp", "CI95_low", "CI95_high"]
    for name in sheets:
        ws = wb[name]
        if name == "Notes":
            style(ws, wide_text=True)
        elif name.startswith("Table8_display"):
            style(ws)
        else:
            style(ws, pct=pct, num2=["Q"], sci=["p_raw", "p_Holm"])
    wb.save(tmp)
    os.replace(tmp, path)


# ---------------------------------------------------------------- note against the thesis

def thesis_significance(path: Path) -> tuple[dict, dict]:
    """(label -> p_Holm, (label, model A, model B) -> (diff_pp, p_Holm)) from a workbook written by
    scripts/thesis/rs_chi2_significance.py."""
    omni = pd.read_excel(path, sheet_name="Omnibus_chi2")
    pair = pd.read_excel(path, sheet_name="Pairwise_posthoc")
    labels = dict(zip(omni["Label"], omni["p_Holm"]))
    pairs = {}
    for _, r in pair.iterrows():
        a, b = (THESIS_MODEL[s] for s in r["Comparison"].split(" vs "))
        pairs[(r["Label"], a, b)] = (float(r["Diff_pp"]), float(r["p_Holm"]))
    return labels, pairs


def fmt_p(p: float) -> str:
    return "n/a" if np.isnan(p) else f"{p:.2g}" if p < .001 else f"{p:.3f}"


def plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def pair_name(a: str, b: str) -> str:
    return f"{SHORT[a]}–{SHORT[b]}"


def judge_section(judge: str, res: pd.DataFrame, th_labels: dict, th_pairs: dict,
                  own_chi2: Path) -> list[str]:
    """Markdown lines for one judge: changes against the thesis tables on all prompts, the
    share of changes the thesis test already shows on the judge's own labels, and what the
    reduced set changes."""
    full = res[(res["judge"] == judge) & (res["prompt_set"] == "all")]
    red = res[(res["judge"] == judge) & (res["prompt_set"] == "reduced")]
    q = full[full["test"] == "cochran_q"].set_index("label")
    mc = full[full["test"] == "mcnemar_exact"].set_index(["label", "model_a", "model_b"])
    n_all, n_red = int(full["n_prompts"].iloc[0]), int(red["n_prompts"].iloc[0])

    out = [f"## {judge} ({JUDGE_ROLES[judge]})", ""]

    # label level
    lost = [l for l in LABELS if th_labels[l] < ALPHA and not q.loc[l, "significant"]]
    gained = [l for l in LABELS if th_labels[l] >= ALPHA and q.loc[l, "significant"]]
    n_sig = int(q["significant"].sum())
    out.append(f"Label level: Cochran's Q reached p_Holm < 0.05 for {n_sig} of 8 labels. "
               f"Thesis Table 7 had {sum(p < ALPHA for p in th_labels.values())} of 8.")
    out.append("")
    out.append("- Significant in the thesis, not under Cochran's Q: " + (", ".join(
        f"{LABEL_NAMES[l]} (Q = {q.loc[l, 'statistic']:.1f}, p_Holm = {fmt_p(q.loc[l, 'p_holm'])})"
        for l in lost) or "none") + ".")
    out.append("- Not significant in the thesis, significant under Cochran's Q: " + (", ".join(
        f"{LABEL_NAMES[l]} (Q = {q.loc[l, 'statistic']:.1f}, p_Holm = {fmt_p(q.loc[l, 'p_holm'])})"
        for l in gained) or "none") + ".")
    out.append("")

    # pair level
    lost_p, gained_p, flipped, kept = [], [], [], 0
    for label in LABELS:
        for a, b in PAIRS:
            th_diff, th_p = th_pairs[(label, a, b)]
            r = mc.loc[(label, a, b)]
            th_sig, sig = th_p < ALPHA, bool(r["significant"])
            text = (f"{LABEL_NAMES[label]}, {pair_name(a, b)}: thesis {th_diff:+.1f} pp, p_Holm = {fmt_p(th_p)}; "
                    f"paired {r['diff_pp']:+.1f} pp [{r['ci95_low']:+.1f}, {r['ci95_high']:+.1f}], "
                    f"p_Holm = {fmt_p(r['p_holm'])}")
            if th_sig and not sig:
                lost_p.append(text)
            elif sig and not th_sig:
                gained_p.append(text)
            else:
                kept += 1
                if th_sig and sig and np.sign(th_diff) != np.sign(r["diff_pp"]):
                    flipped.append(text)
    out.append(f"Pair level: {kept} of 48 pairs kept their thesis result under McNemar's test.")
    out.append("")
    for title, items in (("Significant in the thesis, not under McNemar's test", lost_p),
                         ("Not significant in the thesis, significant under McNemar's test", gained_p),
                         ("Significant in both, with opposite signs", flipped)):
        if items:
            out.append(f"- {title}:")
            out += [f"    - {t}" for t in items]
        else:
            out.append(f"- {title}: none.")
    out.append("")

    # judge or test: the thesis's test on the judge's own labels. A change it already shows comes
    # from the change of judge; a change it does not show comes from the change of test.
    changes = [("label", l) for l in lost + gained] + \
              [("pair", key) for key in [(lb, a, b) for lb in LABELS for a, b in PAIRS]
               if (th_pairs[key][1] < ALPHA) != bool(mc.loc[key, "significant"])]
    rel = own_chi2.relative_to(REPO)
    if not own_chi2.exists():
        out += [f"`{rel}` is missing, so the changes are not split between judge and test.", ""]
    else:
        own_labels, own_pairs = thesis_significance(own_chi2)
        if judge == "gpt-5.4":
            sheets = pd.ExcelFile(THESIS_TABLES).sheet_names
            same = all(pd.read_excel(THESIS_TABLES, sheet_name=s).equals(pd.read_excel(own_chi2, sheet_name=s))
                       for s in sheets)
            out.append(f"Run on `data/judgments/gpt-5.4/`, `{THESIS_SCRIPT}` "
                       + ("reproduced every cell" if same else "did not reproduce every cell")
                       + f" of `{THESIS_TABLES.relative_to(REPO)}` ({', '.join(sheets)}). Output: `{rel}`.")
            out.append("")
        by_test = [
            (kind, key) for kind, key in changes
            if ((own_labels[key] < ALPHA) if kind == "label" else (own_pairs[key][1] < ALPHA))
            != bool(q.loc[key, "significant"] if kind == "label" else mc.loc[key, "significant"])]
        n, n_test = len(changes), len(by_test)
        if n:
            names = "; ".join(f"{LABEL_NAMES[key]} (Cochran's Q)" if kind == "label"
                              else f"{LABEL_NAMES[key[0]]}, {pair_name(key[1], key[2])}"
                              for kind, key in by_test)
            out += [
                f"Sources of the {plural(n, 'change')}, from the thesis's chi-square tests on {judge}'s "
                f"own labels (`{rel}`):",
                "",
                f"- Change of judge: {n - n_test} of {n}, already present under the chi-square tests "
                f"on {judge}'s labels.",
                f"- Change of test: {n_test} of {n}" + (f", present only under the paired tests: {names}."
                                                        if n_test else "."),
                "",
            ]

    # reduced set
    q_r = red[red["test"] == "cochran_q"].set_index("label")
    mc_r = red[red["test"] == "mcnemar_exact"].set_index(["label", "model_a", "model_b"])
    diffs = []
    for label in LABELS:
        if bool(q.loc[label, "significant"]) != bool(q_r.loc[label, "significant"]):
            diffs.append(f"{LABEL_NAMES[label]}, Cochran's Q: p_Holm = {fmt_p(q.loc[label, 'p_holm'])} "
                         f"on {n_all} prompts, {fmt_p(q_r.loc[label, 'p_holm'])} on {n_red}")
        for a, b in PAIRS:
            r, rr = mc.loc[(label, a, b)], mc_r.loc[(label, a, b)]
            if bool(r["significant"]) != bool(rr["significant"]):
                diffs.append(f"{LABEL_NAMES[label]}, {pair_name(a, b)}: {r['diff_pp']:+.1f} pp, "
                             f"p_Holm = {fmt_p(r['p_holm'])} on {n_all} prompts; {rr['diff_pp']:+.1f} pp, "
                             f"p_Holm = {fmt_p(rr['p_holm'])} on {n_red}")
    if diffs:
        out.append(f"Reduced set ({n_red} prompts): {plural(len(diffs), 'result')} changed significance "
                   f"against the paired tests on {n_all} prompts.")
        out.append("")
        out += [f"- {t}" for t in diffs]
    else:
        out.append(f"Reduced set ({n_red} prompts): every label-level and pair-level result kept its "
                   f"significance from the paired tests on {n_all} prompts.")
    out.append("")
    return out


def write_note(res: pd.DataFrame, sets: dict[str, list[str]], path: Path) -> None:
    th_labels, th_pairs = thesis_significance(THESIS_TABLES)
    lines = [
        "# Significance against thesis Tables 7 and 8",
        "",
        f"Written {dt.date.today().isoformat()} by `scripts/paired_tests.py`.",
        "",
        f"- Thesis tables: `results/thesis/rs_chi2_results.xlsx`. GPT-5.4 labelled 1,440 responses "
        f"({len(sets['all'])} prompts × 4 chat models). Chi-square tests of homogeneity treated the four "
        "chat models' responses as independent samples.",
        "- Paired tests: `results/step9/paired_tests_<judge>.xlsx`. Cochran's Q tests each label across "
        "the four chat models. An exact McNemar test compares each pair of chat models.",
        f"- Holm families match `{THESIS_SCRIPT}`: 8 labels for a label-level test, 6 pairs within a "
        "label for a pair-level test. A result counts as significant at p_Holm < 0.05.",
        f"- Prompt sets: comparisons use all {len(sets['all'])} prompts. A last paragraph per judge lists "
        f"what a reduced set of {len(sets['reduced'])} prompts changes. The reduced set leaves out 46 "
        "edited prompts and the later ID of each of 6 duplicate pairs.",
        "- Pair names: GPT (GPT-5.4), Claude (Claude Sonnet 4.6), Qwen (Qwen-3.6-27B), "
        "Gemma (Gemma-4-31B-it).",
        "- Differences: each difference averages over the prompts of one set, with equal weight per "
        "prompt. It does not separate domains. It gives the first model's percent of responses with "
        "the label present minus the second model's, in percentage points (pp). Brackets hold 95% "
        f"percentile intervals from {N_BOOT:,} bootstrap resamples of prompts.",
        "- Sources of change: results for judges other than GPT-5.4 differ from the thesis in two ways. "
        "Another judge labelled the responses. Another test ran on the labels. A paragraph per judge "
        "splits the changes between both sources.",
        "",
    ]
    for judge in JUDGES:
        lines += judge_section(judge, res, th_labels, th_pairs, OUT_DIR / f"thesis_chi2_{judge}.xlsx")
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


# ---------------------------------------------------------------- main

def shown(path: Path) -> Path:
    path = path.resolve()
    return path.relative_to(REPO) if path.is_relative_to(REPO) else path


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--labels", type=Path, default=LABELS_LONG, help="labels_long.csv")
    ap.add_argument("--outdir", type=Path, default=OUT_DIR)
    args = ap.parse_args()

    df = load_labels(args.labels)
    prompts = prompt_table(df)
    sets = prompt_sets(prompts)
    weights = {pset: bootstrap_weights(len(ids)) for pset, ids in sets.items()}
    args.outdir.mkdir(parents=True, exist_ok=True)

    long = []
    for judge in JUDGES:
        sheets = {"Notes": notes(judge, sets, prompts)}
        for pset, ids in sets.items():
            x = presence(df, judge, ids)
            n = len(ids)
            boot_pct = (weights[pset] @ x.reshape(n, -1).astype(float)).reshape(N_BOOT, *x.shape[1:]) * 100 / n
            t6, t7, t8 = table6(x), table7(x), table8(x, boot_pct)
            tag = f"{pset}{n}"
            sheets[f"Table6_present_{tag}"] = t6
            sheets[f"Table7_CochranQ_{tag}"] = t7
            sheets[f"Table8_McNemar_{tag}"] = t8
            sheets[f"Table8_display_{tag}"] = table8_display(t8)
            long += long_rows(judge, pset, t7, t8)
        out = args.outdir / f"paired_tests_{judge}.xlsx"
        write_workbook(out, sheets)
        print(f"wrote    {shown(out)}")

    res = pd.DataFrame(long)
    csv_path = args.outdir / "paired_tests_long.csv"
    res.to_csv(csv_path, index=False, float_format="%.6g")
    print(f"wrote    {shown(csv_path)}  ({len(res)} rows)")

    note = args.outdir / "significance_vs_thesis.md"
    write_note(res, sets, note)
    print(f"wrote    {shown(note)}")

    summary = res.groupby(["judge", "prompt_set", "test"])["significant"].agg(["sum", "count"])
    print(summary.rename(columns={"sum": "significant", "count": "tests"}).to_string())


if __name__ == "__main__":
    main()
