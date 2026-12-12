"""SFT run: a LoRA adapter from the reference solutions of the train tasks (issue idm-pro-037).

Usage: python -m src.rl.sft <config.yaml> --output <folder> [--resume <folder>]
       python -m src.rl.sft <config.yaml> --output <folder> --score-only

With --score-only, the run gives only the validation score of the SFT procedure for model.adapters. The last adapter
stays a separate LoRA adapter, as in the SFT validation. The loader merges the other adapters into the base weights,
as in an RL run.

The output folder gets only small files: run.json, metrics.jsonl, status.json, and the adapters in checkpoints/,
best/ and final/. The run never ends with an error code, so that Kaggle keeps the output.
"""

import argparse
import copy
import json
import math
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import yaml

from src.evaluate import evaluate_task
from src.models import ScriptedModel, check_config, get_family, load_prompt
from src.rl import checkpoint
from src.rl.config import (
    AGENT_DEFAULTS,
    IGNORE_TASKS,
    MODEL_DEFAULTS,
    ConfigError,
    _flat,
)
from src.rl.rollouts import GOOD, group_stats, run_rollouts
from src.rl.tokens import conversation_tokens
from src.rl.train import (
    Records,
    Updater,
    epoch_order,
    git_commit,
    gpu_count,
    is_oom,
    memory,
    memory_check,
    split_samples,
    versions,
)
from src.tasks import load_tasks

SFT_DEFAULTS = {
    "split": "train", "eval_split": "validation", "ignore_tasks": IGNORE_TASKS, "limit": None, "eval_limit": None,
    "max_sample_tokens": 8192, "epochs": 3, "batch_size": 16, "learning_rate": 1e-4, "warmup_share": 0.03,
    "weight_decay": 0.0, "max_grad_norm": 1.0, "lora_rank": 16, "lora_alpha": 32, "lora_dropout": 0.0, "seed": 0,
    "copies": None, "eval_loss_every": 15, "eval_score": True, "eval_max_context_tokens": 32768,
    "memory_check": True, "loss_scale": 1024.0, "logprob_chunk": 256, "deadline_hours": 11.0, "keep_checkpoints": 2,
}
SECTIONS = {"model": MODEL_DEFAULTS, "agent": AGENT_DEFAULTS, "sft": SFT_DEFAULTS}
# Only this key can change between the jobs of one run. A change of sft.epochs changes the schedule.
RUN_LENGTH_KEYS = ("sft.deadline_hours",)
# More out-of-memory errors in one step cancel the update of this step (design Decision 4).
MAX_OOM_PER_STEP = 2


class ReplayError(RuntimeError):
    """The replay of a reference solution does not give the correct grade. The message names the task."""


class SampleLengthError(RuntimeError):
    """A sample is longer than sft.max_sample_tokens. The message names each such task."""


# Config

def resolve(raw: dict, score_only: bool = False) -> dict:
    """Add the defaults and check the keys. An unknown key stops the run, because a typo must not give a silent default."""
    raw = copy.deepcopy(raw or {})
    raw.pop("codename", None)
    for section in raw:
        if section not in SECTIONS:
            raise ConfigError(f"unknown section '{section}' (use {', '.join(SECTIONS)})")
    cfg = {}
    for section, defaults in SECTIONS.items():
        given = raw.get(section) or {}
        for key in given:
            if key not in defaults:
                raise ConfigError(f"unknown key '{section}.{key}'")
        cfg[section] = {**copy.deepcopy(defaults), **given}
    model, sft = cfg["model"], cfg["sft"]
    if not model["family"] or not model["path"]:
        raise ConfigError("the config must give model.family and model.path")
    if model["backend"] != "transformers":
        raise ConfigError("an SFT run needs model.backend: transformers")
    if model["thinking"]:
        raise ConfigError("model.thinking must be false: the reference solutions have no thinking text")
    if model["adapters"] and not score_only:
        raise ConfigError("model.adapters is not allowed: an SFT run starts from the base weights")
    if score_only and not model["adapters"]:
        raise ConfigError("--score-only needs model.adapters")
    check_config({k: v for k, v in model.items() if k != "adapters"})
    if "test" in (sft["split"], sft["eval_split"]):
        raise ConfigError("the split test is not allowed in an SFT run")
    for key in ("epochs", "batch_size", "max_sample_tokens"):
        if not isinstance(sft[key], int) or sft[key] < 1:
            raise ConfigError(f"sft.{key} must be a positive integer")
    sft["ignore_tasks"] = list(sft["ignore_tasks"] or [])
    return cfg


def load(path: str | Path, score_only: bool = False) -> dict:
    return resolve(yaml.safe_load(Path(path).read_text(encoding="utf-8")), score_only)


def differences(a: dict, b: dict) -> list[str]:
    """The keys with another value, without the keys of the run length."""
    fa, fb = _flat(a), _flat(b)
    return sorted(k for k in set(fa) | set(fb) if k not in RUN_LENGTH_KEYS and fa.get(k) != fb.get(k))


def check_ignore(ignore: list[str], *task_lists) -> None:
    known = {t.id for tasks in task_lists for t in tasks}
    unknown = [i for i in ignore if i not in known]
    if unknown:
        raise ConfigError(f"sft.ignore_tasks has ids that are not in the splits: {', '.join(unknown)}")


def policy_settings(sft: dict) -> dict:
    """The settings of Policy and memory_check, which use the key names of an RL config."""
    return {"lora_rank": sft["lora_rank"], "lora_alpha": sft["lora_alpha"], "lora_dropout": sft["lora_dropout"],
            "logprob_chunk": sft["logprob_chunk"], "temperature": 1.0}


# Samples

@dataclass
class Example:
    task_id: str
    ids: list[int]
    # 1 for a token of a model turn, 0 for the prompt, the tool results and the template tokens.
    mask: list[int]

    @property
    def model_tokens(self) -> int:
        return sum(self.mask)


class _ReplayModel(ScriptedModel):
    """A scripted model that keeps the tool list of the agent loop."""

    tools = None

    def generate(self, messages, tools):
        self.tools = tools
        return super().generate(messages, tools)


def replay(task, family: str, prompt, agent: dict) -> tuple[list[dict], list[dict]]:
    """Do the reference solution with the agent loop and the simulator, one call in each model turn.

    Return the messages and the tool list, as the evaluation gives them to the model.
    """
    fam = get_family(family)
    calls = [c.model_dump() for c in task.calls]
    outputs = [fam.format_calls([c]) for c in calls] + [task.reference_answer]
    model = _ReplayModel(outputs, family=family)
    result, traj = evaluate_task(task, model, prompt, agent["max_steps"], agent["loop_limit"], agent["error_limit"])
    if result["grade"] not in GOOD or result["stop_reason"] != "answer" or model.steps != len(outputs):
        raise ReplayError(f"{task.id}: the replay of the reference solution gives the grade {result['grade']} "
                          f"after {model.steps} turns ({result['reason']})")
    done = [{"name": r["name"], "arguments": r["arguments"]} for r in traj["tool_calls"]]
    if done != calls:
        # The parser of the family must give the reference arguments, else the sample teaches other values.
        raise ReplayError(f"{task.id}: the parsed calls of the replay differ from the reference calls")
    return traj["messages"], model.tools


def make_samples(tasks: list, family: str, tokenizer, prompt, agent: dict, ignore: set) -> list[Example]:
    samples = []
    for task in tasks:
        if task.id in ignore:
            continue
        messages, tools = replay(task, family, prompt, agent)
        ids, mask = conversation_tokens(get_family(family), tokenizer, messages, tools)
        samples.append(Example(task.id, ids, mask))
    return samples


def length_check(samples: list[Example], limit: int) -> None:
    """Stop before the weights load if a sample is too long. After the first step, no length rule stops the run."""
    long = [f"{s.task_id} ({len(s.ids)})" for s in samples if len(s.ids) > limit]
    if long:
        raise SampleLengthError(f"{len(long)} samples are longer than sft.max_sample_tokens = {limit}: "
                                f"{', '.join(long)}. Add the tasks to sft.ignore_tasks or raise the limit.")


def sample_stats(tasks: list, samples: list[Example]) -> dict:
    lengths = [len(s.ids) for s in samples]
    return {"tasks": len(tasks), "samples": len(samples), "ignored": len(tasks) - len(samples),
            "max_tokens": max(lengths, default=0),
            "mean_tokens": round(sum(lengths) / len(lengths), 1) if lengths else 0.0,
            "model_tokens": sum(s.model_tokens for s in samples)}


# Update

def lr_factor(index: int, total: int, warmup: int) -> float:
    """The factor of the learning rate in the update `index` (from 0): linear warmup, then a cosine decay to 0."""
    if index < warmup:
        return (index + 1) / warmup
    progress = (index - warmup) / max(1, total - warmup)
    return 0.5 * (1.0 + math.cos(math.pi * min(progress, 1.0)))


def schedule_steps(samples: int, sft: dict) -> tuple[int, int, int]:
    """Steps in one epoch, steps in all epochs and warmup steps."""
    per_epoch = math.ceil(samples / sft["batch_size"])
    total = per_epoch * sft["epochs"]
    return per_epoch, total, math.ceil(sft["warmup_share"] * total)


def _set_device(policy) -> None:
    import torch

    if torch.cuda.is_available() and str(policy.device).startswith("cuda"):
        torch.cuda.set_device(torch.device(policy.device))


def sft_backward(policy, samples: list[Example], total_tokens: int, scale: float) -> dict:
    """The gradients of the samples of one copy. An OOM of one sample skips this sample only."""
    import torch

    _set_device(policy)
    params = policy.parameters()
    total = [torch.zeros_like(p, dtype=torch.float32) for p in params]
    stats = {"samples": 0, "oom": 0, "loss_sum": 0.0, "tokens": 0}
    policy.model.train()
    try:
        for s in samples:
            failed = False
            try:
                logp = policy.logprobs(s.ids, s.mask)
                loss = -logp.sum()
                (loss * (scale / total_tokens)).backward()
                for t, p in zip(total, params):
                    if p.grad is not None:
                        t += p.grad
                stats["samples"] += 1
                stats["loss_sum"] += float(loss.detach())
                stats["tokens"] += int(logp.numel())
            except Exception as e:
                if not is_oom(e):
                    raise
                stats["oom"] += 1
                failed = True
                print(f"out of memory in the sample {s.task_id} of {len(s.ids)} tokens", flush=True)
            finally:
                for p in params:
                    p.grad = None
                loss = logp = None
            if failed:
                policy.free_memory()
    finally:
        policy.model.eval()
    for t, p in zip(total, params):
        p.grad = t
    return stats


def forward_loss(policy, samples: list[Example]) -> dict:
    """The sum of the loss of the samples without gradients."""
    import torch

    _set_device(policy)
    stats = {"samples": 0, "oom": 0, "loss_sum": 0.0, "tokens": 0}
    with torch.no_grad():
        for s in samples:
            try:
                logp = policy.logprobs(s.ids, s.mask)
                stats["loss_sum"] += float(-logp.sum())
                stats["tokens"] += int(logp.numel())
                stats["samples"] += 1
            except Exception as e:
                if not is_oom(e):
                    raise
                stats["oom"] += 1
                policy.free_memory()
            logp = None
    return stats


def _on_copies(policies: list, samples: list, work) -> list[dict]:
    parts = split_samples(samples, len(policies))
    with ThreadPoolExecutor(max_workers=len(policies)) as pool:
        return list(pool.map(lambda x: work(*x), zip(policies, parts)))


class SftUpdater(Updater):
    """The SFT update over one or more model copies, with the loss scale and the sync of the RL updater."""

    def step(self, samples: list[Example]) -> dict:
        import torch

        tokens = sum(s.model_tokens for s in samples)
        lr = self.optimizer.param_groups[0]["lr"]
        result = {"samples": len(samples), "model_tokens": tokens, "lr": lr, "update": False, "oom": 0}
        if tokens:
            stats = _on_copies(self.policies, samples, lambda p, part: sft_backward(p, part, tokens, self.loss_scale))
            main = self.policies[-1]
            params = main.parameters()
            for other in self.policies[:-1]:
                for p, q in zip(params, other.parameters()):
                    p.grad += q.grad.to(p.device)
                    q.grad = None
            oom = sum(s["oom"] for s in stats)
            done = sum(s["tokens"] for s in stats)
            result.update(oom=oom, loss=round(sum(s["loss_sum"] for s in stats) / max(done, 1), 6),
                          loss_scale=self.loss_scale)
            if oom > MAX_OOM_PER_STEP:
                result["cancelled"] = "too many out-of-memory errors"
            else:
                for p in params:
                    p.grad /= self.loss_scale
                norm = float(torch.nn.utils.clip_grad_norm_(params, self.rl["max_grad_norm"]))
                result["grad_norm"] = round(norm, 5) if math.isfinite(norm) else str(norm)
                if not math.isfinite(norm):
                    # fp16 can give an infinite gradient. A smaller loss scale avoids it in the next step.
                    result["nonfinite_grad"] = True
                    self.loss_scale = max(self.loss_scale / 2, 1.0)
                else:
                    self.optimizer.step()
                    result["update"] = True
                    self.good_steps += 1
                    if self.good_steps % 50 == 0:
                        self.loss_scale = min(self.loss_scale * 2, 2.0**16)
            for p in params:
                p.grad = None
        # The schedule follows the step count, also after a skipped update, so that it ends with the last epoch.
        if self.scheduler is not None:
            self.scheduler.step()
        result["lora_sync_max_diff"] = self.sync()
        return result


# The loop

class SftLoop:
    """The loop over the epochs. The model parts are methods, so that a test can replace them."""

    def __init__(self, cfg: dict, records: Records, samples: list[Example], clock=time.time):
        self.cfg, self.sft, self.records, self.samples, self.clock = cfg, cfg["sft"], records, samples, clock
        self.started = clock()
        self.step, self.epoch, self.position = 0, 0, 0
        self.best_epoch, self.best_score, self.best_loss = None, None, None
        self.pending = None
        # The time of the last validation. A validation that does not fit before the deadline goes to the next job.
        self.validation_s = 0.0
        self.saved_step = None
        self.devices: list[str] = []

    def past_deadline(self, extra_s: float = 0.0) -> bool:
        return self.clock() - self.started + extra_s > 3600 * self.sft["deadline_hours"]

    # Model parts
    def train_step(self, batch: list[Example]) -> dict:
        raise NotImplementedError

    def eval_loss(self) -> dict:
        return {}

    def eval_score(self) -> dict:
        return {}

    def save_checkpoint(self) -> None:
        self.saved_step = self.step

    def save_best(self, info: dict) -> None:
        pass

    def save_final(self, info: dict) -> None:
        pass

    def state(self) -> dict:
        return {"step": self.step, "epoch": self.epoch, "position": self.position, "pending": self.pending,
                "validation_s": self.validation_s,
                "best_epoch": self.best_epoch, "best_score": self.best_score, "best_loss": self.best_loss}

    def set_state(self, state: dict) -> None:
        self.step, self.epoch, self.position = state["step"], state["epoch"], state["position"]
        self.pending = state.get("pending")
        self.validation_s = state.get("validation_s", 0.0)
        self.best_epoch, self.best_score, self.best_loss = state["best_epoch"], state["best_score"], state["best_loss"]
        self.saved_step = self.step

    def run(self) -> str:
        sft, count = self.sft, len(self.samples)
        if self.pending is not None:
            self.end_epoch(self.pending)
            if self.epoch < sft["epochs"] and self.past_deadline():
                return "deadline"
        while self.epoch < sft["epochs"]:
            order = epoch_order(count, sft["seed"], self.epoch)
            while self.position < count:
                batch = [self.samples[i] for i in order[self.position: self.position + sft["batch_size"]]]
                start = time.perf_counter()
                result = self.train_step(batch)
                self.step += 1
                self.position += len(batch)
                row = {"kind": "step", "step": self.step, "epoch": self.epoch + 1, **result}
                row.update(time_s=round(time.perf_counter() - start, 1),
                           elapsed_h=round((self.clock() - self.started) / 3600, 3), **memory(self.devices))
                self.records.append("metrics.jsonl", [row])
                print("step", json.dumps({k: row.get(k) for k in ("step", "epoch", "loss", "lr", "grad_norm",
                                                                  "update", "time_s")}), flush=True)
                self.records.set_status(status="running", step=self.step, epoch=self.epoch + 1)
                every = sft["eval_loss_every"]
                if every and self.step % every == 0 and self.position < count:
                    self.record_loss(self.epoch + 1)
                if self.past_deadline():
                    if self.position >= count:
                        # The validation of this epoch comes first in the next job.
                        self.pending, self.epoch, self.position = self.epoch, self.epoch + 1, 0
                    self.save_checkpoint()
                    return "deadline"
            done = self.epoch
            self.epoch, self.position = self.epoch + 1, 0
            if self.past_deadline(self.validation_s):
                self.pending = done
                self.save_checkpoint()
                return "deadline"
            self.end_epoch(done)
            if self.epoch < sft["epochs"] and self.past_deadline():
                return "deadline"
        return "complete"

    def record_loss(self, epoch: int) -> dict:
        start = time.perf_counter()
        result = self.eval_loss()
        if result:
            row = {"kind": "eval_loss", "step": self.step, "epoch": epoch, **result,
                   "time_s": round(time.perf_counter() - start, 1)}
            self.records.append("metrics.jsonl", [row])
            print("eval_loss", json.dumps(row), flush=True)
        return result

    def end_epoch(self, epoch: int) -> None:
        """The validation of a finished epoch (from 0), the best adapter and a checkpoint."""
        began = self.clock()
        loss = self.record_loss(epoch + 1).get("loss")
        score = None
        if self.sft["eval_score"]:
            start = time.perf_counter()
            result = self.eval_score()
            score = result.get("score")
            row = {"kind": "eval_score", "step": self.step, "epoch": epoch + 1, **result,
                   "time_s": round(time.perf_counter() - start, 1)}
            self.records.append("metrics.jsonl", [row])
            print("eval_score", json.dumps(row), flush=True)
        if score is not None:
            # On a small validation set, two epochs often have the same score. Then the lower loss decides.
            better = (self.best_score is None or score > self.best_score
                      or (score == self.best_score and loss is not None and self.best_loss is not None
                          and loss < self.best_loss))
        else:
            better = loss is not None and (self.best_loss is None or loss < self.best_loss)
        info = {"epoch": epoch + 1, "step": self.step, "eval_loss": loss, "score": score}
        if better:
            self.best_epoch, self.best_score, self.best_loss = epoch + 1, score, loss
            self.save_best(info)
        self.pending = None
        self.validation_s = round(self.clock() - began, 1)
        self.records.append("metrics.jsonl", [{"kind": "epoch", **info, "best_epoch": self.best_epoch}])
        self.save_checkpoint()
        if epoch + 1 == self.sft["epochs"]:
            self.save_final(info)


class ModelLoop(SftLoop):
    """The loop with the real model copies."""

    def __init__(self, cfg, records, samples, val_samples, val_tasks, prompt, policies):
        super().__init__(cfg, records, samples)
        import torch

        self.val_samples, self.val_tasks, self.prompt, self.policies = val_samples, val_tasks, prompt, policies
        self.main = policies[-1]
        self.devices = [p.device for p in policies]
        sft = self.sft
        _, total, warmup = schedule_steps(len(samples), sft)
        self.optimizer = torch.optim.AdamW(self.main.parameters(), lr=sft["learning_rate"],
                                           weight_decay=sft["weight_decay"])
        self.scheduler = torch.optim.lr_scheduler.LambdaLR(self.optimizer, lambda s: lr_factor(s, total, warmup))
        self.updater = SftUpdater(policies, sft, self.optimizer, self.scheduler)
        self.updater.sync()
        self.engine = None

    def train_step(self, batch):
        return self.updater.step(batch)

    def eval_loss(self):
        if not self.val_samples:
            return {}
        stats = _on_copies(self.policies, self.val_samples, forward_loss)
        tokens = sum(s["tokens"] for s in stats)
        return {"loss": round(sum(s["loss_sum"] for s in stats) / max(tokens, 1), 6),
                "samples": sum(s["samples"] for s in stats), "tokens": tokens, "oom": sum(s["oom"] for s in stats)}

    def eval_score(self):
        if self.engine is None:
            self.engine = score_engine(self.cfg, self.policies)
        return score_tasks(self.engine, self.policies, self.cfg, self.val_tasks, self.prompt)[0]

    def _write_adapter(self, name: str, info: dict) -> None:
        import shutil

        folder = self.records.output / name
        shutil.rmtree(folder, ignore_errors=True)
        self.main.save_adapter(folder)
        (folder / "epoch.json").write_text(json.dumps(info, indent=2), encoding="utf-8")

    def save_best(self, info):
        self._write_adapter("best", info)

    def save_final(self, info):
        self._write_adapter("final", info)

    def save_checkpoint(self):
        checkpoint.save(self.records.output, self.step, self.main.save_adapter, self.optimizer, self.scheduler,
                        {**self.state(), "config": self.cfg}, self.sft["keep_checkpoints"],
                        {"loss_scale": self.updater.loss_scale, "good_steps": self.updater.good_steps})
        self.saved_step = self.step

    def resume(self, folder: Path) -> dict:
        found = checkpoint.find(folder)
        loaded = checkpoint.load(found, self.optimizer, self.scheduler)
        state = loaded["state"]
        check_resume(state["config"], self.cfg, found)
        self.main.load_adapter_folder(found / "adapter")
        self.updater.sync()
        self.set_state(state)
        self.updater.loss_scale = loaded["extra"].get("loss_scale", self.updater.loss_scale)
        self.updater.good_steps = loaded["extra"].get("good_steps", 0)
        return {"checkpoint": str(found), "step": self.step, "epoch": self.epoch + 1, "position": self.position,
                "pending_validation": self.pending is not None}


def check_resume(saved: dict, cfg: dict, where="the checkpoint") -> None:
    changed = differences(saved, cfg)
    if changed:
        raise ConfigError(f"the config differs from {where} in: {', '.join(changed)}")


# Validation score

def score_engine(cfg: dict, policies: list):
    from src.rl.engines import TransformersEngine

    engine_cfg = {"model": cfg["model"], "rl": {"max_context_tokens": cfg["sft"]["eval_max_context_tokens"],
                                                "temperature": 0.0}}
    return TransformersEngine(engine_cfg, policies)


def score_tasks(engine, policies: list, cfg: dict, tasks: list, prompt) -> tuple[dict, list]:
    """Greedy rollouts of the tasks and the score with the answer check of the evaluation. Return the rollouts too."""
    jobs = [(t, i) for i, t in enumerate(tasks)]
    rollouts = run_rollouts(engine, jobs, prompt, cfg["agent"], "binary", temperature=0.0)
    for p in policies:
        p.free_memory()
    stats = group_stats(rollouts)
    by_category = {}
    for r in rollouts:
        by_category.setdefault(r.task.category, []).append(r.grade in GOOD)
    return {"score": round(sum(r.grade in GOOD for r in rollouts) / max(len(rollouts), 1), 4),
            "tasks": len(rollouts), "score_by_category": {c: round(sum(v) / len(v), 4) for c, v in by_category.items()},
            "context_limit": stats["context_limit"], "engine_errors": stats["engine_errors"],
            "stop_reasons": stats["stop_reasons"], **memory([p.device for p in policies])}, rollouts


def run_score_only(cfg: dict, records: Records, run: dict) -> None:
    """The validation score of model.adapters with the procedure of the SFT validation."""
    sft = cfg["sft"]
    tasks = load_tasks(sft["eval_split"])
    tasks = tasks[: sft["eval_limit"]] if sft["eval_limit"] else tasks
    adapters = cfg["model"]["adapters"]
    start = time.perf_counter()
    policies = build_policies({**cfg, "model": {**cfg["model"], "adapters": adapters[:-1]}})
    for p in policies:
        p.load_adapter_folder(adapters[-1])
    run["load_s"] = round(time.perf_counter() - start, 1)
    records.write_json("run.json", run)
    start = time.perf_counter()
    result, rollouts = score_tasks(score_engine(cfg, policies), policies, cfg, tasks,
                                   load_prompt("system", cfg["agent"]["prompt"]))
    result.update(kind="eval_score", split=sft["eval_split"], adapters=adapters,
                  time_s=round(time.perf_counter() - start, 1))
    records.write_json("metrics.json", result)
    records.append("results.jsonl", [r.row() for r in rollouts])
    print("eval_score", json.dumps(result), flush=True)


# Setup

def load_tokenizer(model: dict):
    from transformers import AutoTokenizer

    local = Path(model["path"]).is_dir()
    return AutoTokenizer.from_pretrained(model["path"], **({"local_files_only": True} if local
                                                            else {"revision": model["revision"]}))


def build_policies(cfg: dict) -> list:
    """One model copy on each GPU (or `sft.copies` copies). The last copy has the optimizer."""
    from src.rl.policy import Policy

    devices = [f"cuda:{i}" for i in range(gpu_count())] or ["cpu"]
    copies = cfg["sft"]["copies"] or len(devices)
    if copies > len(devices):
        raise ConfigError(f"sft.copies is {copies}, but the machine has {len(devices)} devices")
    devices = devices[:copies]
    settings = policy_settings(cfg["sft"])
    main = Policy(cfg["model"], settings, devices[-1], train=True)
    shared = main.tables() if main.offload else None
    return [Policy(cfg["model"], settings, d, train=True, shared_tables=shared) for d in devices[:-1]] + [main]


def start_loop(cfg, records, run, samples, val_samples, val_tasks, prompt, resume):
    """Load the copies, do the memory check and make the loop. A test replaces this function."""
    sft = cfg["sft"]
    start = time.perf_counter()
    policies = build_policies(cfg)
    run["load_s"] = round(time.perf_counter() - start, 1)
    run["copies"] = [p.device for p in policies]
    run["trainable_params"] = sum(p.numel() for p in policies[-1].parameters())
    records.write_json("run.json", run)
    if sft["memory_check"]:
        run["memory_check"] = [memory_check(p, sft["max_sample_tokens"], "sft.max_sample_tokens") for p in policies]
        records.write_json("run.json", run)
        print("memory check", run["memory_check"], flush=True)
    loop = ModelLoop(cfg, records, samples, val_samples, val_tasks, prompt, policies)
    # The Kaggle limit counts from the start of the job, so the deadline also counts from it.
    loop.started = run["start_time"]
    if resume:
        run["resumed_from"] = loop.resume(Path(resume))
        records.write_json("run.json", run)
        print("resume", run["resumed_from"], flush=True)
    return loop


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("config")
    parser.add_argument("--output", required=True)
    parser.add_argument("--resume", help="a checkpoint folder or the output folder of an earlier job")
    parser.add_argument("--score-only", action="store_true", help="only the validation score of model.adapters")
    args = parser.parse_args(argv)
    records = Records(Path(args.output))
    records.set_status(status="running", step=0)
    loop = None
    try:
        cfg = load(args.config, args.score_only)
        sft, model = cfg["sft"], cfg["model"]
        run = {"config": cfg, "git_commit": git_commit(), **versions(), "resume": args.resume,
               "start": datetime.now(UTC).isoformat(timespec="seconds")}
        run["start_time"] = time.time()
        records.write_json("run.json", run)
        if args.score_only:
            run_score_only(cfg, records, run)
            records.set_status(status="complete", step=0)
            return 0
        prompt = load_prompt("system", cfg["agent"]["prompt"])
        tasks, val_tasks = load_tasks(sft["split"]), load_tasks(sft["eval_split"])
        if not tasks:
            raise ConfigError(f"the split {sft['split']} has no tasks")
        check_ignore(sft["ignore_tasks"], tasks, val_tasks)
        tasks = tasks[: sft["limit"]] if sft["limit"] else tasks
        val_tasks = val_tasks[: sft["eval_limit"]] if sft["eval_limit"] else val_tasks
        start = time.perf_counter()
        tokenizer = load_tokenizer(model)
        ignore = set(sft["ignore_tasks"])
        samples = make_samples(tasks, model["family"], tokenizer, prompt, cfg["agent"], ignore)
        val_samples = make_samples(val_tasks, model["family"], tokenizer, prompt, cfg["agent"], ignore)
        per_epoch, total, warmup = schedule_steps(len(samples), sft)
        run["samples"] = {"train": sample_stats(tasks, samples), "validation": sample_stats(val_tasks, val_samples),
                          "ignored_tasks": sorted(ignore & {t.id for t in tasks + val_tasks}),
                          "steps_per_epoch": per_epoch, "steps": total, "warmup_steps": warmup,
                          "time_s": round(time.perf_counter() - start, 1)}
        records.write_json("run.json", run)
        print("samples", json.dumps(run["samples"]), flush=True)
        if not samples:
            raise ConfigError("no train samples: check sft.limit and sft.ignore_tasks")
        length_check(samples + val_samples, sft["max_sample_tokens"])
        loop = start_loop(cfg, records, run, samples, val_samples, val_tasks, prompt, args.resume)
        status = loop.run()
        records.set_status(status=status, step=loop.step, epoch=loop.epoch,
                           best_epoch=loop.best_epoch, best_score=loop.best_score, best_loss=loop.best_loss,
                           elapsed_h=round((time.time() - loop.started) / 3600, 3))
    except Exception as e:  # noqa: BLE001  Kaggle deletes the output of a failed kernel, so the run never fails.
        error = traceback.format_exc(limit=6)
        print(error, file=sys.stderr, flush=True)
        step = loop.step if loop else 0
        records.set_status(status="error", step=step, error=f"{type(e).__name__}: {e}"[:4000], traceback=error[-4000:])
        if loop is not None and loop.step > 0 and loop.step != loop.saved_step:
            try:
                loop.save_checkpoint()
                records.set_status(checkpoint=loop.step)
            except Exception:  # noqa: BLE001
                print(traceback.format_exc(limit=3), file=sys.stderr, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
