"""Diagnosis of the loops of Qwen3.5-4B after SFT: the real agent loop on validation tasks against the reference.

Job 126 showed that the model reproduces the reference turns from the reference prefix. This job runs the agent
loop of the evaluation and finds the first turn in which the conversation of the model leaves the reference.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = "https://github.com/FilipLangiewicz/RLTrainedMCPAgent.git"
BRANCH = "68-e2-sft-settings"
CLONE = "/tmp/repo"
COUNT = 24
OUT = Path("/kaggle/working/diag-qwen-loop")
OUT.mkdir(parents=True, exist_ok=True)
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

subprocess.run(["git", "clone", "--depth", "1", "--branch", BRANCH, REPO, CLONE], check=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-warn-conflicts", "-r", f"{CLONE}/requirements-kaggle.txt"], check=True)
subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "torchao"], check=True)
sys.path.insert(0, CLONE)

from src.evaluate import evaluate_task  # noqa: E402
from src.models import LocalModel, get_family, load_prompt  # noqa: E402
from src.rl.sft import AGENT_DEFAULTS, replay  # noqa: E402
from src.rl.tokens import conversation_tokens  # noqa: E402
from src.tasks import load_tasks  # noqa: E402

weights = sorted(p for p in Path("/kaggle/input").rglob("config.json") if "idm-pro-qwen3-5-4b" in p.parts)[0].parent
adapter = sorted(p for p in Path("/kaggle/input").rglob("best") if p.is_dir() and (p / "adapter_config.json").exists())[0]
family = get_family("qwen3.5")
prompt = load_prompt("system", "v3")
model = LocalModel("qwen3.5", str(weights), dtype="float16", adapters=[str(adapter)])
tok = model.tokenizer
tasks = load_tasks("validation")[:COUNT]
rows = []
for task in tasks:
    result, traj = evaluate_task(task, model, prompt, 25)
    ref_messages, tools = replay(task, "qwen3.5", prompt, AGENT_DEFAULTS)
    real, _ = conversation_tokens(family, tok, traj["messages"], tools)
    ref, _ = conversation_tokens(family, tok, ref_messages, tools)
    first = next((i for i in range(min(len(real), len(ref))) if real[i] != ref[i]), None)
    # The message of the model conversation that holds the first different token.
    where = None
    if first is not None:
        for k in range(1, len(traj["messages"]) + 1):
            if len(conversation_tokens(family, tok, traj["messages"][:k], tools)[0]) > first:
                where = k - 1
                break
    row = {"task": task.id, "category": task.category, "grade": result["grade"], "stop": result["stop_reason"],
           "calls": result["tool_calls"], "ref_calls": len(task.calls), "first_diff_token": first,
           "diff_message": where, "diff_role": traj["messages"][where]["role"] if where is not None else None,
           "real_context": tok.decode(real[max(0, (first or 0) - 120): (first or 0) + 120]) if first is not None else None,
           "ref_context": tok.decode(ref[max(0, (first or 0) - 120): (first or 0) + 120]) if first is not None else None,
           "real_calls": [(c["name"], c["arguments"]) for c in traj["tool_calls"]][:8],
           "ref_calls_list": [(c.name, c.arguments) for c in task.calls]}
    rows.append(row)
    print(json.dumps({k: row[k] for k in ("task", "category", "grade", "stop", "calls", "ref_calls", "first_diff_token", "diff_role")}), flush=True)
    (OUT / "diag-loop.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
print("score", sum(r["grade"] in ("correct", "correct_refusal") for r in rows), "of", len(rows), flush=True)
