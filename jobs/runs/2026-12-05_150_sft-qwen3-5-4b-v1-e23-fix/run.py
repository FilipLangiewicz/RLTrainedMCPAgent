"""Evaluation of the SFT run sft-qwen3-5-4b-v1, with the fix of the end tokens.

The adapters of epochs 2 and 3 (job 124) run on the validation tasks. If one is better than epoch 1, it runs on the test tasks.

A model that fits on one GPU runs with one process on each GPU (each process does one half of the tasks).
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = "https://github.com/FilipLangiewicz/RLTrainedMCPAgent.git"
BRANCH = "68-e2-sft-settings"
CLONE = "/tmp/repo"  # Not in the output folder, so the clone is not an output.
JOB = "2026-12-05_150_sft-qwen3-5-4b-v1-e23-fix"
# Each codename with its number of processes: 2 is one process on each GPU, 1 is one process on both GPUs.
CODENAMES = {"sft-qwen3-5-4b-v1-e2-val": 2, "sft-qwen3-5-4b-v1-e3-val": 2, "sft-qwen3-5-4b-v1-e23-test": 2}
STEPS = {"sft-qwen3-5-4b-v1-e2-val": 122, "sft-qwen3-5-4b-v1-e3-val": 183}
# Job 146 measured epoch 1 with the same code: 0.9167. The test runs only if epoch 2 or 3 is better.
EPOCH1_SCORE = 0.9167
END = time.time() + 11.3 * 3600  # Stop the processes before the 12-hour limit of the session.

import torch

assert torch.cuda.device_count() == 2, "this job needs 2 GPUs (T4 x2): check the phone verification of the account"
print("torch", torch.__version__, "cuda", torch.version.cuda, flush=True)

subprocess.run(["git", "clone", "--depth", "1", "--branch", BRANCH, REPO, CLONE], check=True)
print("commit", subprocess.run(["git", "-C", CLONE, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip(), flush=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-warn-conflicts", "-r", f"{CLONE}/requirements-kaggle.txt"], check=True)
# The Kaggle image has torchao 0.10. PEFT 0.21 stops with an ImportError for torchao below 0.16.
subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "torchao"], check=True)

import yaml


def config_file(codename: str) -> Path:
    cfg = yaml.safe_load(Path(f"{CLONE}/jobs/runs/{JOB}/{codename}.yaml").read_text())
    # The mount path of a Kaggle Model can change, so find the weights by the slug and config.json.
    slug = Path(cfg["model"]["path"]).parts[3]
    weights = sorted(p for p in Path("/kaggle/input").rglob("config.json") if slug in p.parts)[0].parent
    cfg["model"]["path"] = str(weights)
    # An adapter "output:<folder>" comes from the output of the SFT job (kernel source).
    adapters = []
    for adapter in cfg["model"].get("adapters") or []:
        if adapter.startswith("output:"):
            rel = Path(adapter.removeprefix("output:"))
            adapter = str(sorted(p for p in Path("/kaggle/input").rglob(rel.name)
                                 if p.is_dir() and str(p).endswith(str(rel)))[0])
        adapters.append(adapter)
    cfg["model"]["adapters"] = adapters
    manifest = weights / "manifest.json"
    if manifest.is_file():
        cfg["model"]["revision"] = json.loads(manifest.read_text())["commit"]
    path = Path("/tmp") / f"{codename}.yaml"
    path.write_text(yaml.safe_dump(cfg))
    print(codename, json.dumps(cfg), flush=True)
    return path


best = None
for codename, SHARDS in CODENAMES.items():
    output = Path("/kaggle/working") / codename
    if codename.endswith("-test"):
        # The test uses the adapter of the epoch with the best validation score. An equal score keeps the earlier epoch.
        scores = {}
        for name in STEPS:
            metrics = Path("/kaggle/working") / name / "metrics.json"
            if metrics.exists():
                scores[name] = json.loads(metrics.read_text())["score"]
        best = max(scores, key=lambda n: (scores[n], -STEPS[n])) if scores else None
        print("validation scores", scores, "epoch 1", EPOCH1_SCORE, "best", best, flush=True)
        if best is None or scores[best] <= EPOCH1_SCORE:
            print("epoch 1 stays the best epoch: no test run", flush=True)
            continue
        text = Path(f"{CLONE}/jobs/runs/{JOB}/{codename}.yaml").read_text().replace("STEP", str(STEPS[best]))
        Path(f"{CLONE}/jobs/runs/{JOB}/{codename}.yaml").write_text(text)
    try:
        config = config_file(codename)
    except Exception as e:  # noqa: BLE001  A missing input must not delete the output of the other evaluations.
        print(codename, "setup failed:", repr(e), flush=True)
        continue
    shards = [output / "shards" / str(i) for i in range(SHARDS)] if SHARDS > 1 else [output]
    processes = []
    for i, shard in enumerate(shards):
        env = {**os.environ, "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"}
        command = [sys.executable, "-m", "src.evaluate", str(config), "--output", str(shard)]
        if SHARDS > 1:
            command += ["--shard", f"{i}/{SHARDS}"]
            env["CUDA_VISIBLE_DEVICES"] = str(i)  # Each process sees only its GPU as "cuda".
        processes.append(subprocess.Popen(command, cwd=CLONE, env=env))
    codes = []
    for p in processes:
        try:
            codes.append(p.wait(timeout=max(0.0, END - time.time())))
        except subprocess.TimeoutExpired:
            p.kill()
            codes.append("timeout")
    print(codename, "exit codes", codes, flush=True)
    # An error of the kernel deletes all output. Thus a failed process does not stop the job.
    if SHARDS > 1 and all(code == 0 for code in codes):
        subprocess.run([sys.executable, "-m", "src.evaluate", "--merge", *map(str, shards), "--output", str(output)],
                       cwd=CLONE, check=False)
