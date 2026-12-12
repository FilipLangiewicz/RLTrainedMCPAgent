"""RL run rl-gemma-4-e4b-v1a-r10: it continues rl-gemma-4-e4b-v1a-r9 (job 271) from its last checkpoint (the public output of combainsidm/rltrainedmcpagent-rl-gemma-4-e4b-v1a-r9).

The config is the same, except the deadline of 10 h and rl.steps 125: the run stops after the validation of step 125, after epoch 1."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = "https://github.com/FilipLangiewicz/RLTrainedMCPAgent.git"
BRANCH = "79-rl-settings"
CLONE = "/tmp/repo"
JOB = "2026-12-12_277_rl-gemma-4-e4b-v1a-r10"
# Each stage is one RL run. "resume" names the output folder of an earlier run (this job or a kernel source).
# "needs" names a stage of this job that must end with the status complete, else the stage does not start.
STAGES = [{'codename': 'rl-gemma-4-e4b-v1a-r10', 'kind': 'train', 'vllm': False, 'resume': 'rl-gemma-4-e4b-v1a-r9'}]
VLLM = "vllm==0.33.0"  # The version of jobs 51 to 83.
ENV = "/tmp/vllm-env"
# Stop the last stage before the 12-hour limit of the session. The RL deadline of each config is shorter.
DEADLINE_S = int(11.6 * 3600)
# A CUDA error (for example an illegal memory access) stops the process. A new process continues the run.
ATTEMPTS = 4
RETRY_MIN_S = 1800


def find_output(rel: str) -> Path:
    """A folder of an earlier stage: first in this job, then in the output of an earlier job (kernel source)."""
    local = Path("/kaggle/working") / rel
    if local.exists():
        return local
    head = rel.split("/")[0]
    found = sorted(p for p in Path("/kaggle/input").rglob(head) if p.is_dir() and (p / rel[len(head):].lstrip("/")).exists())
    if not found:
        raise FileNotFoundError(f"no folder {rel} in /kaggle/working or /kaggle/input")
    return found[0] / rel[len(head):].lstrip("/")


def find_model(path: str, marker: str) -> str:
    """The mount path of a Kaggle Model can change, so find the folder by the slug, the variation and a file."""
    parts = Path(path).parts
    slug, variation = parts[3], parts[5] if len(parts) > 5 else None
    found = sorted(p.parent for p in Path("/kaggle/input").rglob(marker)
                   if slug in p.parts and (variation is None or variation in p.parts))
    if not found:
        raise FileNotFoundError(f"no {marker} for {path} in /kaggle/input")
    return str(found[0])


def config_file(codename: str) -> Path:
    import yaml

    cfg = yaml.safe_load(Path(f"{CLONE}/jobs/runs/{JOB}/{codename}.yaml").read_text())
    weights = find_model(cfg["model"]["path"], "config.json")
    cfg["model"]["path"] = weights
    cfg["model"]["adapters"] = [find_model(a, "adapter_config.json") for a in cfg["model"].get("adapters") or []]
    manifest = Path(weights) / "manifest.json"
    if manifest.is_file():
        cfg["model"]["revision"] = json.loads(manifest.read_text()).get("commit")
    path = Path("/tmp") / f"{codename}.yaml"
    path.write_text(yaml.safe_dump(cfg))
    print(codename, json.dumps(cfg), flush=True)
    return path


def status_of(codename: str) -> str | None:
    file = Path("/kaggle/working") / codename / "status.json"
    return json.loads(file.read_text()).get("status") if file.exists() else None


def main() -> None:
    job_start = time.time()
    subprocess.run(["git", "clone", "--depth", "1", "--branch", BRANCH, REPO, CLONE], check=True)
    print("commit", subprocess.run(["git", "-C", CLONE, "rev-parse", "HEAD"], check=True, capture_output=True,
                                   text=True).stdout.strip(), flush=True)
    import torch

    print("torch", torch.__version__, "gpus", torch.cuda.device_count(), flush=True)
    assert torch.cuda.device_count() == 2, "this job needs 2 GPUs (T4 x2): check the phone verification of the account"
    need_vllm = any(s.get("vllm") for s in STAGES)
    venv = None
    if need_vllm:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "uv"], check=True)
        # vLLM brings its own PyTorch, so it gets a separate environment. Both installs run at the same time.
        venv = subprocess.Popen(f"uv venv -q --python 3.12 {ENV} && uv pip install -q --python {ENV}/bin/python {VLLM}",
                                shell=True)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-warn-conflicts", "-r",
                    f"{CLONE}/requirements-kaggle.txt"], check=True)
    # The Kaggle image has torchao 0.10. PEFT 0.21 stops with an ImportError for torchao below 0.16.
    subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "torchao"], check=True)
    if venv is not None:
        venv.wait()
        print("vllm install exit", venv.returncode, flush=True)
    end = time.time() + DEADLINE_S
    for stage in STAGES:
        codename = stage["codename"]
        if stage.get("needs") and status_of(stage["needs"]) != "complete":
            print(codename, "skipped: the stage", stage["needs"], "has the status", status_of(stage["needs"]), flush=True)
            continue
        env = {**os.environ, "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "PYTHONUNBUFFERED": "1",
               "RL_JOB_START": str(job_start)}
        if need_vllm:
            env["VLLM_PYTHON"] = f"{ENV}/bin/python"
        out = Path(f"/kaggle/working/{codename}")
        try:
            cmd = [sys.executable, "-m", "src.rl.train", str(config_file(codename)), "--output", str(out)]
            resume = str(find_output(stage["resume"])) if stage.get("resume") else None
        except Exception as e:  # noqa: BLE001  A missing input must not delete the output of the earlier stages.
            print(codename, "setup failed:", repr(e), flush=True)
            continue
        for attempt in range(1, ATTEMPTS + 1):
            # After an error, the run continues from its own last checkpoint, else from the first source.
            own = any((out / "checkpoints").glob("step-*/optimizer.pt"))
            source = str(out) if own else resume
            start = time.time()
            proc = subprocess.Popen(cmd + (["--resume", source] if source else []), cwd=CLONE, env=env)
            try:
                code = proc.wait(timeout=max(60.0, end - time.time()))
            except subprocess.TimeoutExpired:
                proc.kill()
                code = "timeout"
            status = status_of(codename)
            print(json.dumps({"stage": codename, "attempt": attempt, "resume": source, "exit": code,
                              "time_s": round(time.time() - start), "status": status}), flush=True)
            if status != "error" or end - time.time() < RETRY_MIN_S:
                break
            # Keep the files of the failed attempt. The next attempt writes new ones.
            for name in ("status.json", "run.json"):
                if (out / name).exists():
                    (out / name).rename(out / f"{Path(name).stem}-attempt-{attempt}.json")
            time.sleep(30)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001  Kaggle deletes the output of a failed kernel.
        print("job failed:", repr(e), flush=True)
