"""Write the trajectories of two tasks of the Argon run of job 333 into small files for the demo videos.

The source is the output of the benchmark task of job 333. Its last run is the run of Gemini 4 Argon.
trajectories.jsonl stays on Kaggle. Only the two small files are outputs.
"""
import json
from pathlib import Path

TASKS = {"test-142", "test-151"}
files = sorted(Path("/kaggle/input").rglob("trajectories.jsonl"))
print("files", [str(f) for f in files], flush=True)
source = next(f for f in files if "gemini-4-argon" in str(f))
out = Path("/kaggle/working/demo")
out.mkdir(parents=True, exist_ok=True)
for line in source.read_text(encoding="utf-8").splitlines():
    traj = json.loads(line)
    if traj["task_id"] in TASKS:
        (out / f"gemini-4-argon-{traj['task_id']}.json").write_text(json.dumps(traj, ensure_ascii=False), encoding="utf-8")
        print("wrote", traj["task_id"], len(traj["tool_calls"]), "calls", flush=True)
