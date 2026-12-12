"""Relay of the RL run rl-gemma-4-e2b-v1b-r2 (job 197): copy its last checkpoint into a public output.

The output of a private notebook is not visible to other accounts. This CPU job copies the last checkpoint
with an optimizer state, the folder best/ and the small records. Another account continues the run from it."""
import shutil
from pathlib import Path

CODE = "rl-gemma-4-e2b-v1b-r2"
found = sorted(p for p in Path("/kaggle/input").rglob(CODE) if p.is_dir() and (p / "checkpoints").is_dir())
assert found, f"no folder {CODE} with checkpoints in /kaggle/input"
src, dst = found[0], Path("/kaggle/working") / CODE
steps = sorted((p for p in (src / "checkpoints").glob("step-*") if (p / "optimizer.pt").exists()),
               key=lambda p: int(p.name.split("-")[-1]))
assert steps, "no checkpoint with an optimizer state"
shutil.copytree(steps[-1], dst / "checkpoints" / steps[-1].name)
for name in ("best", "final"):
    if (src / name).is_dir():
        shutil.copytree(src / name, dst / name)
for name in ("run.json", "status.json", "metrics.jsonl"):
    if (src / name).is_file():
        shutil.copy2(src / name, dst / name)
print("relay", src, "->", dst, "checkpoint", steps[-1].name, flush=True)
