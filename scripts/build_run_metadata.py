#!/usr/bin/env python3
"""Build data/analysis/run_metadata.json: the run record of Step 7 of the re-scoring plan.

One record per judge, in the order of scripts/build_labels_long.py:

    gpt-5.4         the thesis's original judge. Its labels come from the thesis, which kept no
                    call logs. Settings come from the code (get_score in scripts/thesis/
                    rs_score_responses.py, the gpt54 entry of JUDGES); dates, tokens and cost
                    stay null.
    gpt-oss-120b    secondary judge; data/runs/2026-11-27_thesis_set_gptoss/calls_<n>.jsonl
    inkling-2-mini  secondary judge; data/runs/2026-11-27_thesis_set_inkling-2-mini/calls_<n>.jsonl
    gemini-4-neon   main judge; data/judgments/gemini-4-neon/logs/<model>.jsonl, with the batch
                    manifests and request files in data/judgments/gemini-4-neon/batches/judge-gemini/

Every figure a call log holds is computed from the log. For each run-level field (model,
settings, weights, build, machine) the script checks that all calls agree. A field that
differs between calls keeps its distinct values with their call counts. Build flags are not
in the logs; they come from the Machines table of docs/REPRODUCIBILITY.md.

Each judge also gets a `retest` record for Step 6, built the same way from
data/runs/2026-12-02_retest/judgments/<judge>/. A retest that has not run yet, or is still
running, gets the calls found so far.

The figures of docs/RUNS.md for the main runs (calls, tokens, cost, hours) are checked against the
computed ones. `readme_check` lists each pair, and the summary prints the pairs that differ.

The script calls no API and writes only data/analysis/run_metadata.json.

Usage:
    python scripts/build_run_metadata.py
"""

from __future__ import annotations

import collections
import datetime as dt
import hashlib
import importlib.util
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout as L  # noqa: E402
import rs_score_responses as R  # noqa: E402
import draw_retest_sample as D  # noqa: E402

OUT = L.ANALYSIS / "run_metadata.json"
MACHINES_DOC = L.REPO / "docs" / "REPRODUCIBILITY.md"
THESIS_SCRIPT = L.REPO / "scripts" / "thesis" / "rs_score_responses.py"

# Keys in rs_score_responses.JUDGES, in the order of build_labels_long.py.
JUDGE_KEYS = ("gpt54", "gptoss", "inkling-2-mini", "gemini-4-neon")
ROLES = {
    "gpt54": "original judge of the thesis",
    "gptoss": "secondary judge",
    "inkling-2-mini": "secondary judge",
    "gemini-4-neon": "main judge",
}

ABORTED_GPTOSS = L.RUNS / "2026-11-27_gptoss_aborted"          # cancelled first attempt: a note only
GREEDY_INKLING = L.RUNS / "2026-11-26_inkling-2-mini_greedy"   # temperature-0 run: a note only
SMOKE_GPT54 = L.RUNS / "2026-11-26_smoke" / "gpt54"            # Step 2's three GPT-5.4 calls

RETEST = D.OUT                   # Step 6: data/runs/2026-12-02_retest/
RETEST_SEED_BASE = 20261202      # --seed of the open judges' second run
NEON_JOB = "judge-gemini"

# Google's price list of 2026-12-02, batch rate, USD per million tokens (docs/JUDGES.md, Batch route).
# The output rate covers thinking tokens.
NEON_BATCH_USD = {"input": 1.50, "cached_input": 0.075, "output": 7.50}
SBU_PER_H100_HOUR = 192          # Snellius gpu_h100 (docs/REPRODUCIBILITY.md, Running on Snellius)

# Log fields that belong to one call. Every other field describes the run and should hold one
# value over all calls.
PER_CALL = {
    "timestamp", "evaluated_file", "input_file", "evaluated_model", "row_index", "post_id",
    "judge_row_id", "attempt", "seed", "input_sha256", "latency_s", "reply", "finish_reason",
    "returned_model", "input_tokens", "output_tokens", "reasoning_tokens", "reasoning_text",
    "raw_output", "rendered_prompt_sha256", "request_id", "schema_valid", "error", "custom_id",
    "batch_id", "build_id", "output_types", "cached_tokens",
}
_MISSING = object()
WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}


# ============================================================
# Small helpers
# ============================================================

def rel(path: Path) -> str:
    return os.path.relpath(path, L.REPO)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def schema_sha256(schema: Any) -> Optional[str]:
    """SHA-256 of a JSON schema with sorted keys and no spaces, so equal schemas hash equal."""
    if schema is None:
        return None
    return sha256_text(json.dumps(schema, sort_keys=True, separators=(",", ":"), ensure_ascii=False))


def stamp(call: dict) -> dt.datetime:
    return dt.datetime.fromisoformat(call["timestamp"])


def iso(t: Optional[dt.datetime]) -> Optional[str]:
    return None if t is None else t.isoformat(timespec="seconds")


def hours(seconds: float) -> float:
    return round(seconds / 3600, 3)


def counts(values: Iterable[Any]) -> dict:
    """{value: number of calls}, most frequent first; None shows as "null"."""
    c = collections.Counter("null" if v is None else str(v) for v in values)
    return dict(c.most_common())


def public(d: dict) -> dict:
    """d without the working keys that start with an underscore."""
    return {k: v for k, v in d.items() if not k.startswith("_")}


def lookup(call: dict, field: str) -> Any:
    """call[field]; a dotted field reads into a nested record (environment.cuda_libs)."""
    value: Any = call
    for part in field.split("."):
        if not isinstance(value, dict) or part not in value:
            return _MISSING
        value = value[part]
    return value


def one_or_distinct(values: Iterable[Any]) -> Any:
    """The value every call shares; or {"distinct_values": [{"value", "calls"}, ...]} when the
    calls differ. A field missing from a line counts as null."""
    c: collections.Counter = collections.Counter(
        json.dumps(None if v is _MISSING else v, sort_keys=True, ensure_ascii=False) for v in values)
    if not c:
        return None
    if len(c) == 1:
        return json.loads(next(iter(c)))
    return {"distinct_values": [{"value": json.loads(k), "calls": n} for k, n in c.most_common()]}


def agreed(calls: list[dict], field: str) -> Any:
    return one_or_distinct(lookup(c, field) for c in calls)


def differs(value: Any) -> bool:
    return isinstance(value, dict) and set(value) == {"distinct_values"}


def number(n: int) -> str:
    return WORDS.get(n, f"{n:,}")


# ============================================================
# Reading
# ============================================================

def read_logs(paths: Iterable[Path]) -> tuple[list[dict], list[dict]]:
    """(calls, files) from JSONL call logs. Each call gets its log's name under "_log". A log
    that is still being written can end in a partial line; such lines are counted and skipped."""
    calls: list[dict] = []
    files: list[dict] = []
    for path in paths:
        before, bad = len(calls), 0
        with open(path, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    call = json.loads(line)
                except json.JSONDecodeError:
                    bad += 1
                    continue
                call["_log"] = path.name
                calls.append(call)
        entry = {"file": rel(path), "calls": len(calls) - before}
        if bad:
            entry["unreadable_lines"] = bad
        files.append(entry)
    return calls, files


def labels_block(folder: Path) -> dict:
    """Rows with labels in a judge's four workbooks, and where `labels_from` says they came from."""
    block: dict[str, Any] = {"folder": rel(folder), "workbooks": 0, "rows": 0, "rows_with_labels": 0}
    sources: collections.Counter = collections.Counter()
    unreadable = []
    for _, slug in sorted(L.MODEL_SLUGS.items()):
        path = folder / f"{slug}.xlsx"
        if not path.exists():
            continue
        try:
            df = pd.read_excel(path, dtype=object)
        except Exception as e:   # a workbook that a running judge is saving
            unreadable.append(f"{path.name}: {type(e).__name__}")
            continue
        block["workbooks"] += 1
        block["rows"] += len(df)
        block["rows_with_labels"] += int(df.apply(R.already_scored, axis=1).sum())
        if "labels_from" in df.columns:
            sources.update(str(v) for v in df["labels_from"] if not pd.isna(v) and str(v).strip())
    block["labels_from"] = dict(sources.most_common()) or None
    if unreadable:
        block["unreadable_workbooks"] = unreadable
    return block


def readme_machines() -> Optional[dict[str, dict[str, str]]]:
    """The Machines table of docs/REPRODUCIBILITY.md as {column: {row label: cell}}."""
    lines = MACHINES_DOC.read_text(encoding="utf-8").splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith("**Machines.**")), None)
    if start is None:
        return None
    table: list[str] = []
    for line in lines[start + 1:]:
        if line.startswith("|"):
            table.append(line)
        elif table:
            break
    if len(table) < 3:
        return None
    rows = [[c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
            for line in table]
    header, body = rows[0], rows[2:]
    return {header[k]: {row[0]: row[k] for row in body if len(row) == len(header)}
            for k in range(1, len(header))}


def load_manifests(bdir: Path) -> list[dict]:
    """Every build of a batch job, oldest first: manifest_<build>.json and manifest.json."""
    builds: dict[str, dict] = {}
    for path in sorted(bdir.glob("manifest*.json")):
        m = json.loads(path.read_text(encoding="utf-8"))
        if path.name == "manifest.json" or m["build_id"] not in builds:
            builds[m["build_id"]] = m
    return [builds[b] for b in sorted(builds)]


# ============================================================
# Blocks every logged run gets
# ============================================================

def run_fields(calls: list[dict]) -> list[str]:
    fields: set[str] = set()
    for c in calls:
        for k, v in c.items():
            if k in PER_CALL or k.startswith("_"):
                continue
            if k == "environment" and isinstance(v, dict):
                fields.update(f"environment.{s}" for s in v)
            else:
                fields.add(k)
    return sorted(fields)


def consistency_block(calls: list[dict]) -> dict:
    fields = run_fields(calls)
    values = {f: agreed(calls, f) for f in fields}
    several = {f: v["distinct_values"] for f, v in values.items() if differs(v)}
    missing = {f: n for f in fields if (n := sum(lookup(c, f) is _MISSING for c in calls))}
    return {
        "basis": "Every field on the log lines except those of one call (row, attempt, seed, time, "
                 "tokens, reply, error). environment.<key> is one key of the machine record.",
        "fields_checked": len(fields),
        "fields_with_one_value": len(fields) - len(several),
        "fields_with_several_values": several,
        "fields_missing_on_some_calls": missing,
    }


def error_type(error: Optional[str]) -> str:
    """An error message without its positions and quoted keys:
    "JSONDecodeError: Expecting ',' delimiter: line 10 column 2 (char 1188)"
    -> "JSONDecodeError: Expecting ',' delimiter"."""
    if not error:
        return "no error text"
    if error.startswith("reasoning present"):
        return "reasoning present"
    m = re.match(r"(\w+)(?: at '[^']*')?: (.*)", error, re.S)
    if not m:
        return error.strip()[:120]
    message = re.sub(r":? line \d+ column \d+ \(char \d+\)$", "", m.group(2).strip())
    message = re.sub(r" \([^()]*\)$", "", message)    # ('obvidence' was unexpected)
    return f"{m.group(1)}: {message}"


def call_block(calls: list[dict]) -> dict:
    rows: dict[tuple, list[dict]] = {}
    for c in calls:
        rows.setdefault((c.get("evaluated_file"), c.get("post_id")), []).append(c)
    failed = []
    for (_, post_id), row_calls in rows.items():
        passed = any(c.get("schema_valid") for c in row_calls)
        for k, c in enumerate(row_calls, start=1):
            if c.get("schema_valid"):
                continue
            item = {"evaluated_model": c.get("evaluated_model"), "post_id": post_id, "attempt": k}
            if c.get("build_id"):
                item["build_id"] = c["build_id"]
            if c.get("output_types") is not None:
                item["output_types"] = c["output_types"]
            item.update(finish_reason=c.get("finish_reason"), error=c.get("error"),
                        row_got_valid_reply=passed)
            failed.append(item)
    return {
        "basis": "A row is one response: one chat model's response to one prompt. A row's first call "
                 "in log order is its first attempt. Each later call for the same row is a retry. "
                 "attempt in failed_attempt_list counts a row's calls in log order.",
        "calls": len(calls),
        "rows": len(rows),
        "first_attempts": len(rows),
        "retries": len(calls) - len(rows),
        "attempt_field_as_logged": counts(c.get("attempt") for c in calls),
        "finish_reasons": counts(c.get("finish_reason") for c in calls),
        "failed_attempts": len(failed),
        "failed_by_error_type": counts(error_type(f["error"]) for f in failed),
        "failed_attempt_list": failed,
        "rows_without_valid_reply": sum(not any(c.get("schema_valid") for c in rc) for rc in rows.values()),
        "rows_per_evaluated_model": counts(rc[0].get("evaluated_model") for rc in rows.values()),
    }


def token_block(calls: list[dict]) -> dict:
    def total(field: str) -> int:
        return sum(c[field] for c in calls if isinstance(c.get(field), (int, float)))

    cached_logged = any("cached_tokens" in c for c in calls)
    return {
        "basis": "Sums over every logged call, failed attempts included. Output includes reasoning.",
        "input": total("input_tokens"),
        "cached_input": total("cached_tokens") if cached_logged else None,
        "calls_with_cached_input": (sum((c.get("cached_tokens") or 0) > 0 for c in calls)
                                    if cached_logged else None),
        "output": total("output_tokens"),
        "reasoning": total("reasoning_tokens"),
        "largest_output_in_one_call": max((c.get("output_tokens") or 0 for c in calls), default=None),
        "calls_without_token_counts": sum(c.get("input_tokens") is None or c.get("output_tokens") is None
                                          for c in calls),
    }


def file_spans(calls: list[dict]) -> list[dict]:
    """Per log file: first call's start, last call's start, and the last call's end (its start
    plus latency_s). Ties in the second-resolution timestamps go to the later line."""
    by_file: dict[str, list[dict]] = {}
    for c in calls:
        by_file.setdefault(c["_log"], []).append(c)
    spans = []
    for name, cs in by_file.items():
        timed = [(stamp(c), i, c) for i, c in enumerate(cs) if c.get("timestamp")]
        if not timed:
            continue
        first = min(timed, key=lambda x: (x[0], x[1]))[0]
        last, _, last_call = max(timed, key=lambda x: (x[0], x[1]))
        end = last + dt.timedelta(seconds=float(last_call.get("latency_s") or 0))
        spans.append({"file": name, "calls": len(cs),
                      "cuda_visible_devices": agreed(cs, "cuda_visible_devices"),
                      "first_call": iso(first), "last_call": iso(last), "last_call_ended": iso(end),
                      "wall_hours": hours((end - first).total_seconds()),
                      "_start": first, "_end": end})
    return spans


def dates_block(calls: list[dict], spans: list[dict]) -> dict:
    stamps = [stamp(c) for c in calls if c.get("timestamp")]
    return {
        "first_call": iso(min(stamps, default=None)),
        "last_call": iso(max(stamps, default=None)),
        "timestamp_meaning": "start of the call, UTC",
        "run_start": iso(min((s["_start"] for s in spans), default=None)),
        "run_end": iso(max((s["_end"] for s in spans), default=None)),
        "run_bounds_basis": "first call's start; latest end of a log's last call (start plus latency_s)",
    }


def settings_block(key: str, calls: list[dict]) -> dict:
    spec = R.JUDGES[key]
    block = {
        "reasoning": agreed(calls, "reasoning"),
        "temperature": agreed(calls, "temperature"),
        "max_output_tokens": agreed(calls, "max_output_tokens"),
    }
    if spec.backend == "llamacpp":
        block["output_format"] = {
            "reply_format": agreed(calls, "output_format"),
            "grammar": agreed(calls, "grammar"),
            "json": "No grammar or schema constrained generation. Each reply was parsed as JSON and "
                    "checked against RS_SCORE_SCHEMA after generation.",
            "schema_sha256": schema_sha256(R.RS_SCORE_SCHEMA),
        }
    elif spec.backend == "gemini":
        block["seed"] = agreed(calls, "seed")
        block["output_format"] = {
            "json": "responseMimeType application/json, with RS_SCORE_SCHEMA as responseJsonSchema. "
                    "Each reply was checked against the schema at ingest.",
            "schema_sha256": schema_sha256(R.RS_SCORE_SCHEMA),
        }
    else:
        block["seed"] = agreed(calls, "seed")
        block["output_format"] = {
            **openai_format(R.openai_judge_request(spec, "")),
            "source": "openai_judge_request in scripts/rs_score_responses.py; the call logs do not "
                      "record the format",
        }
    block["prompt_sha256"] = agreed(calls, "prompt_sha256")
    block["row_id_source"] = agreed(calls, "row_id_source")
    return block


def spec_check(key: str, rec: dict, seed_base_expected: Optional[int]) -> dict:
    """Logged settings against the judge's entry in JUDGES as it stands today."""
    spec = R.JUDGES[key]
    s = rec["settings"]
    pairs = {
        "model": (rec["model"], spec.model),
        "reasoning": (s["reasoning"], spec.reasoning),
        "temperature": (s["temperature"], spec.temperature),
        "max_output_tokens": (s["max_output_tokens"], spec.max_output_tokens),
    }
    if "weights" in rec:
        sampler = rec["decoding"]["sampler"] if isinstance(rec["decoding"]["sampler"], dict) else {}
        pairs.update({
            "revision": (rec["weights"]["revision"], spec.revision),
            "file_sha256": (rec["weights"]["file_sha256"], spec.file_sha256),
            "n_ctx": (rec["llama_cpp"]["n_ctx"], spec.n_ctx),
            "output_format": (s["output_format"]["reply_format"], spec.output_format),
            "grammar": (s["output_format"]["grammar"], spec.grammar),
            "top_k": (sampler.get("top_k"), spec.top_k),
            "top_p": (sampler.get("top_p"), spec.top_p),
            "min_p": (sampler.get("min_p"), spec.min_p),
            "seed_base": (rec["decoding"]["seed_base"], seed_base_expected),
        })
    disagree = {name: {"logged": a, "expected": b} for name, (a, b) in pairs.items() if a != b}
    return {
        "source": f"JUDGES['{key}'] in scripts/rs_score_responses.py"
                  + (f"; expected seed_base {seed_base_expected}" if "weights" in rec else ""),
        "fields_compared": sorted(pairs),
        "all_agree": not disagree,
        "disagreements": disagree,
    }


# ============================================================
# Local judges: weights, build, machine, GPU hours
# ============================================================

def gpu_model(calls: list[dict]) -> Any:
    """The GPU model nvidia-smi listed, when every GPU it listed on a call has the same name."""
    def one(c: dict) -> Any:
        names = sorted(set(c.get("gpus") or []))
        return names[0] if len(names) == 1 else names or None
    return one_or_distinct(one(c) for c in calls)


def per_gpu(calls: list[dict], key: str) -> Any:
    """One key of environment.gpu_details (driver, compute_cap) over all GPUs and calls."""
    def one(c: dict) -> Any:
        details = lookup(c, "environment.gpu_details")
        if details is _MISSING or not details:
            return None
        values = sorted({g.get(key) for g in details})
        return values[0] if len(values) == 1 else values
    return one_or_distinct(one(c) for c in calls)


def seed_check(calls: list[dict]) -> dict:
    """Each call's seed recomputed from its seed_base, evaluated_file, post_id and attempt."""
    checked = [c for c in calls if c.get("seed_base") is not None]
    match = sum(R.call_seed(c["seed_base"], c["evaluated_file"], c["post_id"], c["attempt"]) == c.get("seed")
                for c in checked)
    return {"calls_checked": len(checked), "calls_matching_seed_scheme": match}


def build_record(gpu: Any, llama_system_info: Any) -> dict:
    """Build flags and CUDA toolkit from the Machines table of docs/REPRODUCIBILITY.md. The column is the one
    whose GPU row names the GPU model of the logs."""
    source = "docs/REPRODUCIBILITY.md, Machines table"
    machines = readme_machines()
    if machines is None:
        return {"source": source, "cmake_args": None, "problem": "Machines table not found in docs/REPRODUCIBILITY.md"}
    columns = [col for col, rows in machines.items() if isinstance(gpu, str)
               and gpu in next((cell for label, cell in rows.items() if label.startswith("GPU")), "")]
    if len(columns) != 1:
        return {"source": source, "cmake_args": None,
                "problem": f"{len(columns)} Machines columns name the GPU model {gpu!r}"}
    rows = machines[columns[0]]
    flags_cell = next((cell for label, cell in rows.items() if label.startswith("Build flags")), None)
    flags = re.search(r"`([^`]*)`", flags_cell or "")
    block = {
        "source": f"{source}, column '{columns[0]}'. The call logs do not record build flags.",
        "cmake_args": flags.group(1) if flags else None,
        "cmake_args_cell": flags_cell,
        "cuda_toolkit_of_build": next((cell for label, cell in rows.items()
                                       if label.startswith("CUDA toolkit")), None),
    }
    arch = re.search(r"CMAKE_CUDA_ARCHITECTURES=(\d+)", block["cmake_args"] or "")
    logged = re.search(r"ARCHS = (\d+)", llama_system_info if isinstance(llama_system_info, str) else "")
    if arch and logged:
        block["cuda_architecture_matches_llama_system_info"] = int(arch.group(1)) * 10 == int(logged.group(1))
    return block


def local_blocks(calls: list[dict]) -> dict:
    """Weights, llama.cpp settings, GPU, decoding and machine record of a llama.cpp judge."""
    model = agreed(calls, "model")
    repo = file = None
    if isinstance(model, str):
        parts = model.split("/")
        repo, file = "/".join(parts[:2]), "/".join(parts[2:])
    gpu = gpu_model(calls)
    system_info = agreed(calls, "environment.llama_system_info")
    return {
        "weights": {
            "gguf_repo": repo,
            "gguf_file": file,
            "revision": agreed(calls, "model_revision"),
            "file_sha256": agreed(calls, "model_file_sha256"),
            "chat_template_sha256": agreed(calls, "chat_template_sha256"),
            "template_date": agreed(calls, "template_date"),
        },
        "llama_cpp": {
            "llama_cpp_python": agreed(calls, "llama_cpp_python"),
            "n_ctx": agreed(calls, "n_ctx"),
            "n_gpu_layers": agreed(calls, "n_gpu_layers"),
            "swa_full": agreed(calls, "swa_full"),
            "flash_attn": agreed(calls, "flash_attn"),
            "cache_cleared_per_row": agreed(calls, "cache_cleared_per_row"),
            "main_gpu": agreed(calls, "main_gpu"),
        },
        "gpu": {
            "model": gpu,
            "gpus_listed_by_nvidia_smi": agreed(calls, "gpus"),
            "cuda_visible_devices": agreed(calls, "cuda_visible_devices"),
        },
        "decoding": {
            "temperature": agreed(calls, "temperature"),
            "sampler": agreed(calls, "sampler"),
            "seed_base": agreed(calls, "seed_base"),
            "seed_scheme": agreed(calls, "seed_scheme"),
            "seeds": seed_check(calls),
        },
        "machine": {
            "source": "the environment record on each call log line (environment() in "
                      "scripts/rs_score_responses.py)",
            "driver": per_gpu(calls, "driver"),
            "compute_capability": per_gpu(calls, "compute_cap"),
            "gpu_details": agreed(calls, "environment.gpu_details"),
            "cuda_libs": agreed(calls, "environment.cuda_libs"),
            "llama_system_info": system_info,
            "llama_cpp_python": agreed(calls, "environment.llama_cpp_python"),
            "python": agreed(calls, "environment.python"),
            "os": agreed(calls, "environment.os"),
            "cpu": agreed(calls, "environment.cpu"),
            "build": build_record(gpu, system_info),
        },
    }


def gpu_hours_block(calls: list[dict], spans: list[dict], gpu: Any, per_card: bool) -> dict:
    wall = sum((s["_end"] - s["_start"]).total_seconds() for s in spans)
    call_seconds = sum(float(c.get("latency_s") or 0) for c in calls)
    block: dict[str, Any] = {
        "gpu": gpu,
        "basis": "wall_hours: per log file, the last call's start minus the first call's start, plus the "
                 "last call's latency; summed over the log files. Each file ran on one GPU at a time. "
                 "call_hours: the sum of latency_s over all calls. Model load comes before a log's "
                 "first call. Neither figure includes it.",
        "wall_hours": hours(wall),
        "call_hours": hours(call_seconds),
        "mean_seconds_per_call": round(call_seconds / len(calls), 2) if calls else None,
        "mean_basis": f"latency_s averaged over all {len(calls):,} logged calls, failed attempts included. "
                      "It does not cover model load.",
        "per_log_file": [public(s) for s in spans],
    }
    if per_card:
        cards: dict[str, list[dict]] = {}
        for s in spans:
            cards.setdefault(json.dumps(s["cuda_visible_devices"]), []).append(s)
        block["per_card"] = [{
            "cuda_visible_devices": json.loads(card),
            "files": [s["file"] for s in ss],
            "start": iso(min(s["_start"] for s in ss)),
            "end": iso(max(s["_end"] for s in ss)),
            "wall_clock_hours": hours((max(s["_end"] for s in ss) - min(s["_start"] for s in ss)).total_seconds()),
        } for card, ss in cards.items()]
        block["wall_clock_hours_longest_card"] = max((c["wall_clock_hours"] for c in block["per_card"]),
                                                     default=None)
    if isinstance(gpu, str) and "H100" in gpu:
        block["sbu_from_wall_hours"] = round(wall / 3600 * SBU_PER_H100_HOUR)
        block["sbu_rate"] = f"{SBU_PER_H100_HOUR} SBU per H100-hour (docs/REPRODUCIBILITY.md, Running on Snellius)"
    return block


# ============================================================
# Gemini 4 Neon: request files, cost, batches
# ============================================================

def neon_cost(calls: list[dict]) -> dict:
    inp = sum(c.get("input_tokens") or 0 for c in calls)
    cached = sum(c.get("cached_tokens") or 0 for c in calls)
    out = sum(c.get("output_tokens") or 0 for c in calls)
    usd = {
        "input_non_cached": (inp - cached) * NEON_BATCH_USD["input"] / 1e6,
        "input_cached": cached * NEON_BATCH_USD["cached_input"] / 1e6,
        "output": out * NEON_BATCH_USD["output"] / 1e6,
    }
    return {
        "rate_usd_per_million_tokens": NEON_BATCH_USD,
        "rate_source": "Google's price list of 2026-12-02, batch rate (docs/JUDGES.md, Batch route). "
                       "The output rate covers thinking tokens.",
        "tokens": {"input_non_cached": inp - cached, "input_cached": cached, "output": out},
        "usd": {k: round(v, 4) for k, v in usd.items()},
        "usd_total": round(sum(usd.values()), 2),
        "cache_saving_usd": round(cached * (NEON_BATCH_USD["input"] - NEON_BATCH_USD["cached_input"]) / 1e6, 2),
    }


def batches_block(manifests: list[dict], calls: list[dict], bdir: Path) -> dict:
    builds = []
    for m in manifests:
        own = [c for c in calls if c.get("build_id") == m["build_id"]]
        results = 0
        for b in m.get("batches", []):
            path = bdir / "results" / f"{Path(b['shard']).stem}_results.jsonl"
            if path.exists():
                with open(path, encoding="utf-8") as f:
                    results += sum(1 for line in f if line.strip())
        builds.append({
            "build_id": m["build_id"],
            "built": m.get("built"),
            "requests": sum(s["requests"] for s in m.get("shards", [])),
            "shards": len(m.get("shards", [])),
            "batches_submitted": len(m.get("batches", [])),
            "batches_ingested": sum(bool(b.get("ingested")) for b in m.get("batches", [])),
            "result_lines_fetched": results,
            "calls_logged": len(own),
            "cost_usd": neon_cost(own)["usd_total"] if own else None,
            "batches": [{"batch_id": b["batch_id"], "shard": b["shard"], "submitted": b.get("submitted"),
                         "ingested_at": b.get("ingested_at")} for b in m.get("batches", [])],
        })
    return {"folder": rel(bdir), "builds": builds}


def gemini_config(config: dict) -> dict:
    """A generationConfig with its responseJsonSchema replaced by the schema's SHA-256."""
    c = dict(config)
    if "responseJsonSchema" in c:
        c["responseJsonSchema_sha256"] = schema_sha256(c.pop("responseJsonSchema"))
    return c


def requests_block(manifests: list[dict], bdir: Path) -> dict:
    """The request files as sent: generationConfig and system instruction of every request."""
    configs, prompts, keys = [], [], set()
    missing = []
    for m in manifests:
        for shard in m.get("shards", []):
            path = bdir / shard["file"]
            if not path.exists():
                missing.append(shard["file"])
                continue
            with open(path, encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    body = json.loads(line)["request"]
                    config = body.get("generationConfig") or {}
                    keys.update(config)
                    configs.append(gemini_config(config))
                    parts = (body.get("systemInstruction") or {}).get("parts") or []
                    prompts.append(sha256_text("".join(p.get("text", "") for p in parts)))
    expected = gemini_config(R.gemini_judge_request(R.JUDGES["gemini-4-neon"], "")["generationConfig"])
    config = one_or_distinct(configs)
    block = {
        "source": f"request files in {rel(bdir)}/requests/, one line per request as sent",
        "requests_read": len(configs),
        "generation_config": config,
        "matches_gemini_judge_request": config == expected,
        "system_instruction_sha256": one_or_distinct(prompts),
        "sampling_keys_sent": sorted(keys & {"temperature", "topP", "topK", "seed", "candidateCount"}),
    }
    if missing:
        block["request_files_missing"] = missing
    return block


def neon_dates(calls: list[dict], manifests: list[dict]) -> dict:
    stamps = [stamp(c) for c in calls if c.get("timestamp")]
    batches = [b for m in manifests for b in m.get("batches", [])]
    submitted = [b["submitted"] for b in batches if b.get("submitted")]
    ingested = [b["ingested_at"] for b in batches if b.get("ingested_at")]
    return {
        "first_call": iso(min(stamps, default=None)),
        "last_call": iso(max(stamps, default=None)),
        "timestamp_meaning": "ingest time of the call's batch, UTC: scripts/api_batch.py stamps a log line "
                             "when it ingests the result. Google's result files carry no call times.",
        "run_start": min(submitted, default=None),
        "run_end": max(ingested, default=None),
        "run_bounds_basis": "first batch submission and last batch ingest, from the batch manifests",
    }


# ============================================================
# One logged run (a main run or a retest)
# ============================================================

def logged_run(key: str, calls: list[dict], seed_base_expected: Optional[int],
               manifests: Optional[list[dict]] = None, bdir: Optional[Path] = None) -> dict:
    """The blocks of a run with call logs, in record order. model, provider and route come first;
    the caller puts its own header keys before them."""
    spec = R.JUDGES[key]
    spans = file_spans(calls)
    mode = agreed(calls, "mode")
    route = {
        "llamacpp": "llama-cpp-python, one call at a time (scripts/rs_score_responses.py)",
        "gemini": f"Google Batch API (scripts/api_batch.py, job {NEON_JOB})",
        "openai": ("OpenAI Batch API (scripts/api_batch.py)" if mode == "batch" else
                   "OpenAI Responses API, one call at a time (scripts/rs_score_responses.py)"),
    }[spec.backend]
    rec: dict[str, Any] = {
        "model": agreed(calls, "model"),
        "provider": agreed(calls, "provider"),
        "route": route,
        "returned_model_ids": counts(c.get("returned_model") for c in calls),
        "settings": settings_block(key, calls),
    }
    if spec.backend == "gemini":
        rec["requests_as_sent"] = requests_block(manifests or [], bdir)
        config = rec["requests_as_sent"]["generation_config"]
        if isinstance(config, dict) and not differs(config):
            rec["settings"]["reasoning_as_sent"] = (config.get("thinkingConfig") or {}).get("thinking_level")
            rec["settings"]["max_output_tokens_as_sent"] = config.get("maxOutputTokens")
    if spec.backend == "llamacpp":
        rec.update(local_blocks(calls))
    rec["checked_against_JUDGES"] = spec_check(key, rec, seed_base_expected)
    rec["dates"] = neon_dates(calls, manifests or []) if spec.backend == "gemini" else dates_block(calls, spans)
    rec["calls"] = call_block(calls)
    rec["tokens"] = token_block(calls)
    if spec.backend == "llamacpp":
        rec["gpu_hours"] = gpu_hours_block(calls, spans, rec["gpu"]["model"], per_card=key == "inkling-2-mini")
    elif spec.backend == "gemini":
        rec["cost"] = neon_cost(calls)
        rec["batches"] = batches_block(manifests or [], calls, bdir)
    else:
        rec["cost"] = None
    rec["consistency"] = consistency_block(calls)
    return rec


def logged_null_fields(key: str) -> dict:
    """Null fields of a logged run, with the reason for each."""
    backend = R.JUDGES[key].backend
    if backend == "llamacpp":
        return {
            "tokens.cached_input": "Not logged. The script clears llama.cpp's cache before every row. No row "
                                   "reuses cached prompt tokens.",
            "tokens.calls_with_cached_input": "Not logged, as for tokens.cached_input.",
            "llama_cpp.main_gpu": "Logged as null: the run set no main GPU. CUDA_VISIBLE_DEVICES chose the card.",
        }
    if backend == "gemini":
        return {
            "settings.temperature": "Logged as null: the requests sent no temperature. Google's own sampling "
                                    "applied.",
            "settings.seed": "Logged as null: the requests sent no seed.",
        }
    return {
        "settings.seed": "Logged as null: the request sends no seed.",
        "tokens.cached_input": "scripts/rs_score_responses.py does not log OpenAI's cached-token count.",
        "tokens.calls_with_cached_input": "Not logged, as for tokens.cached_input.",
        "cost": "The repo records no GPT-5.4 price per token. The token counts are in tokens.",
    }


# ============================================================
# GPT-5.4: the thesis call
# ============================================================

def openai_format(request: dict) -> dict:
    fmt = (request.get("text") or {}).get("format") or {}
    return {
        "json": "OpenAI structured output: text.format of type json_schema",
        "type": fmt.get("type"),
        "name": fmt.get("name"),
        "strict": fmt.get("strict"),
        "schema_sha256": schema_sha256(fmt.get("schema")),
    }


def request_settings(request: dict) -> dict:
    system = next((m["content"] for m in request.get("input", []) if m.get("role") == "system"), "")
    return {
        "model": request.get("model"),
        "reasoning": (request.get("reasoning") or {}).get("effort"),
        "temperature": request.get("temperature"),
        "max_output_tokens": request.get("max_output_tokens"),
        "store": request.get("store"),
        "output_format": openai_format(request),
        "prompt_sha256": sha256_text(system),
    }


def thesis_request() -> dict:
    """The keyword arguments get_score in the thesis script passes to client.responses.create.
    A stub client records them and raises, so nothing is sent."""
    spec = importlib.util.spec_from_file_location("thesis_rs_score_responses", THESIS_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    captured: dict = {}

    class Responses:
        @staticmethod
        def create(**kwargs: Any) -> None:
            captured.update(kwargs)
            raise RuntimeError("stub client: request recorded and not sent")

    class StubClient:
        responses = Responses()

    result = module.get_score(StubClient(), "judge input", max_retries=1)
    assert not result["ok"] and captured, "get_score did not reach the client"
    return captured


# ============================================================
# Figures of docs/RUNS.md
# ============================================================

README_SECTIONS = {
    "gptoss": "docs/RUNS.md, section 'Full run of gpt-oss-120b (Step 4, 2026-11-27)'",
    "inkling-2-mini": "docs/RUNS.md, section 'Full run of Inkling 2 Mini at temperature 1.0 (Step 4, 2026-11-27)'",
    "gemini-4-neon": "docs/RUNS.md, section 'Full run of Gemini 4 Neon (2026-12-02)'; docs/JUDGES.md, section 'Batch route'",
}
README_HOURS = {
    "gptoss": "5.3 H100 hours in all (about 1,020 SBU)",
    "inkling-2-mini": "19.5 RTX 4090 hours of call time, 9.8 h on two cards",
}


def failed_with(rec: dict, prefix: str) -> int:
    return sum(n for k, n in rec["calls"]["failed_by_error_type"].items() if k.startswith(prefix))


def build_cost(rec: dict, build_id: str) -> Optional[float]:
    return next((b["cost_usd"] for b in rec["batches"]["builds"] if b["build_id"] == build_id), None)


# (figure, value in docs/RUNS.md, decimals it rounds to, value from the record)
README_FIGURES: dict[str, list[tuple[str, float, int, Callable[[dict], Any]]]] = {
    "gptoss": [
        ("calls", 1452, 0, lambda r: r["calls"]["calls"]),
        ("first attempts", 1440, 0, lambda r: r["calls"]["first_attempts"]),
        ("retries", 12, 0, lambda r: r["calls"]["retries"]),
        ("failed attempts with a misspelled or extra key", 10, 0,
         lambda r: failed_with(r, "ValidationError: Additional properties")),
        ("failed attempts with malformed JSON", 2, 0, lambda r: failed_with(r, "JSONDecodeError")),
        ("input tokens, millions", 8.41, 2, lambda r: r["tokens"]["input"] / 1e6),
        ("output tokens, millions", 2.08, 2, lambda r: r["tokens"]["output"] / 1e6),
        ("reasoning tokens, millions", 1.67, 2, lambda r: r["tokens"]["reasoning"] / 1e6),
        ("seconds per call, mean over all calls", 13.0, 1, lambda r: r["gpu_hours"]["mean_seconds_per_call"]),
        ("H100 hours, from wall_hours", 5.3, 1, lambda r: r["gpu_hours"]["wall_hours"]),
        ("H100 hours, from call_hours", 5.3, 1, lambda r: r["gpu_hours"]["call_hours"]),
        ("SBU (docs/RUNS.md: about 1,020), from wall_hours", 1020, -1, lambda r: r["gpu_hours"]["sbu_from_wall_hours"]),
    ],
    "inkling-2-mini": [
        ("calls", 1442, 0, lambda r: r["calls"]["calls"]),
        ("first attempts", 1440, 0, lambda r: r["calls"]["first_attempts"]),
        ("retries", 2, 0, lambda r: r["calls"]["retries"]),
        ("failed attempts with malformed JSON", 2, 0, lambda r: failed_with(r, "JSONDecodeError")),
        ("input tokens, millions", 9.53, 2, lambda r: r["tokens"]["input"] / 1e6),
        ("output tokens, millions", 4.25, 2, lambda r: r["tokens"]["output"] / 1e6),
        ("reasoning tokens, millions", 3.69, 2, lambda r: r["tokens"]["reasoning"] / 1e6),
        ("RTX 4090 hours of call time, from call_hours", 19.5, 1, lambda r: r["gpu_hours"]["call_hours"]),
        ("RTX 4090 hours, from wall_hours", 19.5, 1, lambda r: r["gpu_hours"]["wall_hours"]),
        ("hours on two cards, longest card", 9.8, 1, lambda r: r["gpu_hours"]["wall_clock_hours_longest_card"]),
    ],
    "gemini-4-neon": [
        ("calls", 1441, 0, lambda r: r["calls"]["calls"]),
        ("first attempts", 1440, 0, lambda r: r["calls"]["first_attempts"]),
        ("retries", 1, 0, lambda r: r["calls"]["retries"]),
        ("failed attempts with malformed JSON", 1, 0, lambda r: failed_with(r, "JSONDecodeError")),
        ("input tokens, millions", 10.57, 2, lambda r: r["tokens"]["input"] / 1e6),
        ("output tokens, millions", 2.48, 2, lambda r: r["tokens"]["output"] / 1e6),
        ("thinking tokens, millions", 1.99, 2, lambda r: r["tokens"]["reasoning"] / 1e6),
        ("cached input tokens", 370101, 0, lambda r: r["tokens"]["cached_input"]),
        ("calls with cached input", 80, 0, lambda r: r["tokens"]["calls_with_cached_input"]),
        ("cost at the batch rate, USD", 33.89, 2, lambda r: r["cost"]["usd_total"]),
        ("cost of the 20-call test build 20261202T180757Z, USD", 0.47, 2,
         lambda r: build_cost(r, "20261202T180757Z")),
        ("cache saving, USD", 0.53, 2, lambda r: r["cost"]["cache_saving_usd"]),
    ],
}


def readme_check(key: str, rec: dict) -> Optional[dict]:
    if key not in README_FIGURES:
        return None
    rows = []
    for figure, readme, digits, get in README_FIGURES[key]:
        try:
            value = get(rec)
        except (KeyError, TypeError):
            value = None
        shown = None if value is None else (round(value, digits) if digits > 0 else int(round(value, digits)))
        rows.append({"figure": figure, "readme": readme, "computed": shown,
                     "computed_unrounded": value, "agrees": shown == readme})
    return {"source": README_SECTIONS[key],
            "rounding": "computed values rounded to the precision of docs/RUNS.md before comparing",
            "all_agree": all(r["agrees"] for r in rows), "figures": rows}


# ============================================================
# Notes
# ============================================================

def failed_note(rec: dict) -> Optional[str]:
    failed = rec["calls"]["failed_attempt_list"]
    if not failed or not all(f["attempt"] == 1 and f["row_got_valid_reply"] for f in failed):
        return None
    n = len(failed)
    if n == 1:
        return "The one failed attempt was a first attempt. Its row got a valid reply on the second attempt."
    lead = "Both" if n == 2 else f"All {n:,}"
    return (f"{lead} failed attempts were first attempts. "
            f"Each of the {number(n)} rows got a valid reply on its second attempt.")


def archived_run(path: Path) -> Optional[dict]:
    """Calls, rows, dates and hours of an archived run, for its note."""
    calls, _ = read_logs(sorted(path.glob("calls_*.jsonl")))
    if not calls:
        return None
    spans = file_spans(calls)
    c = call_block(calls)
    return {"calls": c["calls"], "rows": c["rows"], "blank": c["rows_without_valid_reply"],
            "start": iso(min(s["_start"] for s in spans)), "end": iso(max(s["_end"] for s in spans)),
            "wall_hours": hours(sum((s["_end"] - s["_start"]).total_seconds() for s in spans)),
            "call_hours": hours(sum(float(x.get("latency_s") or 0) for x in calls))}


def archived_note(path: Path, what: str, gpu: str, figure: str) -> tuple[str, Optional[dict]]:
    run = archived_run(path)
    if run is None:
        return f"{what} ({rel(path)}/) has no call logs. This record does not count it.", None
    blank = (f"All {run['rows']:,} rows it reached got a valid reply." if run["blank"] == 0 else
             f"{number(run['blank']).capitalize()} of its {run['rows']:,} rows got no valid reply.")
    return (f"{what} ({rel(path)}/) ran {run['calls']:,} calls from {run['start']} to {run['end']}. "
            f"This record does not count its calls. {blank} "
            f"Its logs span {run['wall_hours']:.2f} {gpu} hours of wall time, computed as for the main run. "
            f"Its call time sums to {run['call_hours']:.2f} hours. {figure}"), run


# ============================================================
# Records
# ============================================================

def header(key: str) -> dict:
    return {"judge": L.judge_slug(key), "role": ROLES[key], "key_in_scripts": key}


def gpt54_record() -> dict:
    key = "gpt54"
    thesis = request_settings(thesis_request())
    current = request_settings(R.openai_judge_request(R.JUDGES[key], "judge input"))
    agree = {k: thesis[k] == current[k] for k in thesis}
    smoke_calls, _ = read_logs(sorted(SMOKE_GPT54.glob("calls_*.jsonl")))
    smoke_day = iso(min(map(stamp, smoke_calls)))[:10] if smoke_calls else None
    rec: dict[str, Any] = {
        **header(key),
        "model": thesis["model"],
        "provider": "openai",
        "route": "OpenAI Responses API, one call at a time (get_score in scripts/thesis/rs_score_responses.py)",
        "sources": {
            "labels": rel(L.GPT54_LABELS),
            "settings": [rel(THESIS_SCRIPT) + ": get_score",
                         "scripts/rs_score_responses.py: JUDGES['gpt54'] and openai_judge_request"],
            "call_logs": None,
        },
        "labels": labels_block(L.judgments_dir(key)),
        "returned_model_ids": None,
        "returned_model_ids_from_retest": None,   # filled in main() from the retest record
        "returned_model_ids_from_smoke_run": {
            "source": f"{rel(SMOKE_GPT54)}/: Step 2's smoke run, {len(smoke_calls)} calls through "
                      "scripts/rs_score_responses.py",
            "first_call": iso(min(map(stamp, smoke_calls))) if smoke_calls else None,
            "ids": counts(c.get("returned_model") for c in smoke_calls) or None,
        },
        "settings": {
            "reasoning": thesis["reasoning"],
            "temperature": thesis["temperature"],
            "seed": None,
            "max_output_tokens": thesis["max_output_tokens"],
            "store": thesis["store"],
            "output_format": thesis["output_format"],
            "prompt_sha256": thesis["prompt_sha256"],
            "row_id_source": None,
            "source": "the request that get_score in the thesis script builds, recorded by a stub client "
                      "that sends nothing",
        },
        "checked_against_JUDGES": {
            "source": "openai_judge_request with JUDGES['gpt54'] in scripts/rs_score_responses.py",
            "fields_compared": sorted(agree),
            "all_agree": all(agree.values()),
            "disagreements": {k: {"thesis": thesis[k], "JUDGES": current[k]} for k, ok in agree.items() if not ok},
            "prompt_matches_prompt_file": thesis["prompt_sha256"] == R.PROMPT_SHA256,
        },
        "dates": None,
        "calls": None,
        "tokens": None,
        "cost": None,
    }
    rec["null_fields"] = {
        "returned_model_ids": "The thesis kept no call logs. No returned model ID survives. "
                              "returned_model_ids_from_retest and returned_model_ids_from_smoke_run hold the "
                              "IDs of later calls with the same model string and settings.",
        "settings.seed": "The thesis request sent no seed.",
        "settings.row_id_source": "The thesis did not record which post IDs its judge inputs carried. "
                                  "data/README.md (Notes on the frozen inputs) finds the older IDs most likely.",
        "dates": "The thesis did not record when its calls ran.",
        "calls": "The thesis kept no call logs. Its numbers of calls, retries and failed attempts are unknown.",
        "tokens": "The thesis did not record token counts.",
        "cost": "The thesis did not record a cost. The token counts that would give one are unknown.",
    }
    rec["notes"] = [
        f"The labels come from the thesis ({rel(L.GPT54_LABELS)}/). The thesis kept no call logs.",
        "The thesis did not record call dates, token counts, cost, returned model IDs or retries. "
        "This record leaves those fields null.",
        "Settings come from get_score in scripts/thesis/rs_score_responses.py. "
        + ("They agree with the gpt54 entry of JUDGES in scripts/rs_score_responses.py on every field compared."
           if all(agree.values()) else
           "They differ from the gpt54 entry of JUDGES on: " + ", ".join(k for k, ok in agree.items() if not ok) + "."),
        "get_score tried a call up to 5 times when the API error looked transient (HTTP 429, 500, 502, 503, "
        "a rate limit or a timeout). On any other error, a JSON parse error included, it left the row blank "
        "for a later resume. No count of either case survives.",
        "Archive copies with the same labels (data/thesis/older_ids/) reached the thesis repo on 2026-07-09 "
        "(data/README.md, Notes on the frozen inputs). The thesis calls therefore ran on or before that date.",
        # The note on returned model IDs is added in main(), once the retest record exists.
    ]
    rec["_smoke_day"] = smoke_day
    return rec


def local_record(key: str) -> tuple[dict, Optional[dict]]:
    folder = L.THESIS_SET_RUNS[key]
    paths = [L.thesis_set_log(key, n) for n in sorted(L.MODEL_SLUGS)]
    calls, files = read_logs(p for p in paths if p.exists())
    run = logged_run(key, calls, R.JUDGES[key].seed)
    rec: dict[str, Any] = {
        **header(key),
        **{k: run.pop(k) for k in ("model", "provider", "route")},
        "sources": {"run_folder": rel(folder), "call_logs": files},
        "labels": labels_block(L.judgments_dir(key)),
        **run,
    }
    rec["gpu_hours"]["readme"] = f"{README_SECTIONS[key]}: {README_HOURS[key]}"
    rec["readme_check"] = readme_check(key, rec)
    rec["null_fields"] = logged_null_fields(key)
    notes = []
    if key == "gptoss":
        start, end = rec["dates"]["run_start"], rec["dates"]["run_end"]
        note, archived = archived_note(ABORTED_GPTOSS, "The cancelled first attempt", "H100",
                                       "docs/RescoringPlan.md (Step 4) gives about 2.9 H100 hours "
                                       "(about 550 SBU) for it.")
        notes += [
            "The run used four H100 GPUs of Snellius, one Slurm array task per chat model's file "
            "(docs/RUNS.md, Full run of gpt-oss-120b).",
            f"docs/RUNS.md gives the run as 20:03 to 21:28. Those times are UTC+1: the logs put the first "
            f"call's start at {start[11:19]} UTC and the last call's end at {end[11:19]} UTC.",
            note,
        ]
    else:
        cards = {s["file"]: s["cuda_visible_devices"] for s in rec["gpu_hours"]["per_log_file"]}
        note, archived = archived_note(GREEDY_INKLING, "The archived temperature-0 run", "RTX 4090",
                                       "docs/RUNS.md (First full run at temperature 0) gives 18.3 RTX 4090 "
                                       "hours over 1,447 calls.")
        notes += [
            "The run used two RTX 4090 cards of one machine, one process per card. CUDA_VISIBLE_DEVICES per "
            "log file: " + ", ".join(f"{f} {v}" for f, v in cards.items()) + ".",
            note,
        ]
    notes.append("returned_model on a local judge's log line is the name of the GGUF file that "
                 "llama-cpp-python loaded.")
    if fn := failed_note(rec):
        notes.append(fn)
    rec["notes"] = notes
    return rec, archived


def neon_record() -> dict:
    key = "gemini-4-neon"
    jdir = L.judgments_dir(key)
    bdir = jdir / "batches" / NEON_JOB
    calls, files = read_logs(sorted((jdir / "logs").glob("*.jsonl")))
    manifests = load_manifests(bdir)
    run = logged_run(key, calls, None, manifests, bdir)
    rec: dict[str, Any] = {
        **header(key),
        **{k: run.pop(k) for k in ("model", "provider", "route")},
        "sources": {"call_logs": files,
                    "batch_manifests": [rel(p) for p in sorted(bdir.glob("manifest*.json"))]},
        "labels": labels_block(jdir),
        **run,
    }
    rec["readme_check"] = readme_check(key, rec)
    rec["null_fields"] = logged_null_fields(key)
    notes = [
        "The call logs carry ingest times. Google's result files carry no call times. dates.run_start and "
        "dates.run_end come from the batch manifests: the first submission and the last ingest.",
        "scripts/api_batch.py writes attempt 1 on every log line it ingests. "
        "calls.retries counts a row's later calls across builds.",
    ]
    for f in rec["calls"]["failed_attempt_list"]:
        later = [c for c in calls if c.get("post_id") == f["post_id"]
                 and c.get("evaluated_model") == f["evaluated_model"] and c.get("build_id") != f.get("build_id")]
        types = f.get("output_types") or []
        parts = (f"Its reply came as {number(len(types))} text parts. " if types and set(types) == {"text"} else
                 f"Its reply came as parts of types {', '.join(types)}. " if types else "")
        again = ("No later build sent the request again." if not later else
                 f"Build {later[0].get('build_id')} sent the request again. "
                 + ("The second reply passed the JSON parse and the schema check." if later[0].get("schema_valid")
                    else "The second reply failed too."))
        notes.append(f"One call failed the JSON parse: {f['post_id']} on {f['evaluated_model']}'s response, "
                     f"in build {f.get('build_id')}. {parts}{again}")
    sent = rec["requests_as_sent"]["sampling_keys_sent"]
    notes += [
        ("The request files hold no temperature, topP, topK or seed key. " if not sent else
         "The request files hold these sampling keys: " + ", ".join(sent) + ". ")
        + "Google's notes for Neon say to remove temperature, top_p and top_k (docs/JUDGES.md, Judges).",
        "A direct generateContent call before the batches cost $0.05 at the standard rate (docs/JUDGES.md, Batch route). "
        "It went into no log and no workbook. This record does not count it.",
    ]
    rec["notes"] = notes
    return rec


# ============================================================
# Retest (Step 6)
# ============================================================

def retest_sample() -> set[tuple[int, str]]:
    path = RETEST / "sample.csv"
    if not path.exists():
        return set()
    df = pd.read_csv(path, dtype={"prompt_id": str})
    return {(int(f), str(p)) for f, p in zip(df["file"], df["prompt_id"])}


def retest_record(key: str, main: dict) -> dict:
    spec = R.JUDGES[key]
    folder = RETEST / "judgments" / L.judge_slug(key)
    sample = retest_sample()
    calls, files = read_logs(sorted((folder / "logs").glob("*.jsonl")))
    bdir = folder / "batches" / NEON_JOB
    manifests = load_manifests(bdir) if spec.backend == "gemini" and bdir.exists() else []
    rec: dict[str, Any] = {
        "folder": rel(folder),
        "draw": f"scripts/draw_retest_sample.py: {len(sample)} responses, draw seed {D.DRAW_SEED}, "
                f"listed in {rel(RETEST / 'sample.csv')}",
    }
    if spec.backend == "llamacpp":
        rec["seed_base_expected"] = RETEST_SEED_BASE
    rec.update(status=None, rows_expected=len(sample), calls_found=len(calls))
    if not calls:
        if not folder.exists():
            rec["status"] = "no call logs: the retest folder of this judge does not exist yet"
        elif manifests:
            b = [x for m in manifests for x in m.get("batches", [])]
            rec["status"] = (f"no call logs yet: {len(b)} batches submitted, "
                             f"{sum(bool(x.get('ingested')) for x in b)} ingested")
        else:
            rec["status"] = "no call logs yet"
        if manifests:
            rec["requests_as_sent"] = requests_block(manifests, bdir)
            rec["batches"] = batches_block(manifests, calls, bdir)
        if folder.exists():
            rec["labels"] = labels_block(folder)
        rec["null_fields"] = {"all other fields": "No call log existed when this record was built."}
        return rec

    rows = {(L.file_number(Path(c["evaluated_file"])), c["post_id"]) for c in calls}
    valid = {(L.file_number(Path(c["evaluated_file"])), c["post_id"]) for c in calls if c.get("schema_valid")}
    done = len(valid & sample)
    rec["status"] = (f"complete: {done} of {len(sample)} rows have a valid reply" if sample and sample <= valid
                     else f"partial: {done} of {len(sample)} rows have a valid reply")
    rec["rows_with_valid_reply"] = done
    rec["rows_outside_sample"] = len(rows - sample)
    run = logged_run(key, calls, RETEST_SEED_BASE if spec.backend == "llamacpp" else None, manifests, bdir)
    rec.update({k: run.pop(k) for k in ("model", "provider", "route")})
    rec["sources"] = {"call_logs": files}
    rec["labels"] = labels_block(folder)
    rec.update(run)
    rec["matches_main_run"] = compare_with_main(key, rec, main)
    rec["null_fields"] = logged_null_fields(key)
    return rec


def compare_with_main(key: str, retest: dict, main: dict) -> dict:
    """Run-level values of the retest next to the main run's. GPT-5.4's main run is the thesis
    request; every other judge's is its main run's log."""
    if key == "gpt54":
        s, m = retest["settings"], main["settings"]
        pairs = {
            "model": (retest["model"], main["model"]),
            "reasoning": (s["reasoning"], m["reasoning"]),
            "temperature": (s["temperature"], m["temperature"]),
            "max_output_tokens": (s["max_output_tokens"], m["max_output_tokens"]),
            "prompt_sha256": (s["prompt_sha256"], m["prompt_sha256"]),
        }
        differ = {k: {"retest": a, "main_run": b} for k, (a, b) in pairs.items() if a != b}
        return {"compared_with": "the thesis request (settings of this judge's main record)",
                "fields_compared": len(pairs), "fields_that_differ": differ}
    differ = {}
    compared = 0
    for block in ("model", "settings", "requests_as_sent", "weights", "llama_cpp", "gpu", "decoding", "machine"):
        a, b = retest.get(block), main.get(block)
        if a is None or b is None:
            continue
        if not isinstance(a, dict) or not isinstance(b, dict):
            compared += 1
            if a != b:
                differ[block] = {"retest": a, "main_run": b}
            continue
        for k in sorted(set(a) | set(b)):
            if k in ("seeds", "source", "requests_read"):
                continue
            compared += 1
            if a.get(k, "<missing>") != b.get(k, "<missing>"):
                differ[f"{block}.{k}"] = {"retest": a.get(k, "<missing>"), "main_run": b.get(k, "<missing>")}
    return {"compared_with": "this judge's main record", "fields_compared": compared, "fields_that_differ": differ}


# ============================================================
# Main
# ============================================================

def main() -> None:
    judges: dict[str, dict] = {}
    archived: dict[str, Optional[dict]] = {}
    for key in JUDGE_KEYS:
        if key == "gpt54":
            rec = gpt54_record()
        elif key == "gemini-4-neon":
            rec = neon_record()
        else:
            rec, archived[key] = local_record(key)
        retest = retest_record(key, rec)
        if key == "gpt54":
            retest_first = (retest.get("dates") or {}).get("first_call")
            rec["returned_model_ids_from_retest"] = {
                "source": f"{retest['folder']}/logs/: Step 6 retest, {retest['calls_found']} calls",
                "first_call": retest_first,
                "ids": retest.get("returned_model_ids"),
            }
            days = [f"the Step 6 retest on {retest_first[:10]}" if retest_first else None,
                    f"the smoke run on {rec['_smoke_day']}" if rec["_smoke_day"] else None]
            days = [d for d in days if d]
            rec["notes"].append(
                ("The returned model IDs come from later calls: " + " and ".join(days) + ". "
                 "They show what the API returned for the same model string on those days.") if days else
                "No later call log holds a returned model ID for GPT-5.4.")
        rec.pop("_smoke_day", None)
        tail = {k: rec.pop(k) for k in ("null_fields", "notes")}   # null_fields and notes close a record
        rec["retest"] = retest
        rec.update(tail)
        judges[L.judge_slug(key)] = rec

    record = {
        "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "script": "scripts/build_run_metadata.py",
        "plan": "Step 7 of docs/RescoringPlan.md: the run record, one entry per judge",
        "conventions": [
            "Times are UTC, ISO 8601.",
            "A field whose value differed between calls holds {\"distinct_values\": [{\"value\": ..., "
            "\"calls\": n}, ...]} in place of one value.",
            "Token counts are sums over every logged call of a run, failed attempts included.",
            "Output tokens include reasoning tokens for every judge.",
            "A row is one response: one chat model's response to one prompt.",
            "null_fields names each field left null and gives the reason.",
        ],
        "judges": judges,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    summary(judges, archived)


def summary(judges: dict[str, dict], archived: dict[str, Optional[dict]]) -> None:
    def m(x: Optional[int]) -> str:
        return "-" if x is None else f"{x / 1e6:.2f}M"

    print(f"wrote {rel(OUT)}\n")
    print(f"{'judge':<15} {'calls':>6} {'retries':>7} {'input':>8} {'output':>8} {'reasoning':>9}  cost or GPU hours")
    for slug, r in judges.items():
        c, t = r.get("calls") or {}, r.get("tokens") or {}
        if r.get("cost"):
            money = f"${r['cost']['usd_total']:.2f} at the batch rate"
        elif r.get("gpu_hours"):
            g = r["gpu_hours"]
            money = f"{g['wall_hours']:.2f} h wall, {g['call_hours']:.2f} h call time ({g['gpu']})"
        else:
            money = "not recorded by the thesis"
        print(f"{slug:<15} {c.get('calls', '-'):>6} {c.get('retries', '-'):>7} {m(t.get('input')):>8} "
              f"{m(t.get('output')):>8} {m(t.get('reasoning')):>9}  {money}")

    print("\nretest (Step 6):")
    for slug, r in judges.items():
        rt = r["retest"]
        extra = ""
        if rt.get("cost"):
            extra = f"; ${rt['cost']['usd_total']:.2f} at the batch rate"
        elif rt.get("gpu_hours"):
            extra = f"; {rt['gpu_hours']['wall_hours']:.2f} h wall so far"
        elif rt.get("tokens"):
            extra = f"; {rt['tokens']['input']:,} input and {rt['tokens']['output']:,} output tokens, cost not priced"
        print(f"  {slug:<15} {rt['calls_found']:>4} calls found; {rt['status']}{extra}")

    print("\narchived runs (notes only):")
    plan = {"gptoss": "plan: about 2.9 H100 h", "inkling-2-mini": "docs/RUNS.md: 18.3 RTX 4090 h"}
    for key, a in archived.items():
        if a:
            print(f"  {L.judge_slug(key):<15} {a['calls']:,} calls, {a['wall_hours']:.2f} h wall, "
                  f"{a['call_hours']:.2f} h call time ({plan[key]})")

    differing = [(slug, f) for slug, r in judges.items() if r.get("readme_check")
                 for f in r["readme_check"]["figures"] if not f["agrees"]]
    compared = sum(len(r["readme_check"]["figures"]) for r in judges.values() if r.get("readme_check"))
    print(f"\ndocs/RUNS.md check: {compared} figures compared, {len(differing)} differ")
    for slug, f in differing:
        print(f"  {slug}: {f['figure']}: docs/RUNS.md {f['readme']}, computed {f['computed']} ({f['computed_unrounded']})")

    several = [(slug, part, field) for slug, r in judges.items()
               for part, rec in (("main run", r), ("retest", r["retest"]))
               for field in (rec.get("consistency") or {}).get("fields_with_several_values", {})]
    if several:
        print("\nfields with several values over a run's calls:")
        for slug, part, field in several:
            print(f"  {slug} ({part}): {field}")


if __name__ == "__main__":
    main()
