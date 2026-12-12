"""RL of Gemma 4 E2B after SFT (idm-pro-049), variant v1b: the engine vLLM in place of transformers, part 1.

vLLM samples on GPU 0, and one trainer copy runs on GPU 1. All other settings are the same as in rl-gemma-4-e2b-v1a.
A smoke test of 2 steps comes first. If the steps are faster and the score at step 0 is the same, Gemma 4 E2B continues with this variant."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = "https://github.com/FilipLangiewicz/RLTrainedMCPAgent.git"
BRANCH = "79-rl-settings"
CLONE = "/tmp/repo"
JOB = "2026-12-08_167_rl-gemma-4-e2b-v1b"
# Each stage is one RL run. "resume" names the output folder of an earlier run (this job or a kernel source).
# "needs" names a stage of this job that must end with the status complete, else the stage does not start.
STAGES = [{'codename': 'rl-gemma-4-e2b-v1b-smoke', 'kind': 'train', 'vllm': True}, {'codename': 'rl-gemma-4-e2b-v1b', 'kind': 'train', 'vllm': True, 'needs': 'rl-gemma-4-e2b-v1b-smoke'}]
VLLM = "vllm==0.33.0"  # The version of jobs 51 to 83.
ENV = "/tmp/vllm-env"
# Stop the last stage before the 12-hour limit of the session. The RL deadline of each config is shorter.
DEADLINE_S = int(11.6 * 3600)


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
        env = {**os.environ, "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "PYTHONUNBUFFERED": "1"}
        if need_vllm:
            env["VLLM_PYTHON"] = f"{ENV}/bin/python"
        out = f"/kaggle/working/{codename}"
        try:
            cmd = [sys.executable, "-m", "src.rl.train", str(config_file(codename)), "--output", out]
            if stage.get("resume"):
                cmd += ["--resume", str(find_output(stage["resume"]))]
        except Exception as e:  # noqa: BLE001  A missing input must not delete the output of the earlier stages.
            print(codename, "setup failed:", repr(e), flush=True)
            continue
        start = time.time()
        proc = subprocess.Popen(cmd, cwd=CLONE, env=env)
        try:
            code = proc.wait(timeout=max(60.0, end - time.time()))
        except subprocess.TimeoutExpired:
            proc.kill()
            code = "timeout"
        print(json.dumps({"stage": codename, "exit": code, "time_s": round(time.time() - start),
                          "status": status_of(codename)}), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001  Kaggle deletes the output of a failed kernel.
        print("job failed:", repr(e), flush=True)
