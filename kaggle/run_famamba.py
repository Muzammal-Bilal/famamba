"""Kaggle GPU job: the benchmark cells that are not affordable on a CPU.

Electricity has 321 variables, and on the four-core machine used for the rest
of this paper a single cell at H=720 projects to roughly ten hours. Those
cells run here instead.

The budget flags below are deliberately identical to the ones used locally
(see scripts/protocol_cpu.txt). Hardware is allowed to differ between cells
because it changes only wall-clock; the protocol is not, because it changes
the numbers. Keeping them the same is what makes the finished table one
experiment rather than two.

Results land in /kaggle/working/results_out and are collected from the
kernel's output.
"""

import json
import os
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

REPO_URL = "https://github.com/Muzammal-Bilal/famamba.git"
WORK = Path("/kaggle/working")
REPO = WORK / "famamba"

# Same reduced protocol as every cell already in the table.
MAIN_BUDGET = {
    "train.epochs": 15,
    "train.patience": 4,
    "train.max_batches": 150,
    "eval.val_max_batches": 120,
}
ABLATION_BUDGET = {
    "train.epochs": 12,
    "train.patience": 3,
    "train.max_batches": 60,
    "eval.val_max_batches": 60,
}

# The cells missing from the local sweep, most expensive first so that a
# session that runs short loses the cheapest work rather than the costliest.
MISSING = [
    ("electricity", "itransformer", 720),
    ("electricity", "famamba", 720),
    ("electricity", "itransformer", 336),
    ("electricity", "famamba", 336),
    ("electricity", "itransformer", 192),
    ("electricity", "vanilla_mamba", 720),
    ("weather", "famamba", 720),
]

SESSION_START = time.time()
DEADLINE = SESSION_START + 10.5 * 3600


def sh(*args):
    print("$", " ".join(str(a) for a in args), flush=True)
    subprocess.run([str(a) for a in args], check=True)


if not REPO.is_dir():
    sh("git", "clone", "--depth", "1", REPO_URL, str(REPO))
os.chdir(REPO)
sys.path.insert(0, str(REPO))
sh("git", "log", "-1", "--oneline")

import torch  # noqa: E402

device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"torch {torch.__version__} on {device}", flush=True)
if device == "cuda":
    print(torch.cuda.get_device_name(0), flush=True)

sh(sys.executable, "-m", "src.data.download", "--all")

from src.config import load_config  # noqa: E402
from src.train import pick_device, results_exist, train_one_run  # noqa: E402

torch_device = pick_device(device)
done, failed = [], []
for dataset, model, horizon in MISSING:
    if time.time() > DEADLINE:
        print("out of session budget", flush=True)
        break
    cfg = load_config(dataset, model, pred_len=horizon, seed=2021,
                      overrides=dict(MAIN_BUDGET))
    if results_exist(cfg):
        continue
    print(f"\n=== {dataset} {model} H={horizon} ===", flush=True)
    started = time.time()
    try:
        train_one_run(cfg, device=torch_device)
        done.append((dataset, model, horizon, round(time.time() - started)))
    except Exception:
        traceback.print_exc()
        failed.append((dataset, model, horizon))

# Ablations are cheap individually but there are 24 of them; the GPU clears
# them in the time one Electricity cell takes on the CPU.
if time.time() < DEADLINE - 1800:
    try:
        sh(sys.executable, "-m", "scripts.run_ablations", "--all",
           "--datasets", "etth1", "--horizons", "96",
           *[arg for key, value in ABLATION_BUDGET.items()
             for arg in ("--set", f"{key}={value}")])
    except Exception:
        traceback.print_exc()

try:
    sh(sys.executable, "-m", "scripts.run_efficiency")
except Exception:
    traceback.print_exc()

out = WORK / "results_out"
out.mkdir(exist_ok=True)
count = 0
for path in (REPO / "results").rglob("*.json"):
    shutil.copy(path, out / path.name)
    count += 1
(out / "MANIFEST.json").write_text(json.dumps({
    "runs": count,
    "completed_here": done,
    "failed": failed,
    "session_hours": round((time.time() - SESSION_START) / 3600, 2),
    "device": torch.cuda.get_device_name(0) if device == "cuda" else "cpu",
    "torch": torch.__version__,
    "protocol": MAIN_BUDGET,
}, indent=2))
print(f"\n{len(done)} cells completed here, {len(failed)} failed, "
      f"{count} result files staged", flush=True)
for row in done:
    print("  done:", row, flush=True)
