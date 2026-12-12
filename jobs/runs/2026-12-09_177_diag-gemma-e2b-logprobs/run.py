"""Diagnosis: the log-probabilities of the sampler and the trainer differ for Gemma 4 E2B after SFT (job 161).

Job 161 gave a mean difference of 0.09 and a maximum of 20, but Gemma 4 E4B gave 0.0003. The job samples rollouts of
validation tasks with the transformers engine. Then it computes the log-probabilities again on both copies, in the
train mode and in the eval mode. It also counts values that are not finite in the outputs of the decoder layers.
No model trains in this job.

Version 1 found no difference in a new process. Version 2 first does the steps of an RL run before step 1:
the memory check on both copies and a greedy validation of 8 tasks with a context limit of 32768 tokens.
"""
import json
import subprocess
import sys
from pathlib import Path

REPO = "https://github.com/FilipLangiewicz/RLTrainedMCPAgent.git"
BRANCH = "79-rl-settings"
CLONE = "/tmp/repo"
OUT = Path("/kaggle/working/diag-gemma-e2b-logprobs")
SLUG = "idm-pro-gemma-4-e2b"


def find(slug: str, variation: str, marker: str) -> str:
    return str(min(p.parent for p in Path("/kaggle/input").rglob(marker) if slug in p.parts and variation in p.parts))


def main() -> None:
    subprocess.run(["git", "clone", "--depth", "1", "--branch", BRANCH, REPO, CLONE], check=True)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-warn-conflicts", "-r",
                    f"{CLONE}/requirements-kaggle.txt"], check=True)
    subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "torchao"], check=True)
    sys.path.insert(0, CLONE)
    import torch

    from src.models import load_prompt
    from src.rl.config import resolve
    from src.rl.engines import TransformersEngine
    from src.rl.policy import Policy
    from src.rl.rollouts import run_rollouts
    from src.rl.tokens import build_samples
    from src.tasks import load_tasks

    OUT.mkdir(parents=True, exist_ok=True)
    cfg = resolve({"model": {"family": "gemma4", "path": find(SLUG, "base", "config.json"),
                             "adapters": [find(SLUG, "sft-v1", "adapter_config.json")]}})
    rl = cfg["rl"]
    main_copy = Policy(cfg["model"], rl, "cuda:1")
    copies = [Policy(cfg["model"], rl, "cuda:0", shared_tables=main_copy.tables()), main_copy]
    report = {"weights_equal": all(torch.equal(a.detach().cpu(), b.detach().cpu()) for a, b in
                                   zip(copies[0].base.state_dict().values(), copies[1].base.state_dict().values()))}
    nonfinite = {"count": 0, "layers": set()}

    def hook(name):
        def check(module, args, out):
            x = out[0] if isinstance(out, tuple) else out
            if torch.is_tensor(x) and not torch.isfinite(x).all():
                nonfinite["count"] += 1
                nonfinite["layers"].add(name)
        return check

    for copy in copies:
        for name, module in copy.model.named_modules():
            if name.endswith(tuple(f"layers.{i}" for i in range(64))) and "vision" not in name and "audio" not in name:
                module.register_forward_hook(hook(name))
    from src.rl.train import memory_check

    report["memory_check"] = [memory_check(c, rl["max_sample_tokens"]) for c in copies]
    engine = TransformersEngine({**cfg, "rl": {**rl, "eval_max_context_tokens": 32768}}, copies)
    greedy = run_rollouts(engine, [(t, i) for i, t in enumerate(load_tasks("validation")[8:16])],
                          load_prompt("system", "v3"), cfg["agent"], "binary", temperature=0.0, max_context=32768)
    report["greedy_grades"] = [r.grade for r in greedy]
    tasks = load_tasks("validation")[:8]
    jobs = [(t, i) for i, t in enumerate(tasks)]
    rollouts = run_rollouts(engine, jobs, load_prompt("system", "v3"), cfg["agent"], "binary")
    report["nonfinite_in_sampling"] = nonfinite["count"]
    nonfinite["count"] = 0
    rows = []
    for k, r in enumerate(rollouts):
        samples, _ = build_samples(r.turns, rl["max_sample_tokens"], 1.0)
        for s in samples:
            old = [lp for p, (m, lp) in enumerate(zip(s.mask, s.old_logprobs)) if m and p > 0]
            positions = [p for p, m in enumerate(s.mask) if m and p > 0]
            row = {"rollout": k, "sampled_by_copy": k % 2, "tokens": len(s.ids), "model_tokens": len(old)}
            for c, copy in enumerate(copies):
                for mode in ("train", "eval"):
                    getattr(copy.model, mode)()
                    with torch.no_grad():
                        lp = copy.logprobs(s.ids, s.mask).float().cpu().tolist()
                    diff = [abs(a - b) for a, b in zip(lp, old)]
                    worst = max(range(len(diff)), key=diff.__getitem__) if diff else None
                    row[f"copy{c}_{mode}"] = {
                        "mean": round(sum(diff) / max(len(diff), 1), 5), "max": round(max(diff, default=0), 3),
                        "over_1": sum(d > 1 for d in diff),
                        "worst_position": positions[worst] if worst is not None else None,
                        "worst_token": copy.tokenizer.convert_ids_to_tokens(s.ids[positions[worst]]) if worst is not None else None}
                copy.model.eval()
            rows.append(row)
            print(json.dumps(row), flush=True)
    report["nonfinite_in_trainer"] = nonfinite["count"]
    report["nonfinite_layers"] = sorted(nonfinite["layers"])
    report["samples"] = rows
    (OUT / "diag.json").write_text(json.dumps(report, indent=2, default=str))
    print(json.dumps({k: v for k, v in report.items() if k != "samples"}), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001  Kaggle deletes the output of a failed kernel.
        import traceback
        traceback.print_exc()
        print("job failed:", repr(e), flush=True)
