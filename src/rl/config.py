"""Config of an RL run: the sections model, agent, engine and rl, with the defaults of idm-pro-047."""

import copy
import hashlib
import json
from pathlib import Path

import yaml

from src.models import check_config

# The tasks whose full sample is longer than the limit of at least one model (design Decision 3). The source is a
# measurement on 2026-12-03 with the tokenizers of the pinned weights, after the change of return_fields:
# Qwen3.5 and Gemma 4 E4B at 8192 tokens, Bielik 1.5B at 8192 tokens, Bielik 4.5B at 7168 tokens.
IGNORE_TASKS = [
    "train-0004", "train-0031", "train-0068", "train-0071", "train-0188", "train-0189", "train-0191", "train-0231",
    "train-0311", "train-0348", "train-0391", "train-0428", "train-0431", "train-0466", "train-0468", "train-0508",
    "train-0511", "train-0586", "train-0590", "train-0591", "train-0628", "train-0631", "train-0669", "train-0671",
    "train-0724", "train-0748", "train-0788", "train-0789", "train-0791", "train-0831", "train-0868", "train-0871",
    "train-0885", "train-0924", "train-0948", "train-0950", "train-0951", "train-0964",
    "validation-028", "validation-044", "validation-071", "validation-108",
]
MODEL_DEFAULTS = {"backend": "transformers", "family": None, "path": None, "adapters": [], "revision": None,
                  "thinking": False, "dtype": "float16", "max_new_tokens": 1024}
AGENT_DEFAULTS = {"prompt": "v3", "max_steps": 25, "loop_limit": 3, "error_limit": 5}
# None means "the value for the family or the engine" (see resolve()).
ENGINE_DEFAULTS = {"name": None, "overlap": None, "concurrency": 64, "port": 8000, "gpu_memory": 0.85,
                   "max_seqs": 64, "batched_tokens": None, "patch": None, "start_minutes": 30,
                   "merged_dir": "/kaggle/temp/merged"}
RL_DEFAULTS = {
    "mode": "train", "split": "train", "eval_split": "validation", "steps": 200, "epochs": 1,
    "tasks_per_step": 8, "group": 8, "tasks": 16, "seed": 0,
    "learning_rate": 1e-5, "warmup_steps": 0, "weight_decay": 0.0, "max_grad_norm": 1.0,
    "lora_rank": 16, "lora_alpha": 32, "lora_dropout": 0.0,
    "loss_type": "dapo", "clip_low": 0.2, "clip_high": 0.28, "reward": "binary", "temperature": 1.0,
    "max_sample_tokens": 8192, "max_context_tokens": None, "max_oom_per_step": 2, "logprob_chunk": 256,
    "save_every": 25, "keep_checkpoints": 2, "eval_every": 25, "eval_tasks": 40, "deadline_hours": 10.0,
    "memory_check": True, "loss_scale": 1024.0,
    # idm-pro-049: RL skips the long train tasks of SFT, the reward checks query answers strictly, and the
    # validation has its own context limit. None for eval_tasks means all tasks of the split.
    "ignore_tasks": IGNORE_TASKS, "strict_answers": False, "eval_max_context_tokens": None, "eval_at_start": False,
    "skip_solved": False,
}
SECTIONS = {"model": MODEL_DEFAULTS, "agent": AGENT_DEFAULTS, "engine": ENGINE_DEFAULTS, "rl": RL_DEFAULTS}
# These keys can change between the jobs of one run.
# rl.skip_solved changes nothing in the first epoch, so a run can switch it on before its second epoch.
# The checkpoint keys change only the saves, not the training.
RUN_LENGTH_KEYS = ("rl.steps", "rl.deadline_hours", "rl.epochs", "rl.skip_solved", "rl.save_every",
                   "rl.keep_checkpoints")
ENGINES = ("vllm", "transformers")


class ConfigError(ValueError):
    """The config is not valid. The message names the key."""


def resolve(raw: dict) -> dict:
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
    model, engine, rl = cfg["model"], cfg["engine"], cfg["rl"]
    if not model["family"] or not model["path"]:
        raise ConfigError("the config must give model.family and model.path")
    if model["backend"] != "transformers":
        raise ConfigError("an RL run needs model.backend: transformers")
    check_config({k: v for k, v in model.items() if k != "adapters"})
    engine["name"] = engine["name"] or ("transformers" if model["family"] == "gemma4" else "vllm")
    if engine["name"] not in ENGINES:
        raise ConfigError(f"unknown engine.name '{engine['name']}' (use {', '.join(ENGINES)})")
    if engine["overlap"] is None:
        engine["overlap"] = engine["name"] == "vllm"
    if engine["overlap"] and engine["name"] != "vllm":
        raise ConfigError("engine.overlap needs the engine vllm")
    if engine["patch"] is None:
        engine["patch"] = model["family"] == "gemma4"
    if rl["max_context_tokens"] is None:
        rl["max_context_tokens"] = rl["max_sample_tokens"]
    if rl["eval_max_context_tokens"] is None:
        rl["eval_max_context_tokens"] = rl["max_context_tokens"]
    rl["ignore_tasks"] = list(rl["ignore_tasks"] or [])
    for key, allowed in (("mode", ("train", "measure")), ("reward", ("binary", "partial")), ("loss_type", ("dapo",))):
        if rl[key] not in allowed:
            raise ConfigError(f"rl.{key} must be one of {', '.join(allowed)}, not '{rl[key]}'")
    if rl["mode"] == "train" and "test" in (rl["split"], rl["eval_split"]):
        raise ConfigError("the split test is allowed only in rl.mode: measure")
    if rl["group"] < 2:
        raise ConfigError("rl.group must be 2 or more")
    return cfg


def load(path: str | Path) -> dict:
    return resolve(yaml.safe_load(Path(path).read_text(encoding="utf-8")))


def _flat(cfg: dict) -> dict:
    return {f"{s}.{k}": v for s, section in cfg.items() for k, v in section.items()}


def config_hash(cfg: dict) -> str:
    kept = {k: v for k, v in _flat(cfg).items() if k not in RUN_LENGTH_KEYS}
    return hashlib.sha256(json.dumps(kept, sort_keys=True, default=str).encode()).hexdigest()[:16]


def differences(a: dict, b: dict) -> list[str]:
    """The keys with another value, without the keys of the run length."""
    fa, fb = _flat(a), _flat(b)
    return sorted(k for k in set(fa) | set(fb) if k not in RUN_LENGTH_KEYS and fa.get(k) != fb.get(k))
