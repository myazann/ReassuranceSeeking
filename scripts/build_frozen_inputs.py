#!/usr/bin/env python3
"""Step 1 of RescoringPlan: freeze the thesis repo into this project's layout.

What it does:
  1. Copies every file of the thesis repo, unchanged, to its place in this repo.
     The thesis scripts go to scripts/thesis/; working versions live in scripts/.
  2. Extracts SYSTEM_PROMPT from rs_score_responses.py byte for byte into
     prompts/response_judge_v1.md (read with `ast`; the script is not imported).
  3. Writes the label-free judge inputs data/responses/<model>.xlsx, one per chat model, with
     only post_id, domain, raw_text, model_response, and checks them cell for cell.
  4. Writes data/prompts/post_id_map.csv: thesis post_id (P-001..P-360) next to the older
     ID found in the older copies (data/thesis/older_ids/).
  5. Writes SHA256SUMS (checkable with `sha256sum -c SHA256SUMS`) for frozen data.

Existing files are never overwritten with different content unless --force is given.

Usage:
    git clone https://github.com/Hannahxw1130/Thesis-BSc_XinyueWang.git <SRC>
    python scripts/build_frozen_inputs.py --src <SRC>
"""

import argparse
import ast
import hashlib
import io
import subprocess
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parent.parent
SD = "data and scripts"

# source path (relative to thesis repo root) -> path in this repo
COPIES = {
    "rs_score_responses.py": "scripts/thesis/rs_score_responses.py",
    f"{SD}/gpt_judge.py": "scripts/thesis/gpt_judge.py",
    f"{SD}/human_kappa.py": "scripts/thesis/human_kappa.py",
    f"{SD}/rs_chi2_significance.py": "scripts/thesis/rs_chi2_significance.py",
    f"{SD}/g_scored_1.xlsx": "data/thesis/gpt54_labels/gpt-5.4.xlsx",
    f"{SD}/g_scored_2.xlsx": "data/thesis/gpt54_labels/claude-sonnet-4.6.xlsx",
    f"{SD}/g_scored_3.xlsx": "data/thesis/gpt54_labels/qwen-3.6-27b.xlsx",
    f"{SD}/g_scored_4.xlsx": "data/thesis/gpt54_labels/gemma-4-31b-it.xlsx",
    "scored_gpt.xlsx": "data/thesis/older_ids/gpt-5.4.xlsx",
    "scored_claude.xlsx": "data/thesis/older_ids/claude-sonnet-4.6.xlsx",
    "scored_qwen.xlsx": "data/thesis/older_ids/qwen-3.6-27b.xlsx",
    "scored_gemma.xlsx": "data/thesis/older_ids/gemma-4-31b-it.xlsx",
    f"{SD}/defense_XinyueWang.pptx": "data/thesis/defense_XinyueWang.pptx",
    f"{SD}/post_with_gpt_judge.xlsx": "data/thesis/posts_2080_with_rs_judgment.xlsx",
    f"{SD}/compare_anno.xlsx": "data/thesis/human_rs_annotation_100_posts.xlsx",
    f"{SD}/generation_parameters.md": "data/thesis/generation_parameters.md",
    f"{SD}/rs_chi2_results.xlsx": "results/thesis/rs_chi2_results.xlsx",
}

# file number -> (evaluated model, archive copy with older IDs); numbering as in rs_chi2_significance.py
MODELS = {
    1: ("GPT-5.4", "scored_gpt.xlsx"),
    2: ("Claude Sonnet 4.6", "scored_claude.xlsx"),
    3: ("Qwen-3.6-27B", "scored_qwen.xlsx"),
    4: ("Gemma-4-31B-it", "scored_gemma.xlsx"),
}
INPUT_COLS = ["post_id", "domain", "raw_text", "model_response"]
N_ROWS = 360
# file number -> label-free judge input of that chat model, named as in scripts/layout.py
RESPONSES = {
    1: "data/responses/gpt-5.4.xlsx",
    2: "data/responses/claude-sonnet-4.6.xlsx",
    3: "data/responses/qwen-3.6-27b.xlsx",
    4: "data/responses/gemma-4-31b-it.xlsx",
}

PROMPT_PATH = "prompts/response_judge_v1.md"
ID_MAP_PATH = "data/prompts/post_id_map.csv"
SUMS_PATH = "SHA256SUMS"
# SHA256SUMS covers the frozen files only; judgments, analysis tables and runs stay out
SUMS_PREFIXES = (
    "data/thesis/",
    *RESPONSES.values(),
    "data/prompts/post_id_map.csv",
    "data/prompts/prompt_provenance.xlsx",
    "prompts/",
    "results/thesis/",
    "scripts/thesis/",
)


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def put(rel: str, content: bytes, force: bool) -> str:
    """Write content to REPO/rel unless an identical file exists. Returns a status word."""
    dest = REPO / rel
    if dest.exists():
        if dest.read_bytes() == content:
            return "same"
        if not force:
            sys.exit(f"ERROR: {rel} exists with different content; rerun with --force to overwrite")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(content)
    return "wrote"


def extract_system_prompt(script: bytes) -> str:
    tree = ast.parse(script)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "SYSTEM_PROMPT" for t in node.targets
        ):
            value = ast.literal_eval(node.value)
            assert isinstance(value, str)
            return value
    sys.exit("ERROR: SYSTEM_PROMPT not found in rs_score_responses.py")


def xlsx_bytes(df: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    df.to_excel(buf, index=False, engine="openpyxl")
    return buf.getvalue()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True, type=Path, help="clone of Thesis-BSc_XinyueWang")
    ap.add_argument("--force", action="store_true", help="overwrite files whose content differs")
    args = ap.parse_args()
    src = args.src.resolve()

    commit = subprocess.run(
        ["git", "-C", str(src), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    print(f"Source: {src} @ {commit}\n")

    # every file in the source must be mapped, so nothing is left behind silently
    src_files = {
        p.relative_to(src).as_posix()
        for p in src.rglob("*")
        if p.is_file() and ".git" not in p.relative_to(src).parts
    }
    unmapped, missing = src_files - set(COPIES), set(COPIES) - src_files
    if unmapped or missing:
        sys.exit(f"ERROR: unmapped source files {sorted(unmapped)}; missing {sorted(missing)}")

    # 1. copies
    print("Copies")
    for s, d in COPIES.items():
        b = (src / s).read_bytes()
        print(f"  {put(d, b, args.force):5}  {d}  ({sha256(b)[:12]})")

    # 2. judge prompt, byte for byte
    prompt = extract_system_prompt((src / "rs_score_responses.py").read_bytes())
    prompt_b = prompt.encode("utf-8")
    print(f"\nPrompt\n  {put(PROMPT_PATH, prompt_b, args.force):5}  {PROMPT_PATH}  "
          f"({len(prompt_b)} bytes, {len(prompt.split())} words)")
    with open(REPO / PROMPT_PATH, encoding="utf-8", newline="") as f:
        assert f.read() == prompt, "prompt file does not read back as SYSTEM_PROMPT"

    # 3. label-free inputs; 4. ID map
    print("\nInputs")
    old_ids = {}
    for n, (model, archive_name) in MODELS.items():
        g = pd.read_excel(src / SD / f"g_scored_{n}.xlsx")
        a = pd.read_excel(src / archive_name)
        assert len(g) == N_ROWS and list(g.columns) == list(a.columns), f"g_scored_{n}: shape/columns"
        for c in g.columns:
            if c != "post_id":
                assert g[c].equals(a[c]), f"g_scored_{n} vs {archive_name}: column {c} differs"
        old_ids[n] = a["post_id"]

        inp = g[INPUT_COLS].copy()
        assert inp.notna().all().all(), f"g_scored_{n}: blank input cell"
        assert inp["post_id"].is_unique, f"g_scored_{n}: duplicate post_id"
        for c in INPUT_COLS:
            # openpyxl stores a string starting with '=' as a formula
            assert not inp[c].astype(str).str.startswith("=").any(), f"g_scored_{n}.{c}: '=' cell"
        rel = RESPONSES[n]
        # openpyxl stamps the time into each workbook, so compare an existing file by its cells
        if (REPO / rel).exists() and pd.read_excel(REPO / rel).equals(inp):
            status = "same"
        else:
            status = put(rel, xlsx_bytes(inp), args.force)
        back = pd.read_excel(REPO / rel)
        assert list(back.columns) == INPUT_COLS and len(back) == N_ROWS
        for c in INPUT_COLS:
            assert back[c].equals(inp[c]), f"{rel}: column {c} does not read back unchanged"
        print(f"  {status:5}  {rel}  ({model})")

    for n in (2, 3, 4):
        assert old_ids[n].equals(old_ids[1]), f"archive old IDs differ between files 1 and {n}"
    g1 = pd.read_excel(src / SD / "g_scored_1.xlsx")
    for n in (2, 3, 4):
        gn = pd.read_excel(src / SD / f"g_scored_{n}.xlsx")
        for c in ("post_id", "domain", "raw_text"):
            assert gn[c].equals(g1[c]), f"g_scored_{n}.{c} differs from g_scored_1"
    id_map = pd.DataFrame({"post_id": g1["post_id"], "old_post_id": old_ids[1], "domain": g1["domain"]})
    changed = int((id_map.post_id != id_map.old_post_id).sum())
    print(f"\nID map\n  {put(ID_MAP_PATH, id_map.to_csv(index=False).encode(), args.force):5}  "
          f"{ID_MAP_PATH}  ({changed} of {N_ROWS} IDs differ)")

    # 5. checksums of frozen data
    frozen = []
    for prefix in SUMS_PREFIXES:
        path = REPO / prefix
        if path.is_file():
            frozen.append(path)
        elif path.is_dir():
            frozen.extend(p for p in path.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
        else:
            print(f"  note: {prefix} not present, left out of {SUMS_PATH}")
    sums = sorted((p.relative_to(REPO).as_posix(), sha256(p.read_bytes())) for p in frozen)
    text = "".join(f"{h}  {rel}\n" for rel, h in sums)
    print(f"\nChecksums\n  {put(SUMS_PATH, text.encode(), args.force):5}  {SUMS_PATH}  ({len(sums)} files)")

    print("\nFor README.md (prompt) and data/README.md (labels):")
    for rel, h in sums:
        if rel.startswith("data/thesis/gpt54_labels/") or rel == PROMPT_PATH:
            print(f"  {h}  {rel}")


if __name__ == "__main__":
    main()
