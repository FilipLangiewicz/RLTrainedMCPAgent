"""Diagnosis: the SFT adapter of Qwen3.5-4B merged on the CPU (LocalModel of the evaluation) against a merge on the GPU.

Job 126 (merge on the GPU) reproduces the reference turns. Job 130 (LocalModel, merge on the CPU) does not, from the
same first prompt. This job loads both models, compares their weights and the first greedy turn of the same prompts.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = "https://github.com/FilipLangiewicz/RLTrainedMCPAgent.git"
BRANCH = "68-e2-sft-settings"
CLONE = "/tmp/repo"
TASKS = ["validation-001", "validation-002", "validation-003", "validation-007", "validation-009", "validation-012"]
OUT = Path("/kaggle/working/diag-qwen-merge")
OUT.mkdir(parents=True, exist_ok=True)
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

subprocess.run(["git", "clone", "--depth", "1", "--branch", BRANCH, REPO, CLONE], check=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-warn-conflicts", "-r", f"{CLONE}/requirements-kaggle.txt"], check=True)
subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "torchao"], check=True)
sys.path.insert(0, CLONE)

import torch  # noqa: E402

from src.models import LocalModel, avoid_gqa_in_sdpa, get_family, load_prompt, load_weights, merge_adapters  # noqa: E402
from src.rl.sft import AGENT_DEFAULTS, replay  # noqa: E402
from src.tasks import load_tasks  # noqa: E402

weights = sorted(p for p in Path("/kaggle/input").rglob("config.json") if "idm-pro-qwen3-5-4b" in p.parts)[0].parent
adapter = sorted(p for p in Path("/kaggle/input").rglob("best") if p.is_dir() and (p / "adapter_config.json").exists())[0]
family = get_family("qwen3.5")
prompt = load_prompt("system", "v3")
tasks = {t.id: t for t in load_tasks("validation")}
report = {}

cpu_merged = LocalModel("qwen3.5", str(weights), dtype="float16", device="cuda:0", adapters=[str(adapter)])
avoid_gqa_in_sdpa()
tok, gpu_model = load_weights(str(weights), None, "float16")
gpu_model.to("cuda:1")
gpu_model = merge_adapters(gpu_model, [str(adapter)]).eval()

a = dict(cpu_merged.model.named_parameters())
b = dict(gpu_model.named_parameters())
diffs = sorted(((float((a[n].float().cpu() - b[n].float().cpu()).abs().max()), n) for n in a if n in b), reverse=True)
report["params_only_in_one"] = [n for n in a if n not in b][:10] + [n for n in b if n not in a][:10]
report["largest_weight_diffs"] = diffs[:10]
report["params_with_diff_above_1e-2"] = sum(d > 1e-2 for d, _ in diffs)
print("weight diffs", json.dumps(report), flush=True)

rows = []
for tid in TASKS:
    messages, tools = replay(tasks[tid], "qwen3.5", prompt, AGENT_DEFAULTS)
    first = messages[:2]
    text = family.render(tok, first, tools, False)
    ids = tok(text, return_tensors="pt", add_special_tokens=False)["input_ids"]
    outs = {}
    for name, model, dev in (("cpu_merge", cpu_merged.model, "cuda:0"), ("gpu_merge", gpu_model, "cuda:1")):
        with torch.no_grad():
            x = ids.to(dev)
            g = model.generate(input_ids=x, attention_mask=torch.ones_like(x), max_new_tokens=80, do_sample=False,
                               temperature=None, top_p=None, top_k=None, pad_token_id=tok.eos_token_id)[0, x.shape[1]:]
        outs[name] = tok.decode(g)
    out_local = cpu_merged.generate(first, tools)
    row = {"task": tid, **outs, "localmodel_generate_text": out_local.text[:200],
           "localmodel_calls": [(c.name, c.arguments) for c in out_local.calls]}
    rows.append(row)
    print(json.dumps(row, ensure_ascii=False), flush=True)
report["turns"] = rows
(OUT / "diag-merge.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))
