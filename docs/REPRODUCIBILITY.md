# Reproducibility

A local judge's raw output, and with it its labels, depends on every item in the table below. In every test so far, two runs that matched on all items gave byte-identical output. A change to any item can change the output. The script stops when either of the first two items differs. Every call log line records the rest.

| Item | Fixed in | Checked or recorded |
|---|---|---|
| GGUF weight file | `JUDGES`: Hugging Face revision and SHA-256 | The script stops on another SHA-256 |
| Judge prompt | `prompts/response_judge_v1.md` and `PROMPT_SHA256` ([README, Checksums](../README.md#checksums)) | The script stops on another SHA-256 |
| Chat template, rendered prompt | Inside the GGUF; template date fixed to 2026-11-26 | SHA-256 of both |
| llama-cpp-python and its llama.cpp | `requirements.txt`: 0.3.38, which vendors llama.cpp `f5e6915c2` | `llama_cpp_python` |
| CUDA build | Build flags under [Setup](#setup): one build per GPU architecture | `environment.llama_system_info` (compiled architectures), `environment.cuda_libs` (CUDA runtime and cuBLAS files) |
| GPU model | One GPU model per judge (Machines, below) | `gpus`; `environment.gpu_details` (name, driver, compute capability, memory) |
| llama.cpp settings | `JUDGES` and `LlamaCppJudge` | `n_ctx`, `n_gpu_layers`, `swa_full`, `flash_attn`, `cache_cleared_per_row` |
| Decoding | `JUDGES`: temperature, top-k, top-p, min-p, base seed | `temperature`, `sampler`, `seed_base`, `seed_scheme`, and the call's `seed` |

Inkling's valid replies in its full run at temperature 1.0 carried 398–6,929 tokens of reasoning (median 2,478). A small numeric difference that picks one token differently sends the rest of the reasoning down another path, and the labels can follow.

**Seeds.** At temperature 1.0 every call gets its own seed:

```
seed = first 8 bytes of sha256("<seed_base>|<evaluated_file>|<post_id>|<attempt>"), as an integer, mod 2**32 - 1
```

- The seed depends only on the row and the attempt. Row order does not matter, and `--ids` reproduces one row without rerunning its file.
- Each attempt gets its own seed, so a retry draws again.
- Inkling 2 Mini's and gpt-oss-120b's base seed is 20261127. `--seed` sets another base seed; Step 6's second run uses one. The two judges therefore get the same seed on the same row and attempt.
- Without a seed, llama.cpp draws a random seed for every call, and no run could be repeated. The script refuses to run a sampled judge without a base seed.

**What was tested**

- Same build, settings and GPU model, temperature 0: byte-identical. gpt-oss-20b matched on all 20 pilot calls and Inkling 2 Mini on 5. Inkling's first full run matched all 20 of its pilot calls.
- Same build, settings, GPU model and seeds, temperature 1.0, on the other RTX 4090 of the same machine: 5 of 5 byte-identical.
- Same build, settings, card and seeds, temperature 1.0, hours apart: Inkling's full run matched all 27 calls of its temperature-1.0 pilot.
- Same build, settings, GPU model and seeds, temperature 1.0, on other Snellius nodes: gpt-oss-120b's full run matched its pilot on all 20 calls and its cancelled first attempt on all 761 shared first attempts. 15 of those pilot calls and 195 of those first attempts (file 4) had run on a different node from the full run.
- Different build: gpt-oss-20b under llama-cpp-python 0.3.35, with cache reuse and the full-size sliding-window cache, differed from the 0.3.38 run in all 20 raw outputs. The two runs disagreed on 17 of 160 present/absent decisions. That count pools 8 labels over 20 responses and does not separate the build change from the settings change.
- Not tested: the same build on another GPU model, or another driver or CUDA runtime under the same build. Treat both as changes.

**Rules for every run**

1. Each judge keeps one GPU model and one build for its pilot, its full run, its Step 6 retest and any later `--ids` rescoring (Step 11).
2. Each machine gets its own build of llama-cpp-python 0.3.38. CUDA kernels are compiled per architecture: `89` for the RTX 4090, `90` for the H100. The RTX 4090 build holds no kernels for an H100.
3. Before the first run on a machine, record its build command and its `--env` output in the Machines table.
4. Nobody edits labels by hand. A row is redone by rerunning it with `--ids`.
5. Run outputs stay as produced, abandoned runs included (`data/runs/2026-11-26_inkling-2-mini_greedy/`).

**Machines.** `python scripts/rs_score_responses.py --judge second --env` prints a machine's record without loading a model. From 2026-11-27, every call log line carries the same record under `environment`. The H100 column was recorded by `slurm/00_setup_env.sbatch` on 2026-11-27, before the gpt-oss-120b pilot.

| | RTX 4090 server | H100 server |
|---|---|---|
| Judges | Inkling 2 Mini: pilot, full run, Step 6. gpt-oss-20b: stand-in tests only | gpt-oss-120b: pilot, full run, Step 6 |
| GPU (`nvidia-smi` name) | 2 × NVIDIA GeForce RTX 4090, 24,564 MiB, compute capability 8.9 | NVIDIA H100, 95,830 MiB, compute capability 9.0. The name does not give the form factor: a 700 W power limit and GPU part number 2339-889-A1 mark the H100 SXM5 94 GB. Snellius `gpu_h100`, one GPU per job |
| NVIDIA driver (CUDA driver API) | 595.99.02 (13.2) | 620.70.06 (13.5) |
| CUDA toolkit of the build | 12.0.140, host compiler `g++-12` | 12.6.20 (module `CUDA/12.6.0`), host compiler GCC 13.3.0 (module `GCCcore/13.3.0`) |
| CUDA libraries loaded | `libcudart.so.12.0.146`, `libcublas.so.12.0.2.224`, `libcublasLt.so.12.0.2.224` | `libcudart.so.12.6.37`, `libcublas.so.12.6.0.22`, `libcublasLt.so.12.6.0.22` |
| llama-cpp-python | 0.3.38 (llama.cpp `f5e6915c2`) | 0.3.38 |
| Build flags (`CMAKE_ARGS`) | `-DGGML_CUDA=on -DCMAKE_CUDA_ARCHITECTURES=89-real -DCMAKE_CUDA_HOST_COMPILER=/usr/bin/g++-12 -DLLAMA_CURL=OFF` | `-DGGML_CUDA=on -DCMAKE_CUDA_ARCHITECTURES=90-real -DLLAMA_CURL=OFF` (`slurm/00_setup_env.sbatch`, job of 2026-11-27) |
| `llama_system_info` | `CUDA : ARCHS = 890 \| USE_GRAPHS = 1 \| NATIVE_FP8 = 1 \| …` | `CUDA : ARCHS = 900 \| USE_GRAPHS = 1 \| … \| NATIVE_FP8 = 1 \| …` |
| Python, OS | 3.12.3, Linux 7.0.0-38 (glibc 2.39) | 3.12.3 (module `Python/3.12.3-GCCcore-13.3.0`), Linux 5.14.0-687.69.1.el9_8 (glibc 2.34) |
| CPU | Intel Core i7-13700K | AMD EPYC 9334 (16 of its cores per job) |

**Checking a reproduction.** Score a few rows into a new folder and compare the raw outputs with the original run's. With every item in the first table unchanged, each row prints `True`.

```bash
.venv/bin/python scripts/rs_score_responses.py --judge second --in data/responses/qwen-3.6-27b.xlsx \
    --ids P-057,P-061 --out /tmp/repro
.venv/bin/python - <<'EOF'
import json
first = lambda p: {c["post_id"]: c["raw_output"] for c in map(json.loads, open(p)) if c["attempt"] == 1}
a, b = first("data/runs/2026-11-27_thesis_set_inkling-2-mini/calls_3.jsonl"), first("/tmp/repro/logs/qwen-3.6-27b.jsonl")
print({k: a[k] == b[k] for k in b})
EOF
```

## Setup

Python 3.11 or newer (frozen with 3.12.3). llama-cpp-python needs a CUDA build, made separately on each machine (see [Reproducibility](#reproducibility)). The flags below target an RTX 4090 (`89`) with the CUDA 12.0 toolkit, which needs `g++-12` as its host compiler. Use `90` for an H100 and `80` for an A100.

```bash
uv venv .venv
CMAKE_ARGS="-DGGML_CUDA=on -DCMAKE_CUDA_ARCHITECTURES=89-real -DCMAKE_CUDA_HOST_COMPILER=/usr/bin/g++-12 -DLLAMA_CURL=OFF" \
    uv pip install --python .venv/bin/python --no-cache --no-binary llama-cpp-python -r requirements.txt
.venv/bin/python -c "import llama_cpp; assert llama_cpp.llama_supports_gpu_offload()"
.venv/bin/python scripts/rs_score_responses.py --judge second --env   # record the output in Machines
```

GGUF files download from Hugging Face on first use, at the revision pinned in `JUDGES`. Under Slurm, a job step started with `srun` gets no GPU unless it asks for one (`--gres=gpu:1`). Without a GPU, llama.cpp falls back to the CPU and reports no error.

## Running on Snellius (Slurm)

gpt-oss-120b runs on Snellius's `gpu_h100` partition, one H100 per job. Each job asks for 16 cores and 180 GB, the quarter node that one GPU already pays for (192 SBU per GPU-hour). Git ignores `slurm/`. The job files stay on Snellius and follow the MentalWellbeingPrompts project's pattern:

| File | What it does |
|---|---|
| `slurm/env.sh` | Paths, modules (`2024`, `Python/3.12.3-GCCcore-13.3.0`, `CUDA/12.6.0`), thread limits, GPU memory and offload checks. Sourced by every job |
| `slurm/00_setup_env.sbatch` | Builds the venv at `/gpfs/work5/0/prjs1296/venvs/rs-judge` from `requirements.txt`, with llama-cpp-python 0.3.38 compiled for `90-real`. Checks offload and the cached GGUF's SHA-256. Prints the `--env` record for Machines. Once |
| `slurm/01_pilot_gptoss.sbatch` | Step 3: `gptoss` on the 20 pilot responses, `gptoss-greedy` on the same 20, and a same-seed repeat of file 3's 5. Ends with `scripts/pilot_summary.py` |
| `slurm/02_full_gptoss.sbatch` | Step 4: array tasks 1–4, one evaluated-model file per H100, into `data/runs/2026-11-27_thesis_set_gptoss/`. Each task makes a second pass to fill blank rows |

```bash
sbatch slurm/00_setup_env.sbatch
sbatch --dependency=afterok:<setup job> slurm/01_pilot_gptoss.sbatch
sbatch slurm/02_full_gptoss.sbatch          # after the pilot has passed
squeue -u "$USER"                           # job output: slurm/logs/
```

- The GGUF sits in the project's Hugging Face cache (`HF_HOME=/gpfs/work5/0/prjs1296`) at the pinned revision. Run jobs set `HF_HUB_OFFLINE=1`, so they never download.
- Python runs in the batch step, not under `srun`: on Slurm 25.11 a bare `srun` step gets no GPU.
- Job output goes to `slurm/logs/`. Its files carry host names.
- The job files still name the paths of Nov 27 (`data/inputs/`, `data/scored_gptoss/`). A job written for today's layout reads `data/responses/<model>.xlsx`.
