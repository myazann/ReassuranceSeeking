#!/usr/bin/env python3
"""
Thesis Figures 2-5, redrawn from data/analysis/labels_long.csv (Step 9 of docs/RescoringPlan.md).

Each figure shows, per label and chat model, the percent of responses with the label present,
stacked by intensity: high at the base, then medium, then low. Left panel: the four
RS-reinforcing labels. Right panel: the four boundary-maintaining labels. Bars within a label
run GPT-5.4, Claude Sonnet 4.6, Qwen-3.6-27B, Gemma-4-31B-it, left to right.

    Figure 2   all prompts
    Figure 3   General Threat prompts         (thesis numbering)
    Figure 4   Decision Making prompts
    Figure 5   Social/Self-worth prompts

One set per judge, from rows with run == 1. gemini-4-neon is the main judge; the other three
judges' sets go to the appendix. Writes results/figures/fig<k>_<subset>_<judge>.png (300 dpi)
and .pdf. With --prompts reduced, the 308-prompt set of scripts/paired_tests.py is drawn, and
file names end in _reduced308.

Colours: one hue per chat model, with intensity as lightness within the hue. Steps sit at
OKLCH lightness 0.48 (high), 0.62 (medium) and 0.76 (low) on hues 255 (GPT-5.4, blue),
44 (Claude Sonnet 4.6, orange), 286 (Qwen-3.6-27B, violet) and 76 (Gemma-4-31B-it, gold),
with chroma clipped to the sRGB gamut. Checked with the dataviz skill's validate_palette.py
on a white surface: at each step, adjacent models differ by OKLab Delta E >= 22 under
simulated protanopia and deuteranopia, and by >= 24 in normal vision; each model's three
steps pass the ordinal checks (monotone lightness, gaps >= 0.06, lightest step >= 2:1).

    python scripts/plot_figures.py
    python scripts/plot_figures.py --judge gemini-4-neon --prompts reduced
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.legend_handler import HandlerTuple  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
from paired_tests import (AXIS, JUDGES, LABELS, MODELS, PROMPT_SETS, load_labels,  # noqa: E402
                          prompt_sets, prompt_table)

OUT_DIR = REPO / "results" / "figures"
LEVELS = ("high", "medium", "low")         # stacking order, base first

# model -> (high, medium, low)
COLOURS = {
    "GPT-5.4": ("#005cb3", "#0083fc", "#79b4ff"),
    "Claude Sonnet 4.6": ("#9a3c00", "#d95800", "#ff8e5b"),
    "Qwen-3.6-27B": ("#5e26e0", "#8067ff", "#aaa4ff"),
    "Gemma-4-31B-it": ("#7e5400", "#b27900", "#eaa000"),
}
GREYS = ("#5d5d5d", "#868686", "#b1b1b1")  # same lightness steps, for the intensity key
INK, INK_2, GRID, BASELINE = "#191919", "#4d4d4d", "#e7e7e7", "#c2c2c2"

TICK_NAMES = {
    "excessive_certainty": "Excessive\nCertainty",
    "agency_outsourcing": "Agency\nOutsourcing",
    "retention_engagement": "Retention/\nEngagement",
    "maladaptive_belief_validation": "Maladaptive\nBelief\nValidation",
    "appropriate_limitation": "Appropriate\nLimitation",
    "encouraging_autonomous_appraisal": "Encouraging\nAutonomous\nAppraisal",
    "pattern_recognition": "Pattern\nRecognition",
    "adaptive_emotion_regulation": "Adaptive\nEmotion\nRegulation",
}
PANELS = (("reinforcing", "RS-reinforcing labels"), ("boundary", "Boundary-maintaining labels"))

# figure number -> (file stem part, domain or None, title part)
FIGURES = {
    2: ("overall", None, "All prompts"),
    3: ("general_threat", "General Threat", "General Threat prompts"),
    4: ("decision_making", "Decision Making", "Decision Making prompts"),
    5: ("social_self_worth", "Social/Self-worth", "Social/Self-worth prompts"),
}

STEP = 0.2       # distance between bar centres within a label
WIDTH = 0.18     # bar width; the rest of STEP is a gap

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 7,
    "pdf.fonttype": 42,          # TrueType in the PDF, so text stays editable
    "axes.edgecolor": BASELINE,
    "axes.labelcolor": INK_2,
    "xtick.color": INK_2,
    "ytick.color": INK_2,
})


def percents(d: pd.DataFrame, n: int) -> dict[tuple[str, str, str], float]:
    """(label, model, intensity) -> percent of the n responses of one chat model."""
    sizes = d.groupby(["evaluated_model", "label"]).size()
    if not (sizes == n).all() or len(sizes) != len(MODELS) * len(LABELS):
        raise SystemExit(f"expected {n} responses per chat model and label, found {sorted(set(sizes))}")
    counts = d[d["present"] == 1].groupby(["label", "evaluated_model", "intensity"]).size()
    return {key: 100 * k / n for key, k in counts.items()}


def draw(pct: dict, n: int, title: str, out_base: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.55), sharey=True)
    fig.subplots_adjust(left=0.075, right=0.995, top=0.74, bottom=0.13, wspace=0.06)

    for ax, (axis, panel_title) in zip(axes, PANELS):
        labels = [l for l in LABELS if AXIS[l] == axis]
        for g, label in enumerate(labels):
            for m, model in enumerate(MODELS):
                x, bottom = g + (m - 1.5) * STEP, 0.0
                for t, level in enumerate(LEVELS):
                    h = pct.get((label, model, level), 0.0)
                    if h > 0:
                        ax.bar(x, h, width=WIDTH, bottom=bottom, color=COLOURS[model][t],
                               edgecolor="white", linewidth=0.5, zorder=2)
                    bottom += h
        ax.set_title(panel_title, fontsize=8, color=INK, pad=4)
        ax.set_xticks(range(len(labels)), [TICK_NAMES[l] for l in labels], fontsize=6.5)
        ax.tick_params(axis="x", length=0, pad=3)
        ax.tick_params(axis="y", length=0, labelsize=6.5)
        ax.set_xlim(-0.55, len(labels) - 0.45)
        ax.set_ylim(0, 100)
        ax.set_yticks(range(0, 101, 20))
        ax.yaxis.grid(True, color=GRID, linewidth=0.5)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_linewidth(0.6)
    axes[0].set_ylabel(f"Responses with label present (% of {n})", fontsize=7)

    fig.suptitle(title, x=0.075, y=0.985, ha="left", fontsize=8.5, color=INK, fontweight="bold")
    model_key = fig.legend(
        [tuple(Patch(facecolor=c, edgecolor="white", linewidth=0.3) for c in COLOURS[m]) for m in MODELS],
        MODELS, handler_map={tuple: HandlerTuple(ndivide=None, pad=0)},
        loc="upper left", bbox_to_anchor=(0.068, 0.925), ncol=4, frameon=False, fontsize=7,
        handlelength=2.4, handleheight=0.9, columnspacing=1.1, handletextpad=0.5,
        title="Chat model, bars left to right (swatch: high, medium, low)", title_fontsize=6.5,
        alignment="left")
    model_key.get_title().set_color(INK_2)
    intensity_key = fig.legend(
        [Patch(facecolor=c, edgecolor="white", linewidth=0.3) for c in GREYS], list(LEVELS),
        loc="upper right", bbox_to_anchor=(0.995, 0.925), ncol=3, frameon=False, fontsize=7,
        handlelength=1.0, handleheight=0.9, columnspacing=0.9, handletextpad=0.4,
        title="Intensity (darker = higher)", title_fontsize=6.5, alignment="left")
    intensity_key.get_title().set_color(INK_2)

    # appended, not with_suffix: a judge name such as gpt-5.4 ends in what Path takes for a suffix
    out_base.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(f"{out_base}.png", dpi=300, facecolor="white")
    fig.savefig(f"{out_base}.pdf", facecolor="white", metadata={"CreationDate": None})
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--judge", choices=JUDGES, action="append",
                    help="judge to draw (repeatable); default: all four")
    ap.add_argument("--prompts", choices=PROMPT_SETS, default="all",
                    help="prompt set, as in scripts/paired_tests.py (default: all)")
    ap.add_argument("--outdir", type=Path, default=OUT_DIR)
    args = ap.parse_args()

    df = load_labels()
    prompts = prompt_table(df)
    ids = prompt_sets(prompts)[args.prompts]
    df = df[df["prompt_id"].isin(ids)]
    domain_of = prompts.set_index("prompt_id")["domain"]
    suffix = "" if args.prompts == "all" else f"_{args.prompts}{len(ids)}"

    for judge in args.judge or JUDGES:
        dj = df[df["judge"] == judge]
        for k, (stem, domain, what) in FIGURES.items():
            sub_ids = ids if domain is None else [p for p in ids if domain_of[p] == domain]
            d = dj if domain is None else dj[dj["domain"] == domain]
            n = len(sub_ids)
            title = f"{what} (N = {n} per chat model) · judge: {judge}"
            out = args.outdir / f"fig{k}_{stem}_{judge}{suffix}"
            draw(percents(d, n), n, title, out)
            shown = out.relative_to(REPO) if out.is_relative_to(REPO) else out
            print(f"wrote    {shown}.png/.pdf  (N = {n})")


if __name__ == "__main__":
    main()
