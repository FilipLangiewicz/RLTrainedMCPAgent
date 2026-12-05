"""Check of the end tokens of the six models: the generation config against Family.stop_ids of commit 33731cd.

For each model, the job prints the end tokens of the old generation (the generation config) and of the new
generation (stop_ids), with their text.
"""
import json
import subprocess
import sys
from pathlib import Path

REPO = "https://github.com/FilipLangiewicz/RLTrainedMCPAgent.git"
BRANCH = "68-e2-sft-settings"
CLONE = "/tmp/repo"
MODELS = {"idm-pro-qwen3-5-2b": "qwen3.5", "idm-pro-qwen3-5-4b": "qwen3.5", "idm-pro-gemma-4-e2b": "gemma4",
          "idm-pro-gemma-4-e4b": "gemma4", "idm-pro-bielik-1-5b-v3": "bielik", "idm-pro-bielik-4-5b-v3": "bielik"}
OUT = Path("/kaggle/working/check-stop-ids")
OUT.mkdir(parents=True, exist_ok=True)

subprocess.run(["git", "clone", "--depth", "1", "--branch", BRANCH, REPO, CLONE], check=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-warn-conflicts", "-r", f"{CLONE}/requirements-kaggle.txt"], check=True)
sys.path.insert(0, CLONE)

from transformers import AutoTokenizer, GenerationConfig  # noqa: E402

from src.models import get_family  # noqa: E402

rows = {}
for slug, family in MODELS.items():
    path = sorted(p for p in Path("/kaggle/input").rglob("config.json") if slug in p.parts)[0].parent
    tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
    try:
        config = GenerationConfig.from_pretrained(path, local_files_only=True)
        source = "generation_config.json"
    except OSError:
        config = GenerationConfig.from_model_config(json.loads((path / "config.json").read_text()) and
                                                    __import__("transformers").AutoConfig.from_pretrained(path, local_files_only=True))
        source = "config.json"
    eos = config.eos_token_id
    old = sorted(eos if isinstance(eos, list) else [eos] if eos is not None else [])
    new = get_family(family).stop_ids(tok, type("M", (), {"generation_config": config})())
    rows[slug] = {"source": source, "old": {i: tok.convert_ids_to_tokens(i) for i in old},
                  "new": {i: tok.convert_ids_to_tokens(i) for i in new}, "added": {i: tok.convert_ids_to_tokens(i) for i in new if i not in old}}
    print(slug, json.dumps(rows[slug], ensure_ascii=False), flush=True)
(OUT / "stop-ids.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
