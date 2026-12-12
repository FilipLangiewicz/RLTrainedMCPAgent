"""Results of the RL run of Gemma 4 E4B after epoch 1 (idm-pro-052): the adapters sft-v1 and final/ of job 271.

1. Validation: src.rl.sft --score-only, the procedure of the SFT validation score (120 tasks, greedy).
2. Test: src.evaluate on the 200 test tasks, as for the baseline and SFT. The model is too large for one GPU,
   so one process uses both GPUs (model.device: auto), as in job 116."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = "https://github.com/FilipLangiewicz/RLTrainedMCPAgent.git"
BRANCH = "79-rl-settings"
CLONE = "/tmp/repo"
JOB = "2026-12-12_275_rl-gemma-4-e4b-v1a"
# Each stage is one command:
# - "score": the validation score of the SFT procedure (src.rl.sft --score-only), one model copy on each GPU;
# - "evaluate": src.evaluate on the tasks of the config, one half of the tasks on each GPU.
# An adapter "output:<folder>" comes from the output of an earlier job (kernel source).
STAGES = [{'codename': 'rl-gemma-4-e4b-v1a-val', 'kind': 'score'},
          {'codename': 'rl-gemma-4-e4b-v1a-test', 'kind': 'evaluate', 'shards': 1}]
END = time.time() + 11.6 * 3600


def find_model(path: str, marker: str) -> str:
    """The mount path of a Kaggle Model can change, so find the folder by the slug, the variation and a file."""
    parts = Path(path).parts
    slug, variation = parts[3], parts[5] if len(parts) > 5 else None
    found = sorted(p.parent for p in Path("/kaggle/input").rglob(marker)
                   if slug in p.parts and (variation is None or variation in p.parts))
    if not found:
        raise FileNotFoundError(f"no {marker} for {path} in /kaggle/input")
    return str(found[0])


def find_output(rel: str) -> str:
    head = rel.split("/")[0]
    found = sorted(p for p in Path("/kaggle/input").rglob(head) if p.is_dir() and (p / rel[len(head):].lstrip("/")).exists())
    if not found:
        raise FileNotFoundError(f"no folder {rel} in /kaggle/input")
    return str(found[0] / rel[len(head):].lstrip("/"))


def config_file(codename: str) -> Path:
    import yaml

    cfg = yaml.safe_load(Path(f"{CLONE}/jobs/runs/{JOB}/{codename}.yaml").read_text())
    weights = find_model(cfg["model"]["path"], "config.json")
    cfg["model"]["path"] = weights
    cfg["model"]["adapters"] = [find_output(a.removeprefix("output:")) if a.startswith("output:")
                                else find_model(a, "adapter_config.json") for a in cfg["model"].get("adapters") or []]
    manifest = Path(weights) / "manifest.json"
    if manifest.is_file():
        cfg["model"]["revision"] = json.loads(manifest.read_text()).get("commit")
    path = Path("/tmp") / f"{codename}.yaml"
    path.write_text(yaml.safe_dump(cfg))
    print(codename, json.dumps(cfg), flush=True)
    return path


def wait(processes: list) -> list:
    codes = []
    for p in processes:
        try:
            codes.append(p.wait(timeout=max(60.0, END - time.time())))
        except subprocess.TimeoutExpired:
            p.kill()
            codes.append("timeout")
    return codes


def main() -> None:
    subprocess.run(["git", "clone", "--depth", "1", "--branch", BRANCH, REPO, CLONE], check=True)
    print("commit", subprocess.run(["git", "-C", CLONE, "rev-parse", "HEAD"], check=True, capture_output=True,
                                   text=True).stdout.strip(), flush=True)
    import torch

    print("torch", torch.__version__, "gpus", torch.cuda.device_count(), flush=True)
    assert torch.cuda.device_count() == 2, "this job needs 2 GPUs (T4 x2): check the phone verification of the account"
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-warn-conflicts", "-r",
                    f"{CLONE}/requirements-kaggle.txt"], check=True)
    # The Kaggle image has torchao 0.10. PEFT 0.21 stops with an ImportError for torchao below 0.16.
    subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "torchao"], check=True)
    for stage in STAGES:
        codename, output = stage["codename"], Path("/kaggle/working") / stage["codename"]
        env = {**os.environ, "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "PYTHONUNBUFFERED": "1"}
        start = time.time()
        try:
            config = config_file(codename)
        except Exception as e:  # noqa: BLE001  A missing input must not delete the output of the other stages.
            print(codename, "setup failed:", repr(e), flush=True)
            continue
        if stage["kind"] == "score":
            codes = wait([subprocess.Popen([sys.executable, "-m", "src.rl.sft", str(config), "--output", str(output),
                                            "--score-only"], cwd=CLONE, env=env)])
        elif stage.get("shards") == 1:
            codes = wait([subprocess.Popen([sys.executable, "-m", "src.evaluate", str(config), "--output", str(output)],
                                           cwd=CLONE, env=env)])
        else:
            shards = [output / "shards" / str(i) for i in range(2)]
            codes = wait([subprocess.Popen([sys.executable, "-m", "src.evaluate", str(config), "--output", str(shard),
                                            "--shard", f"{i}/2"], cwd=CLONE, env={**env, "CUDA_VISIBLE_DEVICES": str(i)})
                          for i, shard in enumerate(shards)])
            if all(code == 0 for code in codes):
                subprocess.run([sys.executable, "-m", "src.evaluate", "--merge", *map(str, shards), "--output",
                                str(output)], cwd=CLONE, check=False)
        print(json.dumps({"stage": codename, "exit": codes, "time_s": round(time.time() - start)}), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001  Kaggle deletes the output of a failed kernel.
        print("job failed:", repr(e), flush=True)
