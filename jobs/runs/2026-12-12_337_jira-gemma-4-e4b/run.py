"""Test of Gemma 4 E4B on real Jira (idm-pro-065): the base model, the adapter sft-v1 and the adapter rl-v1 on 20 test tasks.

The three variants run one after the other, because only one run at a time can use the project DATA. The push script
puts the three variables of the agent account into a private copy of this file. This file in the repository has no
token. trajectories.jsonl stays on Kaggle. For a demo video, each task also gets a small file demo/<task>.json.
"""
import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

REPO = "https://github.com/FilipLangiewicz/RLTrainedMCPAgent.git"
BRANCH = "83-e3-real-jira"
CLONE = "/tmp/repo"  # Not in the output folder, so the clone is not an output.
JOB = "2026-12-12_337_jira-gemma-4-e4b"
CODENAMES = ["jira-gemma-4-e4b-base", "jira-gemma-4-e4b-sft", "jira-gemma-4-e4b-rl"]
END = time.time() + float(os.environ.get("JOB_HOURS", "6")) * 3600

missing = [k for k in ("JIRA_URL", "JIRA_USERNAME", "JIRA_API_TOKEN") if not os.environ.get(k)]
assert not missing, f"the push script must give the variables of the agent account: {missing}"

import torch

assert torch.cuda.is_available(), "no GPU: check the phone verification of the account"
print("torch", torch.__version__, "cuda", torch.version.cuda, flush=True)

subprocess.run(["git", "clone", "--depth", "1", "--branch", BRANCH, REPO, CLONE], check=True)
head = subprocess.run(["git", "-C", CLONE, "rev-parse", "HEAD"], check=True, capture_output=True, text=True)
print("revision", head.stdout.strip(), flush=True)
requirements = f"{CLONE}/requirements-kaggle.txt"
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-warn-conflicts", "-r", requirements], check=True)
# The Kaggle image has torchao 0.10. PEFT 0.21 stops with an ImportError for torchao below 0.16.
subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "torchao"], check=True)
# The Kaggle image has no ensurepip, so "python -m venv" fails. uv makes the separate venv of the server.
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "uv"], check=True)
subprocess.run([sys.executable, "-m", "uv", "venv", "-q", "--python", sys.executable, "/tmp/mcpa"], check=True)
subprocess.run([sys.executable, "-m", "uv", "pip", "install", "-q", "--python", "/tmp/mcpa/bin/python",
                "mcp-atlassian==0.23.1"], check=True)
sys.path.insert(0, CLONE)

import yaml

from src.remote import Client, RemoteError, check_identity

# Stop before any change if the token is not the token of the agent account.
check_identity(Client.from_env(os.environ))
print("identity: agent account without the admin permission", flush=True)

# Two copies of this job (two Kaggle accounts) can wait in the queue. The first copy that starts writes a claim
# into the project. The second copy sees the claim and stops before it changes the project.
CLAIM = "/rest/api/2/project/DATA/properties/job-claim"
client, me = Client.from_env(os.environ), f"{JOB}-{uuid.uuid4().hex[:8]}"
try:
    held = client.request("GET", CLAIM)["value"]
except RemoteError as e:
    if e.status != 404:
        raise
    held = None
if held and held["holder"] != me and time.time() - held["since"] < 8 * 3600:
    print("RESULT stopped: another copy of the job uses the project", held, flush=True)
    sys.exit(0)
client.request("PUT", CLAIM, {"holder": me, "since": time.time()})
print("claim", me, flush=True)


def variation(slug: str, name: str) -> Path:
    """The folder of a Kaggle Model variation. The mount path can change, so search for it."""
    files = sorted(p for p in Path("/kaggle/input").rglob("config.json") if slug in p.parts and f"/{name}/" in str(p))
    files = files or sorted(p for p in Path("/kaggle/input").rglob("adapter_config.json")
                            if slug in p.parts and f"/{name}/" in str(p))
    return files[0].parent


def config_file(codename: str) -> Path:
    cfg = yaml.safe_load(Path(f"{CLONE}/jobs/runs/{JOB}/{codename}.yaml").read_text())
    slug = cfg["model"].pop("slug")
    cfg["model"]["path"] = str(variation(slug, "base"))
    cfg["model"]["adapters"] = [str(variation(slug, name)) for name in cfg["model"].get("adapters") or []]
    cfg["environment"]["server"] = ["/tmp/mcpa/bin/mcp-atlassian"]
    path = Path("/tmp") / f"{codename}.yaml"
    path.write_text(yaml.safe_dump(cfg))
    print(codename, json.dumps(cfg["model"]), flush=True)
    return path


def demo_files(output: Path) -> None:
    """One small file for each task, for a demo video. The site address stays in the private output."""
    folder = output / "demo"
    folder.mkdir(exist_ok=True)
    for line in (output / "trajectories.jsonl").read_text(encoding="utf-8").splitlines():
        traj = json.loads(line)
        (folder / f"{traj['task_id']}.json").write_text(json.dumps(traj, ensure_ascii=False), encoding="utf-8")


unlock = [sys.executable, "-m", "src.remote", "unlock", "test-data"]
code = 0
for codename in CODENAMES:
    output = Path("/kaggle/working") / codename
    # A broken connection or a failed reset stops one evaluation. Two more tries continue it with --resume.
    for attempt in range(3):
        if time.time() > END - 1800:
            print("deadline: no time for", codename, flush=True)
            code = "deadline"
            break
        cmd = [sys.executable, "-m", "src.evaluate", str(config_file(codename)), "--output", str(output)]
        if (output / "results.jsonl").exists():
            cmd.append("--resume")
        try:
            code = subprocess.run(cmd, check=False, cwd=CLONE, timeout=max(60.0, END - time.time())).returncode
        except subprocess.TimeoutExpired:
            # The results of the complete tasks stay in results.jsonl. The next job continues with --resume.
            code = "deadline"
        print(codename, "try", attempt + 1, "exit code", code, flush=True)
        if code == 0:
            break
        subprocess.run(unlock, check=False, cwd=CLONE)
        if code == "deadline":
            break
    if (output / "trajectories.jsonl").exists():
        demo_files(output)
    if code == "deadline":
        break
client.request("DELETE", CLAIM)
print("RESULT done", flush=True)
