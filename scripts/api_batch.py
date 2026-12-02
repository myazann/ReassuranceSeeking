#!/usr/bin/env python3
"""Run the API judges through the providers' batch endpoints, at half the list price.

Modelled on experiment/api_generate.py and api_judge.py of the MentalWellbeingPrompts
project. Each job goes through five commands, and only `submit` spends money:

    build    write the request JSONL and a manifest; no API call
    submit   create the batches, after showing the request count and asking
    status   show each batch's state
    fetch    download the results of finished batches
    ingest   write the results into the workbooks and call logs

Jobs:
    judge-gpt54   GPT-5.4's labels, 4 models       -> data/judgments/gpt-5.4/<model>.xlsx
    judge-gemini  Gemini 4 Neon's labels, 4 models -> data/judgments/gemini-4-neon/<model>.xlsx

GPT-5.4's request body comes from the function its one-call-at-a-time route uses
(rs_score_responses.openai_judge_request), so a batch request and a direct call ask for the
same thing. Gemini 4 Neon has no one-call route; its body comes from
rs_score_responses.gemini_judge_request. OpenAI takes the JSONL as an uploaded file on
/v1/responses, and Google takes it as an upload to its Files API.

`build` lists only responses that still have no labels. The GPT-5.4 judge job first takes over the thesis
labels for the 360 thesis prompts (data/thesis/gpt54_labels/), as scripts/rs_score_responses.py
does, so those are never sent. Gemini 4 Neon holds no earlier labels, so its job sends every
response.
`build` refuses to run while an earlier build has batches that are not ingested, because
the same rows would be paid for twice.

Google caps the tokens queued across all active batch jobs of one model. For gemini-4-neon
the cap is 5,000,000 on usage tier 1 and 500,000,000 on tier 2 (rate-limits page,
2026-12-02). `build` therefore cuts a Gemini job into shards of at most MAX_SHARD_TOKENS
estimated tokens, and `submit --max 1` sends one shard at a time.

Files, under data/judgments/<judge>/batches/<job>/:
    manifest.json                         the current build: shards, rows, batch IDs
    manifest_<build>.json                 earlier builds
    requests/<build>_<model>.jsonl        one request per line, as sent
    results/<build>_<model>_results.jsonl one result per line, as received
A shard that holds one part of a model's rows adds _part<k> to its name.

Usage:
    python scripts/api_batch.py build judge-gemini
    python scripts/api_batch.py submit judge-gemini --max 1    # usage tier 1: one shard at a time
    python scripts/api_batch.py status judge-gemini
    python scripts/api_batch.py fetch judge-gemini
    python scripts/api_batch.py ingest judge-gemini
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rs_score_responses as R  # noqa: E402

import layout as L  # noqa: E402

REPO = L.REPO

# Provider ceilings on one batch, with headroom: OpenAI 50,000 requests and 200 MB per
# file; Google 2 GB per input file and no stated request count.
MAX_REQUESTS = {"openai": 45_000, "gemini": 1_000_000}
MAX_BYTES = {"openai": 180_000_000, "gemini": 1_800_000_000}
# Google's cap on queued tokens per model, across all active batch jobs: 5,000,000 for
# gemini-4-neon on usage tier 1. One shard holds at most 4,000,000 tokens, counted as 4
# characters per token over the request bodies. That count runs high: gpt-oss-120b's
# tokenizer found 4.3 characters per token in the judge inputs.
MAX_SHARD_TOKENS = {"gemini": 4_000_000}
BATCH_DISCOUNT = 0.5
# List price per million tokens (input, output), where one is recorded. Used only for the
# estimate `build` prints. Gemini 4 Neon: Google's price list as of 2026-12-02; its output
# price covers thinking tokens.
LIST_PRICE = {"gemini-4-neon": (3.00, 15.00)}
# google-genai 3.6.1 drops a Gemini batch's request counts (batchStats), so `status` reads
# them from the REST resource.
GEMINI_REST = "https://generativelanguage.googleapis.com/v1beta"
GEMINI_READY = {"JOB_STATE_SUCCEEDED", "JOB_STATE_PARTIALLY_SUCCEEDED"}


@dataclass(frozen=True)
class Job:
    provider: str        # "openai" | "gemini"
    files: tuple[int, ...]
    model: str
    key_env: str
    judge: str           # the judge's key in rs_score_responses.JUDGES


JOBS: Dict[str, Job] = {
    "judge-gpt54": Job("openai", (1, 2, 3, 4), R.JUDGES["gpt54"].model, "OPENAI_API_KEY", "gpt54"),
    "judge-gemini": Job("gemini", (1, 2, 3, 4), R.JUDGES["gemini-4-neon"].model,
                        "GOOGLE_API_KEY", "gemini-4-neon"),
}


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def blank(v: Any) -> bool:
    return v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() in ("", "nan")


def client(job: Job) -> Any:
    key = os.environ.get(job.key_env)
    if not key:
        sys.exit(f"ERROR: set {job.key_env}")
    if job.provider == "openai":
        from openai import OpenAI

        return OpenAI()
    from google import genai

    return genai.Client(api_key=key)


# ------------------------------------------------------------
# Manifest
# ------------------------------------------------------------

def judgments_dir(args: argparse.Namespace) -> Path:
    """data/judgments/<judge> for the main data; beside the workbooks for a test folder."""
    judge = JOBS[args.job].judge
    main = args.dir.resolve() == L.RESPONSES.resolve()
    return L.judgments_dir(judge) if main else args.dir / "judgments" / L.judge_slug(judge)


def batch_dir(args: argparse.Namespace) -> Path:
    return judgments_dir(args) / "batches" / args.job


def load_manifest(bdir: Path) -> dict:
    path = bdir / "manifest.json"
    if not path.exists():
        sys.exit(f"ERROR: no manifest in {bdir}; run `build {bdir.name}` first")
    return json.loads(path.read_text(encoding="utf-8"))


def save_manifest(bdir: Path, manifest: dict) -> None:
    bdir.mkdir(parents=True, exist_ok=True)
    tmp = bdir / "manifest.json.tmp"
    tmp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(bdir / "manifest.json")


def judge_settings(job: Job) -> dict:
    """The settings a judge job's requests carry, as recorded in the manifest."""
    spec = R.JUDGES[job.judge]
    return {"reasoning": spec.reasoning, "temperature": spec.temperature,
            "max_output_tokens": spec.max_output_tokens}


# ------------------------------------------------------------
# build
# ------------------------------------------------------------

def judge_dirs(args: argparse.Namespace, n: int) -> tuple[Path, Path, Optional[Path]]:
    """(input workbook, output folder, workbook to carry labels from) of a judge job."""
    input_file = args.dir / f"{L.MODEL_SLUGS[n]}.xlsx"
    if args.dir.resolve() == L.RESPONSES.resolve():
        out_dir, carry = R.resolve_run([input_file], JOBS[args.job].judge, None, None, False, None)
        return input_file, out_dir, carry[input_file]
    return input_file, judgments_dir(args), None   # a test folder: carry nothing over


def judge_id_map() -> Dict[str, str]:
    m = pd.read_csv(R.ID_MAP_PATH, dtype=str)
    return dict(zip(m["post_id"], m["old_post_id"]))


def pending_judge_rows(df: pd.DataFrame, ids: Optional[set[str]], limit: Optional[int]) -> list[int]:
    rows = [i for i in df.index
            if not blank(df.at[i, R.RESPONSE_COLUMN]) and not blank(df.at[i, R.TEXT_COLUMN])
            and not R.already_scored(df.loc[i])]
    if ids is not None:
        rows = [i for i in rows if str(df.at[i, "post_id"]) in ids]
    return rows[:limit] if limit is not None else rows


def request_lines(args: argparse.Namespace, job: Job, n: int) -> list[tuple[str, dict, dict]]:
    """(custom ID, request line, row record) for every response of file n without labels."""
    input_file, out_dir, carry_file = judge_dirs(args, n)
    if not input_file.exists():
        sys.exit(f"ERROR: {input_file} not found; run scripts/build_frozen_inputs.py first")
    df, _ = R.open_output(input_file, out_dir, carry_file)
    id_map = judge_id_map()
    spec = R.JUDGES[job.judge]
    make_request = R.gemini_judge_request if job.provider == "gemini" else R.openai_judge_request
    lines = []
    for i in pending_judge_rows(df, args.ids, args.limit):
        post_id = str(df.at[i, "post_id"])
        judge_row = df.loc[i].copy()
        judge_row["post_id"] = id_map[post_id]   # as in run_file (--row-id old)
        judge_input = R.make_user_input(judge_row, R.RESPONSE_COLUMN)
        body = make_request(spec, judge_input)
        row = {"post_id": post_id, "row_index": int(i), "judge_row_id": str(judge_row["post_id"]),
               "input_sha256": sha(judge_input), "response_sha256": sha(R.cell(df.at[i, R.RESPONSE_COLUMN]))}
        custom_id = f"f{n}_{post_id}"   # letters, digits, "_" and "-": valid for every provider
        if job.provider == "openai":
            line = {"custom_id": custom_id, "method": "POST", "url": "/v1/responses", "body": body}
        else:   # gemini: a GenerateContentRequest under "request"; the model goes with the job
            line = {"key": custom_id, "request": body}
        lines.append((custom_id, line, row))
    return lines


def body_of(line: dict) -> dict:
    """The request body inside a request line, for either provider."""
    return line.get("body") or line.get("request")


def shard_parts(job: Job, lines: list) -> list[list]:
    """One model's request lines as one shard. For a provider in MAX_SHARD_TOKENS, consecutive
    parts instead, each of at most that many tokens at 4 characters per token."""
    cap = MAX_SHARD_TOKENS.get(job.provider)
    if cap is None:
        return [lines]
    parts: list[list] = [[]]
    tokens = 0.0
    for item in lines:
        t = len(json.dumps(body_of(item[1]), ensure_ascii=False)) / 4
        if parts[-1] and tokens + t > cap:
            parts.append([])
            tokens = 0.0
        parts[-1].append(item)
        tokens += t
    return parts


def cmd_build(args: argparse.Namespace) -> int:
    job = JOBS[args.job]
    bdir = batch_dir(args)
    old = json.loads((bdir / "manifest.json").read_text(encoding="utf-8")) if (bdir / "manifest.json").exists() else None
    if old is not None:
        open_batches = [b for b in old.get("batches", []) if not b.get("ingested")]
        if open_batches and not args.force:
            sys.exit(f"ERROR: build {old['build_id']} has {len(open_batches)} batch(es) that are not ingested. "
                     "Finish it (status, fetch, ingest) first; the same rows would be paid for twice. "
                     "--force builds anyway.")

    build_id = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    shards, rows = [], {}
    for n in job.files:
        lines = request_lines(args, job, n)
        if not lines:
            print(f"{L.MODEL_NAMES[n]}: nothing to send")
            continue
        parts = shard_parts(job, lines)
        for k, part in enumerate(parts, start=1):
            suffix = f"_part{k}" if len(parts) > 1 else ""
            name = f"requests/{build_id}_{L.MODEL_SLUGS[n]}{suffix}.jsonl"
            text = "".join(json.dumps(line, ensure_ascii=False) + "\n" for _, line, _ in part)
            size = len(text.encode("utf-8"))
            if len(part) > MAX_REQUESTS[job.provider] or size > MAX_BYTES[job.provider]:
                sys.exit(f"ERROR: {L.MODEL_NAMES[n]} holds {len(part):,} requests and {size:,} bytes, over one "
                         "batch's limit. Send it in parts with --limit.")
            (bdir / "requests").mkdir(parents=True, exist_ok=True)
            (bdir / name).write_text(text, encoding="utf-8")
            chars = sum(len(json.dumps(body_of(line), ensure_ascii=False)) for _, line, _ in part)
            shards.append({"file": name, "evaluated_file": n, "requests": len(part), "bytes": size,
                           "request_chars": chars})
            for custom_id, _, row in part:
                rows[custom_id] = {"evaluated_file": n, **row}
            print(f"{L.MODEL_NAMES[n]}: {len(part):,} requests, about {chars / 4e6:.2f}M tokens -> {bdir / name}")
    if not shards:
        print("Nothing to build: every response of this job carries labels.")
        return 0

    if old is not None:
        (bdir / f"manifest_{old['build_id']}.json").write_text(
            json.dumps(old, indent=2, ensure_ascii=False), encoding="utf-8")
    manifest = {
        "build_id": build_id, "built": now(), "job": args.job,
        "provider": job.provider, "model": job.model,
        "judge": job.judge, "judge_settings": judge_settings(job),
        "prompt_sha256": R.PROMPT_SHA256,
        "data_dir": os.path.relpath(args.dir, REPO),
        "shards": shards, "rows": rows, "batches": [],
    }
    save_manifest(bdir, manifest)

    total = sum(s["requests"] for s in shards)
    in_tok = sum(s["request_chars"] for s in shards) / 4
    print(f"\nBuilt {total:,} requests for {job.model} in {len(shards)} shard(s). No batch was submitted.")
    print(f"Input: about {in_tok / 1e6:.2f}M tokens, counted as 4 characters per token over the request bodies.")
    price = LIST_PRICE.get(job.model)
    if price:
        thinking = ", thinking tokens included" if job.provider == "gemini" else ""
        print(f"Input cost at the batch rate: about ${in_tok / 1e6 * price[0] * BATCH_DISCOUNT:.2f} "
              f"(list ${price[0]:.2f} per million input tokens, halved). Output costs "
              f"${price[1] * BATCH_DISCOUNT:.2f} per million tokens on top{thinking}.")
    else:
        print(f"No list price is recorded for {job.model}; the batch rate is half of it.")
    if job.provider == "gemini" and len(shards) > 1:
        print(f"Google caps the tokens queued for {job.model} across active batch jobs: 5,000,000 on usage "
              f"tier 1. On tier 1, submit one shard at a time (submit {args.job} --max 1) and submit the "
              "next after `status` shows the last one ended.")
    print(f"Manifest: {bdir / 'manifest.json'}\nNext: python scripts/api_batch.py submit {args.job}")
    return 0


# ------------------------------------------------------------
# submit / status / fetch
# ------------------------------------------------------------

def cmd_submit(args: argparse.Namespace) -> int:
    job = JOBS[args.job]
    bdir = batch_dir(args)
    manifest = load_manifest(bdir)
    submitted = {b["shard"] for b in manifest["batches"]}
    pending = [s for s in manifest["shards"] if s["file"] not in submitted]
    if not pending:
        print("Every shard of this build is already submitted.")
        return 0
    if args.max is not None:
        if args.max < 1:
            sys.exit("ERROR: --max takes 1 or more")
        later, pending = pending[args.max:], pending[:args.max]
    else:
        later = []
    total = sum(s["requests"] for s in pending)
    print(f"About to submit {len(pending)} shard(s), {total:,} requests, to {job.provider} as {job.model}."
          + (f" {len(later)} shard(s) stay for a later submit." if later else ""))
    if not args.yes:
        if not sys.stdin.isatty():
            sys.exit("ERROR: submitting spends money; pass --yes to confirm without a prompt")
        if input("Submit? This spends money. [y/N] ").strip().lower() not in {"y", "yes"}:
            print("Aborted.")
            return 1
    api = client(job)
    for shard in pending:
        path = bdir / shard["file"]
        if job.provider == "openai":
            with path.open("rb") as f:
                uploaded = api.files.create(file=f, purpose="batch")
            batch = api.batches.create(input_file_id=uploaded.id, endpoint="/v1/responses",
                                       completion_window="24h", metadata={"job": args.job, "shard": shard["file"]})
            entry = {"shard": shard["file"], "batch_id": batch.id, "input_file_id": uploaded.id}
        else:   # gemini
            from google.genai import types

            stem = Path(shard["file"]).stem
            uploaded = api.files.upload(file=str(path),
                                        config=types.UploadFileConfig(display_name=stem, mime_type="jsonl"))
            batch = api.batches.create(model=job.model, src=uploaded.name,
                                       config={"display_name": f"{args.job}_{stem}"})
            entry = {"shard": shard["file"], "batch_id": batch.name, "input_file_id": uploaded.name}
        entry.update(submitted=now(), ingested=False)
        manifest["batches"].append(entry)
        save_manifest(bdir, manifest)   # after every shard, so a crash loses no batch ID
        print(f"{shard['file']} -> {entry['batch_id']}")
    print(f"Submitted. Next: status, then fetch and ingest ({args.job}).")
    if later:
        print(f"{len(later)} shard(s) of this build are not submitted yet: submit {args.job} again.")
    return 0


def gemini_counts(job: Job, batch_id: str) -> str:
    """A Gemini batch's request counts, as ' total=.. succeeded=.. failed=.. pending=..'.
    Read from the REST resource; '' when that read fails."""
    try:
        request = urllib.request.Request(f"{GEMINI_REST}/{batch_id}",
                                         headers={"x-goog-api-key": os.environ[job.key_env]})
        with urllib.request.urlopen(request, timeout=60) as resp:
            stats = (json.load(resp).get("metadata") or {}).get("batchStats") or {}
    except Exception:   # the counts are extra; the state line stands without them
        return ""
    names = {"requestCount": "total", "successfulRequestCount": "succeeded",
             "failedRequestCount": "failed", "pendingRequestCount": "pending"}
    return "".join(f" {short}={stats[key]}" for key, short in names.items() if key in stats)


def batch_state(api: Any, job: Job, batch_id: str) -> tuple[Any, bool, str]:
    """(batch object, results ready, one status line)."""
    if job.provider == "openai":
        b = api.batches.retrieve(batch_id)
        c = b.request_counts
        line = f"{batch_id} {b.status} completed={c.completed} failed={c.failed} total={c.total}"
        return b, b.status == "completed", line
    b = api.batches.get(name=batch_id)   # gemini
    state = getattr(b.state, "name", None) or str(b.state)
    ready = state in GEMINI_READY and bool(b.dest and b.dest.file_name)
    return b, ready, f"{batch_id} {state}{gemini_counts(job, batch_id)}"


def cmd_status(args: argparse.Namespace) -> int:
    job = JOBS[args.job]
    manifest = load_manifest(batch_dir(args))
    if not manifest["batches"]:
        print("Nothing submitted from this build.")
        return 0
    api = client(job)
    for entry in manifest["batches"]:
        _, _, line = batch_state(api, job, entry["batch_id"])
        print(line + ("  [ingested]" if entry.get("ingested") else ""))
    unsent = len(manifest["shards"]) - len(manifest["batches"])
    if unsent:
        print(f"{unsent} shard(s) of this build are not submitted yet.")
    return 0


def results_path(bdir: Path, entry: dict) -> Path:
    return bdir / "results" / f"{Path(entry['shard']).stem}_results.jsonl"


def cmd_fetch(args: argparse.Namespace) -> int:
    job = JOBS[args.job]
    bdir = batch_dir(args)
    manifest = load_manifest(bdir)
    (bdir / "results").mkdir(parents=True, exist_ok=True)
    api = client(job)
    fetched = 0
    for entry in manifest["batches"]:
        target = results_path(bdir, entry)
        if target.exists() and not args.overwrite:
            print(f"{target} exists; skipping.")
            continue
        batch, ready, line = batch_state(api, job, entry["batch_id"])
        if not ready:
            print(f"not ready: {line}")
            continue
        if job.provider == "openai":
            parts = [api.files.content(fid).read() for fid in (batch.output_file_id, batch.error_file_id) if fid]
            if not parts:
                print(f"{entry['batch_id']}: no output file")
                continue
            target.write_bytes(b"".join(p if p.endswith(b"\n") else p + b"\n" for p in parts))
        else:   # gemini
            data = api.files.download(file=batch.dest.file_name)
            if not data:
                print(f"{entry['batch_id']}: empty result file {batch.dest.file_name}")
                continue
            target.write_bytes(data if data.endswith(b"\n") else data + b"\n")
        fetched += 1
        print(f"{entry['batch_id']} -> {target}")
    print(f"Fetched {fetched} result file(s).")
    return 0


# ------------------------------------------------------------
# ingest
# ------------------------------------------------------------

def read_openai_response(body: Dict[str, Any]) -> tuple[str, str, Dict[str, Any]]:
    """(text, finish, record) from a Responses API object given as a dictionary. A reply that
    carries reasoning gets the finish "reasoning present", and ingest keeps no labels from it."""
    text = "\n".join(part["text"] for item in body.get("output") or []
                     for part in item.get("content") or []
                     if part.get("type") == "output_text" and part.get("text"))
    usage = body.get("usage") or {}
    finish = "stop" if body.get("status") == "completed" else str(
        (body.get("incomplete_details") or {}).get("reason") or body.get("status"))
    items = [o.get("type") for o in body.get("output") or []]
    reasoning_tokens = (usage.get("output_tokens_details") or {}).get("reasoning_tokens")
    rec = dict(returned_model=body.get("model"), request_id=body.get("id"),
               input_tokens=usage.get("input_tokens"), output_tokens=usage.get("output_tokens"),
               reasoning_tokens=reasoning_tokens, output_types=items,
               reasoning_effort=(body.get("reasoning") or {}).get("effort"))
    if (reasoning_tokens or 0) > 0 or "reasoning" in items:
        finish = "reasoning present"
    return text, finish, rec


def read_gemini_response(body: Dict[str, Any]) -> tuple[str, str, Dict[str, Any]]:
    """(text, finish, record) from a generateContent response given as a dictionary.

    The text joins the first candidate's parts that are not thoughts. output_tokens counts the
    answer plus the thinking, as OpenAI's and llama.cpp's counts do; reasoning_tokens counts
    the thinking alone. A prompt the API blocked has no candidate; its block reason becomes
    the finish."""
    def pick(d: Dict[str, Any], camel: str, snake: str) -> Any:   # REST JSON is camelCase
        return d.get(camel, d.get(snake))

    candidates = body.get("candidates") or []
    cand = candidates[0] if candidates else {}
    parts = (cand.get("content") or {}).get("parts") or []
    text = "".join(p.get("text") or "" for p in parts if not p.get("thought"))
    usage = pick(body, "usageMetadata", "usage_metadata") or {}
    thoughts = pick(usage, "thoughtsTokenCount", "thoughts_token_count")
    answer = pick(usage, "candidatesTokenCount", "candidates_token_count")
    reason = pick(cand, "finishReason", "finish_reason")
    if reason is None:
        feedback = pick(body, "promptFeedback", "prompt_feedback") or {}
        reason = pick(feedback, "blockReason", "block_reason") or "no candidate"
    finish = "stop" if reason == "STOP" else str(reason).lower()
    rec = dict(returned_model=pick(body, "modelVersion", "model_version"),
               request_id=pick(body, "responseId", "response_id"),
               input_tokens=pick(usage, "promptTokenCount", "prompt_token_count"),
               output_tokens=None if answer is None and thoughts is None else (answer or 0) + (thoughts or 0),
               reasoning_tokens=thoughts,
               cached_tokens=pick(usage, "cachedContentTokenCount", "cached_content_token_count"),
               output_types=["thought" if p.get("thought") else "text" for p in parts])
    return text, finish, rec


def read_result(provider: str, line: dict) -> tuple[Optional[str], str, Dict[str, Any]]:
    """(text, finish, record) of one result line; text is None when the request failed."""
    if provider == "openai":
        response = line.get("response") or {}
        body = response.get("body") or {}
        if line.get("error") or response.get("status_code") != 200:
            err = line.get("error") or (body.get("error") if isinstance(body, dict) else None) or {}
            msg = err.get("message") if isinstance(err, dict) else str(err)
            return None, "error", {"error": f"batch request failed: {msg or response.get('status_code')}"}
        return read_openai_response(body)
    response = line.get("response")   # gemini
    if line.get("error") or not isinstance(response, dict):
        err = line.get("error") or line.get("status") or {}
        msg = err.get("message") if isinstance(err, dict) else str(err)
        return None, "error", {"error": f"batch request failed: {msg or 'no response'}"}
    return read_gemini_response(response)


def result_id(provider: str, line: dict) -> Optional[str]:
    """The request ID on a result line: custom_id for OpenAI, key for Google."""
    if provider == "gemini":
        value = line.get("key", (line.get("metadata") or {}).get("key"))
    else:
        value = line.get("custom_id")
    return None if value is None else str(value)


def cmd_ingest(args: argparse.Namespace) -> int:
    job = JOBS[args.job]
    bdir = batch_dir(args)
    manifest = load_manifest(bdir)
    rows = manifest["rows"]
    todo = [b for b in manifest["batches"] if not b.get("ingested") and results_path(bdir, b).exists()]
    if not todo:
        print("Nothing to ingest: no fetched results that are not ingested yet.")
        return 0
    by_file: Dict[int, list[tuple[dict, dict, str]]] = {}
    for entry in todo:
        path = results_path(bdir, entry)
        for k, line in enumerate(read_jsonl(path), start=1):
            cid = result_id(job.provider, line)
            if cid is None:
                sys.exit(f"ERROR: line {k} of {path} names no request (no custom_id or key). Nothing was "
                         "ingested.")
            row = rows.get(cid)
            if row is None:
                print(f"  unknown custom_id {cid!r}; skipped")
                continue
            by_file.setdefault(row["evaluated_file"], []).append((entry, line, cid))

    settings = manifest.get("judge_settings") or judge_settings(job)
    for n, items in sorted(by_file.items()):
        kept = 0
        input_file, out_dir, carry_file = judge_dirs(args, n)
        df, path = R.open_output(input_file, out_dir, carry_file)
        log_path = R.log_path_for(input_file, out_dir)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as log:
            for entry, line, cid in items:
                row = rows[cid]
                i = row["row_index"]
                if str(df.at[i, "post_id"]) != row["post_id"]:
                    sys.exit(f"ERROR: row {i} of file {n} is {df.at[i, 'post_id']}, not {row['post_id']}; "
                             "the workbook changed since this build")
                text, finish, rec = read_result(job.provider, line)
                extra = {"mode": "batch", "batch_id": entry["batch_id"], "build_id": manifest["build_id"],
                         "custom_id": cid}
                if sha(R.cell(df.at[i, R.RESPONSE_COLUMN])) != row["response_sha256"]:
                    sys.exit(f"ERROR: {row['post_id']}: the response changed since this build")
                scores, error = None, rec.get("error")
                if finish == "reasoning present":
                    error = f"reasoning present: {rec.get('reasoning_tokens')} reasoning tokens, items {rec.get('output_types')}"
                elif text is not None and finish == "stop":
                    try:
                        scores = R.normalize_result(R.parse_reply(text))
                    except Exception as ex:   # invalid JSON or a schema violation
                        error = f"{type(ex).__name__}: {str(ex)[:300]}"
                elif text is not None:
                    error = f"finish_reason={finish}"
                e = {"timestamp": now(), "judge": job.judge, "provider": job.provider,
                     "model": job.model, "prompt_sha256": manifest["prompt_sha256"],
                     "temperature": settings["temperature"],
                     "reasoning": settings["reasoning"],
                     "max_output_tokens": settings["max_output_tokens"],
                     "row_id_source": "old", "evaluated_file": L.seed_key(input_file),
                     "input_file": input_file.name,
                     "evaluated_model": R.EVALUATED_MODELS.get(n), "row_index": i,
                     "post_id": row["post_id"], "judge_row_id": row["judge_row_id"],
                     "attempt": 1, "seed": None, "input_sha256": row["input_sha256"], **extra,
                     "reply": text, "finish_reason": finish,
                     "returned_model": rec.get("returned_model"),
                     "input_tokens": rec.get("input_tokens"), "output_tokens": rec.get("output_tokens"),
                     "reasoning_tokens": rec.get("reasoning_tokens"), "output_types": rec.get("output_types"),
                     "request_id": rec.get("request_id"),
                     "schema_valid": scores is not None, "error": error}
                if "cached_tokens" in rec:   # Gemini: input tokens served from Google's cache
                    e["cached_tokens"] = rec["cached_tokens"]
                log.write(json.dumps(e, ensure_ascii=False) + "\n")
                if scores is None:
                    print(f"  {row['post_id']} blank: {(error or '')[:140]}")
                elif R.already_scored(df.loc[i]):
                    print(f"  {row['post_id']} already holds labels; the batch result stays in the log only")
                else:
                    for label in R.LABELS:
                        for suffix in ("present", "relevance", "evidence"):
                            df.at[i, f"{label}_{suffix}"] = scores[label][suffix]
                    kept += 1
        df.to_excel(path, index=False)
        print(f"{L.MODEL_NAMES[n]}: wrote {kept} of {len(items)} results -> {path} | log {log_path}")

    for entry in todo:
        entry.update(ingested=True, ingested_at=now())
    save_manifest(bdir, manifest)
    print(f"Ingested {len(todo)} batch(es). Rows that stayed blank go into the next `build {args.job}`.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["build", "submit", "status", "fetch", "ingest"])
    ap.add_argument("job", choices=sorted(JOBS))
    ap.add_argument("--dir", type=Path, default=L.RESPONSES,
                    help="folder with the <model>.xlsx response workbooks (default: data/responses)")
    ap.add_argument("--limit", type=int, default=None, help="build: only the first N pending rows per file")
    ap.add_argument("--ids", default=None, help="build: comma-separated post_ids")
    ap.add_argument("--force", action="store_true", help="build: build although an earlier build is not ingested")
    ap.add_argument("--yes", action="store_true", help="submit: do not ask before spending")
    ap.add_argument("--max", type=int, default=None,
                    help="submit: send at most N shards now (Gemini on usage tier 1: 1)")
    ap.add_argument("--overwrite", action="store_true", help="fetch: download again over an existing results file")
    args = ap.parse_args()
    args.ids = {v.strip() for v in args.ids.split(",") if v.strip()} if args.ids else None
    return {"build": cmd_build, "submit": cmd_submit, "status": cmd_status,
            "fetch": cmd_fetch, "ingest": cmd_ingest}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
