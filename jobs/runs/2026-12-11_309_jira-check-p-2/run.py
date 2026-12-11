"""A CPU check for the test on real Jira on the account pandrzej. The job has no Jira token.

1. The account reads the private adapters sft-v1 and rl-v1 in Kaggle Models. The SHA-256 of each file matches manifest.json.
2. The kernel installs mcp-atlassian 0.23.1 into a separate venv. Its tool list must be equal to data/mcp_atlassian_tools.json.
   The server gets an address that does not exist (.invalid), so no request goes to a Jira site.
"""
import asyncio
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = "https://github.com/FilipLangiewicz/RLTrainedMCPAgent.git"
BRANCH = "83-e3-real-jira"
CLONE = "/tmp/repo"  # Not in the output folder, so the clone is not an output.
EXPECTED = 11  # 6 variations sft-v1 and 5 variations rl-v1.

subprocess.run(["git", "clone", "--depth", "1", "--branch", BRANCH, REPO, CLONE], check=True)
head = subprocess.run(["git", "-C", CLONE, "rev-parse", "HEAD"], check=True, capture_output=True, text=True)
print("revision", head.stdout.strip(), flush=True)
requirements = f"{CLONE}/requirements-kaggle.txt"
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-warn-conflicts", "-r", requirements], check=True)

manifests = Path("/kaggle/input").rglob("manifest.json")
found = sorted(p.parent for p in manifests if "/sft-v1/" in str(p) or "/rl-v1/" in str(p))
bad = 0
for folder in found:
    # The manifests of sft-v1 and rl-v1 have other forms, so find all SHA-256 values in the text.
    known = set(re.findall(r"\b[0-9a-f]{64}\b", (folder / "manifest.json").read_text()))
    for path in sorted(p for p in folder.iterdir() if p.is_file() and p.name != "manifest.json"):
        ok = hashlib.sha256(path.read_bytes()).hexdigest() in known
        bad += not ok
        print(folder, path.name, "ok" if ok else "DIFFERENT", flush=True)

subprocess.run([sys.executable, "-m", "venv", "/tmp/mcpa"], check=True)
subprocess.run(["/tmp/mcpa/bin/pip", "install", "-q", "mcp-atlassian==0.23.1"], check=True)
sys.path.insert(0, CLONE)
from src.remote import check_tools, server_parameters

env = {"JIRA_URL": "https://jira.invalid", "JIRA_USERNAME": "nobody@example.org", "JIRA_API_TOKEN": "dummy"}
server = server_parameters(["/tmp/mcpa/bin/mcp-atlassian"], env)
problems = asyncio.run(check_tools(server))
print("tool problems:", problems, flush=True)
result = {"variations": len(found), "different_files": bad, "tool_problems": problems}
Path("/kaggle/working/check.json").write_text(json.dumps(result) + "\n")
ok = len(found) == EXPECTED and bad == 0 and not problems
print("RESULT", "ok" if ok else "FAILED", flush=True)
