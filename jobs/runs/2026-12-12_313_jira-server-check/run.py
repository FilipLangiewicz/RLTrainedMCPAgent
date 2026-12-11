"""A CPU check of the real tool server on Kaggle, on the account gpla77. The job has no Jira token.

Job 307 showed that "python -m venv" fails on Kaggle, because the image has no ensurepip. This job installs
mcp-atlassian 0.23.1 into a separate venv with uv. The tool list must be equal to data/mcp_atlassian_tools.json.
The server gets an address that does not exist (.invalid), so no request goes to a Jira site.
"""
import asyncio
import json
import subprocess
import sys
from pathlib import Path

REPO = "https://github.com/FilipLangiewicz/RLTrainedMCPAgent.git"
BRANCH = "83-e3-real-jira"
CLONE = "/tmp/repo"  # Not in the output folder, so the clone is not an output.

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
from src.remote import check_tools, server_parameters

env = {"JIRA_URL": "https://jira.invalid", "JIRA_USERNAME": "nobody@example.org", "JIRA_API_TOKEN": "dummy"}
server = server_parameters(["/tmp/mcpa/bin/mcp-atlassian"], env)
problems = asyncio.run(check_tools(server))
print("tool problems:", problems, flush=True)
result = {"tool_problems": problems}
Path("/kaggle/working/check.json").write_text(json.dumps(result) + "\n")
ok = not problems
print("RESULT", "ok" if ok else "FAILED", flush=True)
