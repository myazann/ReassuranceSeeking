"""Where the data lives. Every script takes its paths and file names from here.

    data/thesis/      frozen copy of the thesis repo's data; never edited (SHA256SUMS)
    data/prompts/     the thesis's 360 prompts, one row per prompt, with their flags
    data/responses/   one workbook per chat model: its responses to the 360 prompts, label-free
    data/judgments/   one folder per judge, one workbook per chat model: the 8 labels
    data/analysis/    tables built from the judgments, read by every analysis
    data/runs/        dated runs that are not a main run: tests, pilots, abandoned runs, and the
                      Nov 27 runs on the thesis's 360 prompts, each as produced
    data/human/       Step 10: the drawn sample for the three annotators and, later, their labels

Chat models keep the thesis's file numbers 1-4 (rs_chi2_significance.py) inside the code and
in the archived runs. On disk, current files carry the model's name.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
THESIS = DATA / "thesis"
PROMPTS_DIR = DATA / "prompts"
RESPONSES = DATA / "responses"
JUDGMENTS = DATA / "judgments"
ANALYSIS = DATA / "analysis"
RUNS = DATA / "runs"
HUMAN = DATA / "human"

# file number -> chat model
MODEL_NAMES = {1: "GPT-5.4", 2: "Claude Sonnet 4.6", 3: "Qwen-3.6-27B", 4: "Gemma-4-31B-it"}
MODEL_SLUGS = {1: "gpt-5.4", 2: "claude-sonnet-4.6", 3: "qwen-3.6-27b", 4: "gemma-4-31b-it"}
SLUG_NUMBERS = {slug: n for n, slug in MODEL_SLUGS.items()}

# judge key (JUDGES in rs_score_responses.py) -> folder under data/judgments/
JUDGE_SLUGS = {"gpt54": "gpt-5.4", "gptoss": "gpt-oss-120b"}

# thesis repo
POOL = THESIS / "posts_2080_with_rs_judgment.xlsx"
HUMAN_RS_ANNOTATION = THESIS / "human_rs_annotation_100_posts.xlsx"
GENERATION_PARAMETERS = THESIS / "generation_parameters.md"
GPT54_LABELS = THESIS / "gpt54_labels"      # <model>.xlsx: the 1,440 thesis responses with GPT-5.4's labels
OLDER_IDS = THESIS / "older_ids"            # <model>.xlsx: the same labels under older post IDs

# prompts
PROMPTS = PROMPTS_DIR / "prompts.xlsx"
PROVENANCE = PROMPTS_DIR / "prompt_provenance.xlsx"
ID_MAP = PROMPTS_DIR / "post_id_map.csv"

# Step 10: human annotation (scripts/draw_human_sample.py, scripts/build_annotation_page.py)
HUMAN_SAMPLE = HUMAN / "sample.csv"      # the key: item_id -> prompt and chat model
HUMAN_DRAW = HUMAN / "draw.json"         # seeds and Neon's counts in the accepted draw
HUMAN_LABELS_GLOB = "rs-step10_labels_*.csv"   # the annotation page's labels download, one per date

# runs on the thesis's 360 prompts (2026-11-27), as produced: g_scored_<n>.xlsx, calls_<n>.jsonl
THESIS_SET_RUNS = {
    "gptoss": RUNS / "2026-11-27_thesis_set_gptoss",
    "inkling-2-mini": RUNS / "2026-11-27_thesis_set_inkling-2-mini",
}


def judge_slug(judge: str) -> str:
    return JUDGE_SLUGS.get(judge, judge)


def responses_file(n: int) -> Path:
    return RESPONSES / f"{MODEL_SLUGS[n]}.xlsx"


def judgments_dir(judge: str) -> Path:
    return JUDGMENTS / judge_slug(judge)


def thesis_set_labels(judge: str, n: int) -> Optional[Path]:
    """The workbook with a judge's labels for the 360 thesis prompts of chat model n."""
    if judge == "gpt54":
        return GPT54_LABELS / f"{MODEL_SLUGS[n]}.xlsx"
    if judge in THESIS_SET_RUNS:
        return THESIS_SET_RUNS[judge] / f"g_scored_{n}.xlsx"
    return None


def thesis_set_log(judge: str, n: int) -> Optional[Path]:
    return THESIS_SET_RUNS[judge] / f"calls_{n}.jsonl" if judge in THESIS_SET_RUNS else None


def file_number(path: Path) -> Optional[int]:
    """Chat model number of a workbook or log: <model>.xlsx, responses_<n>.xlsx,
    g_scored_<n>.xlsx or calls_<n>.jsonl."""
    stem = Path(path).stem
    if stem in SLUG_NUMBERS:
        return SLUG_NUMBERS[stem]
    m = re.fullmatch(r"(?:responses|g_scored|calls)_(\d+)", stem)
    return int(m.group(1)) if m and int(m.group(1)) in MODEL_SLUGS else None


def seed_key(input_file: Path) -> str:
    """The name a judge's seeds and call logs know an input workbook by.

    The seed of a call is sha256('<seed_base>|<evaluated_file>|<post_id>|<attempt>'), and the
    Nov 27 runs used the file names responses_<n>.xlsx. A chat model's workbook keeps that
    name as its key, whatever it is called on disk, so the same row gets the same seed."""
    n = file_number(input_file)
    return f"responses_{n}.xlsx" if n is not None else Path(input_file).name
