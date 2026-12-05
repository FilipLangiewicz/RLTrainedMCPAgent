"""Diagnosis of the SFT adapter of Qwen3.5-4B: teacher forcing, greedy turns and the KV cache.

The validation score of Qwen after SFT is low, although the validation loss is low. This job compares the
prediction with a forced prefix, the greedy generation of each reference turn, and the logits with and without
the cache. It uses only validation tasks.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = "https://github.com/FilipLangiewicz/RLTrainedMCPAgent.git"
BRANCH = "68-e2-sft-settings"
CLONE = "/tmp/repo"
TASKS = ["validation-001", "validation-005", "validation-012", "validation-020", "validation-030", "validation-041"]
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
OUT = Path("/kaggle/working/diag-qwen")
OUT.mkdir(parents=True, exist_ok=True)

subprocess.run(["git", "clone", "--depth", "1", "--branch", BRANCH, REPO, CLONE], check=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-warn-conflicts", "-r", f"{CLONE}/requirements-kaggle.txt"], check=True)
subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "torchao"], check=True)
sys.path.insert(0, CLONE)

import torch  # noqa: E402

from src.models import avoid_gqa_in_sdpa, get_family, load_prompt, load_weights, merge_adapters  # noqa: E402
from src.rl.sft import AGENT_DEFAULTS, replay  # noqa: E402
from src.rl.tokens import conversation_tokens  # noqa: E402
from src.tasks import load_tasks  # noqa: E402

weights = sorted(p for p in Path("/kaggle/input").rglob("config.json") if "idm-pro-qwen3-5-4b" in p.parts)[0].parent
adapter = sorted(p for p in Path("/kaggle/input").rglob("best") if p.is_dir() and (p / "adapter_config.json").exists())[0]
print("weights", weights, "adapter", adapter, "torch", torch.__version__, flush=True)
avoid_gqa_in_sdpa()
family = get_family("qwen3.5")
prompt = load_prompt("system", "v3")
tasks = {t.id: t for t in load_tasks("validation")}
report = {"weights": str(weights), "adapter": str(adapter), "variants": {}}


def runs(mask):
    out, start = [], None
    for p, m in enumerate(mask + [0]):
        if m and start is None:
            start = p
        elif not m and start is not None:
            out.append((start, p))
            start = None
    return out


def check(model, tok, name, use_cache_check):
    rows = []
    for tid in TASKS:
        messages, tools = replay(tasks[tid], "qwen3.5", prompt, AGENT_DEFAULTS)
        ids, mask = conversation_tokens(family, tok, messages, tools)
        x = torch.tensor([ids], device="cuda")
        positions = [p for p, m in enumerate(mask) if m and p > 0]
        # Only the logits before the model tokens: the full logits of a vocabulary of 248k tokens do not fit.
        keep = torch.tensor([p - 1 for p in positions], device="cuda")
        with torch.no_grad():
            kept = model(input_ids=x, use_cache=False, logits_to_keep=keep).logits[0].float()
        row_of = {p - 1: i for i, p in enumerate(positions)}
        pred = {q: int(kept[i].argmax()) for q, i in row_of.items()}
        tf_acc = sum(pred[p - 1] == ids[p] for p in positions) / len(positions)
        turns = []
        for k, (s, e) in enumerate(runs(mask)):
            ref = ids[s:e]
            tf_turn = all(pred[p - 1] == ids[p] for p in range(s, e))
            with torch.no_grad():
                gen = model.generate(input_ids=x[:, :s], attention_mask=torch.ones_like(x[:, :s]), max_new_tokens=len(ref) + 8,
                                     do_sample=False, temperature=None, top_p=None, top_k=None, use_cache=True,
                                     pad_token_id=tok.pad_token_id or tok.eos_token_id)[0, s:].tolist()
            n = min(len(gen), len(ref))
            first_diff = next((i for i in range(n) if gen[i] != ref[i]), None)
            row = {"turn": k, "ref_tokens": len(ref), "teacher_forced_exact": tf_turn,
                   "greedy_cache_first_diff": first_diff, "ref_text": tok.decode(ref)[:300], "greedy_cache_text": tok.decode(gen)[:300]}
            if use_cache_check and k < 2:
                with torch.no_grad():
                    gen2 = model.generate(input_ids=x[:, :s], attention_mask=torch.ones_like(x[:, :s]), max_new_tokens=min(len(ref) + 8, 48),
                                          do_sample=False, temperature=None, top_p=None, top_k=None, use_cache=False,
                                          pad_token_id=tok.pad_token_id or tok.eos_token_id)[0, s:].tolist()
                    # Logits of the first reference tokens: one full pass against a prefill and steps with the cache.
                    pre = model(input_ids=x[:, :s], use_cache=True)
                    cache, step_logits = pre.past_key_values, [pre.logits[0, -1].float()]
                    for t in ref[:8]:
                        o = model(input_ids=torch.tensor([[t]], device="cuda"), past_key_values=cache, use_cache=True)
                        cache = o.past_key_values
                        step_logits.append(o.logits[0, -1].float())
                full = [kept[row_of[q]] for q in range(s - 1, s - 1 + len(step_logits)) if q in row_of]
                diff = max(float((a - b).abs().max()) for a, b in zip(step_logits, full))
                n2 = min(len(gen2), len(ref))
                row.update(greedy_nocache_first_diff=next((i for i in range(n2) if gen2[i] != ref[i]), None),
                           greedy_nocache_text=tok.decode(gen2)[:300], cache_vs_full_logit_max_diff=round(diff, 4))
            turns.append(row)
        rows.append({"task": tid, "tokens": len(ids), "teacher_forced_token_acc": round(tf_acc, 4), "turns": turns})
        print(name, tid, json.dumps({"acc": round(tf_acc, 4), "turns": [(t["teacher_forced_exact"], t["greedy_cache_first_diff"], t.get("greedy_nocache_first_diff"), t.get("cache_vs_full_logit_max_diff")) for t in turns]}), flush=True)
    report["variants"][name] = rows
    (OUT / "diag.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))


start = time.time()
tok, model = load_weights(str(weights), None, "float16")
model.to("cuda").eval()
check(model, tok, "base_fp16", True)
model = merge_adapters(model, [str(adapter)]).eval()
check(model, tok, "sft_fp16_merged", True)
print("done", round(time.time() - start), flush=True)
