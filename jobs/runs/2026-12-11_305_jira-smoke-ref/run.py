"""A CPU smoke test on real Jira: the reference solutions of 3 test tasks use the real tool server.

The scripted model replays the reference calls, so all 3 tasks must be correct. The test checks the reset, the
snapshots, the grade and the lock on the real project. The push script puts the three variables of the agent account
into a private copy of this file. This file in the repository has no token.
"""
import os
import subprocess
import sys
from pathlib import Path

REPO = "https://github.com/FilipLangiewicz/RLTrainedMCPAgent.git"
BRANCH = "83-e3-real-jira"
CLONE = "/tmp/repo"  # Not in the output folder, so the clone is not an output.
TASKS = ["test-127", "test-143", "test-158"]  # update, sprint and refusal

missing = [k for k in ("JIRA_URL", "JIRA_USERNAME", "JIRA_API_TOKEN") if not os.environ.get(k)]
assert not missing, f"the push script must give the variables of the agent account: {missing}"

subprocess.run(["git", "clone", "--depth", "1", "--branch", BRANCH, REPO, CLONE], check=True)
head = subprocess.run(["git", "-C", CLONE, "rev-parse", "HEAD"], check=True, capture_output=True, text=True)
print("revision", head.stdout.strip(), flush=True)
requirements = f"{CLONE}/requirements-kaggle.txt"
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-warn-conflicts", "-r", requirements], check=True)
# The Kaggle image has no ensurepip, so "python -m venv" fails. uv makes the separate venv of the server.
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "uv"], check=True)
subprocess.run([sys.executable, "-m", "uv", "venv", "-q", "--python", sys.executable, "/tmp/mcpa"], check=True)
subprocess.run([sys.executable, "-m", "uv", "pip", "install", "-q", "--python", "/tmp/mcpa/bin/python",
                "mcp-atlassian==0.23.1"], check=True)
sys.path.insert(0, CLONE)

from src.remote import Client, check_identity

# Stop before any change if the token is not the token of the agent account.
check_identity(Client.from_env(os.environ))
print("identity: agent account without the admin permission", flush=True)

from src.evaluate import run_evaluation
from src.models import FAMILIES, ScriptedModel
from src.tasks import load_tasks

by_instruction = {t.instruction: t for t in load_tasks("test") if t.id in TASKS}
qwen = FAMILIES["qwen3.5"]


def reference(messages, step):
    task = by_instruction[messages[1]["content"]]
    done = sum(m["role"] == "assistant" for m in messages)
    if done < len(task.calls):
        return qwen.format_calls([task.calls[done].model_dump()])
    return task.reference_answer


cfg = {"codename": "jira-smoke-ref", "model": {"backend": "scripted", "family": "qwen3.5"},
       "agent": {"prompt": "v3"}, "tasks": {"split": "test", "ids": TASKS},
       "environment": {"kind": "remote", "board": "test-data", "server": ["/tmp/mcpa/bin/mcp-atlassian"]}}
metrics = run_evaluation(cfg, Path("/kaggle/working/jira-smoke-ref"), model=ScriptedModel(reference))
print("score", metrics["score"], "n", metrics["n"], flush=True)
print("RESULT", "ok" if metrics["score"] == 1.0 and metrics["n"] == len(TASKS) else "FAILED", flush=True)
