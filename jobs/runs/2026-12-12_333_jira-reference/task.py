"""Test of the reference models of the baseline on real Jira (idm-pro-070), in a private benchmark task of Kaggle.

Only a benchmark task has the model proxy of Kaggle. The models, the effort and the limits are the same as in job 35.
Run one model at a time, because only one run at a time can use the project DATA. The push script puts the three
variables of the agent account into a private copy of this file. This file in the repository has no token.
trajectories.jsonl stays on Kaggle. The reference report comes from it in the task. For a demo video, each task also
gets a small file demo/<task>.json, because Kaggle keeps only the output of the last run of the task.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import kaggle_benchmarks as kbench

REPO = "https://github.com/FilipLangiewicz/RLTrainedMCPAgent.git"
BRANCH = "83-e3-real-jira"
CLONE = "/tmp/repo"
EFFORT = "medium"
# 20 tasks of test-data (docs/JIRA_MCP.md, "Selection of the tasks"). The push script can give a short list for a test.
IDS = os.environ.get("TASK_IDS", "test-121,test-123,test-125,test-127,test-129,test-131,test-133,test-137,test-138,"
                     "test-142,test-143,test-145,test-147,test-148,test-151,test-152,test-154,test-156,test-158,"
                     "test-160").split(",")
SUFFIX = os.environ.get("RUN_SUFFIX", "")
# The push of a task also runs the default model. This list keeps that run free and away from Jira.
MODELS = {
    "anthropic/claude-haiku-5-5": "claude-haiku-5-5",
    "anthropic/claude-sonnet-5-5@default": "claude-sonnet-5-5",
    "anthropic/claude-opus-5-5@default": "claude-opus-5-5",
    "google/gemini-4-argon": "gemini-4-argon",
}


def setup() -> None:
    missing = [k for k in ("JIRA_URL", "JIRA_USERNAME", "JIRA_API_TOKEN") if not os.environ.get(k)]
    assert not missing, f"the push script must give the variables of the agent account: {missing}"
    if not Path(CLONE).exists():
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", BRANCH, REPO, CLONE], check=True)
    head = subprocess.run(["git", "-C", CLONE, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    print("HEAD", head, sys.version, flush=True)
    packages = ["mcp", "pydantic", "openai", "pyyaml", "python-dotenv", "uv"]
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", *packages], check=False)
    # The server of the tools gets its own venv, so that its packages do not change the packages of the agent.
    if not Path("/tmp/mcpa/bin/mcp-atlassian").exists():
        subprocess.run([sys.executable, "-m", "uv", "venv", "-q", "--python", sys.executable, "/tmp/mcpa"], check=True)
        subprocess.run([sys.executable, "-m", "uv", "pip", "install", "-q", "--python", "/tmp/mcpa/bin/python",
                        "mcp-atlassian==0.23.1"], check=True)
    sys.path.insert(0, CLONE)
    from src.remote import Client, check_identity

    # Stop before any change if the token is not the token of the agent account.
    check_identity(Client.from_env(os.environ))
    print("identity: agent account without the admin permission", flush=True)


@kbench.task(name="jira_reference")
def jira_reference(llm) -> bool:
    if llm.model not in MODELS:
        print("SKIP", llm.model, flush=True)
        return True
    setup()
    import yaml

    codename = "jira-" + MODELS[llm.model] + SUFFIX
    base = os.environ["MODEL_PROXY_URL"].removesuffix("/openapi").removesuffix("/genai") + "/openapi"
    config = Path(f"/tmp/{codename}.yaml")
    config.write_text(yaml.safe_dump({
        "model": {"backend": "openai", "path": llm.model, "base_url": base, "api_key_env": "MODEL_PROXY_API_KEY",
                  "temperature": None, "reasoning_effort": EFFORT},
        "agent": {"prompt": "v3", "max_steps": 25, "loop_limit": 3, "error_limit": 5},
        "tasks": {"split": "test", "ids": IDS},
        "environment": {"kind": "remote", "board": "test-data", "server": ["/tmp/mcpa/bin/mcp-atlassian"]},
    }))
    output = Path(f"/kaggle/working/{codename}")
    unlock = [sys.executable, "-m", "src.remote", "unlock", "test-data"]
    # A broken connection or a failed reset stops one evaluation. Two more tries continue it with --resume.
    for attempt in range(3):
        command = [sys.executable, "-m", "src.evaluate", str(config), "--output", str(output)]
        if (output / "results.jsonl").exists():
            command.append("--resume")
        done = subprocess.run(command, cwd=CLONE, capture_output=True, text=True)
        print(done.stdout[-3000:], done.stderr[-3000:], "try", attempt + 1, "EXIT", done.returncode, flush=True)
        if done.returncode == 0:
            break
        subprocess.run(unlock, cwd=CLONE, check=False)
    if (output / "trajectories.jsonl").exists():
        (output / "demo").mkdir(exist_ok=True)
        for line in (output / "trajectories.jsonl").read_text(encoding="utf-8").splitlines():
            traj = json.loads(line)
            (output / "demo" / f"{traj['task_id']}.json").write_text(json.dumps(traj, ensure_ascii=False),
                                                                     encoding="utf-8")
    if (output / "metrics.json").exists():
        subprocess.run([sys.executable, "-m", "src.evaluate", "--reference-report", str(output)], cwd=CLONE, check=False)
    # The task ends normally after a failure, so that the results stay.
    return True


jira_reference.run(llm=kbench.llm)
