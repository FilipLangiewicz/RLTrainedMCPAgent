"""Make data/results/rl/results_rl.csv and its figures: the score of each model before SFT, after SFT and after RL.

The script reads the grade of each task from `results.jsonl` of the three test runs of each model. The baseline run
and the SFT run come from `src.sft_comparison`, so both comparisons use the same runs. The script checks that the
runs have the same 200 test tasks, and it computes a paired test (McNemar, exact, two-sided) of RL against SFT.
The validation scores during RL, the steps and the GPU hours come from the records of the RL jobs.

Usage: python -m src.rl_comparison
"""

import csv
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.sft_comparison import (
    AFTER,
    BEFORE,
    CATEGORIES,
    PASS,
    RUNS,
    TEXT,
    TYPES,
    mcnemar,
    read_results,
    share,
    short,
    style,
)
from src.sft_comparison import MODELS as SFT_MODELS

RL = Path("data/results/rl")
OUTPUT = RL / "results_rl.csv"
FIGURES = RL / "figures"
# The third slot of the categorical palette (aqua). The three slots pass the CVD checks together.
RL_COLOR = "#00b894"
# Epoch 1 has 121 steps: 962 train tasks, 8 tasks in each step.
EPOCH_STEPS = 121

# For each model: the RL variant, the evaluation job of RL (folder, test codename, validation codename) and the
# adapter of the evaluation. Then the RL jobs (folder, codename) in their order. Each job continues the job before it.
# An evaluation job of None marks a run that is not complete. Variants that the team did not select are not here.
RL_RUNS = {
    "Bielik 1.5B": ("v1a", ("2026-12-09_213_rl-bielik-1-5b-v1", "rl-bielik-1-5b-v1-test", "rl-bielik-1-5b-v1-val"),
                    "best", [("2026-12-08_165_rl-bielik-1-5b-v1a", "rl-bielik-1-5b-v1a"),
                             ("2026-12-09_181_rl-bielik-1-5b-v1a-r1", "rl-bielik-1-5b-v1a-r1"),
                             ("2026-12-09_195_rl-bielik-1-5b-v1a-r2", "rl-bielik-1-5b-v1a-r2"),
                             ("2026-12-09_211_rl-bielik-1-5b-v1a-r3", "rl-bielik-1-5b-v1a-r3")]),
    # The validation score of `best/` is the score at step 0, so the evaluation uses `final/`.
    "Bielik 4.5B": ("v1a", ("2026-12-09_243_rl-bielik-4-5b-v1", "rl-bielik-4-5b-v1-test", "rl-bielik-4-5b-v1-val"),
                    "final", [("2026-12-08_163_rl-bielik-4-5b-v1a", "rl-bielik-4-5b-v1a"),
                              ("2026-12-09_173_rl-bielik-4-5b-v1a-r1", "rl-bielik-4-5b-v1a-r1"),
                              ("2026-12-09_215_rl-bielik-4-5b-v1a-r2c", "rl-bielik-4-5b-v1a-r2c"),
                              ("2026-12-09_235_rl-bielik-4-5b-v1a-r3", "rl-bielik-4-5b-v1a-r3")]),
    "Qwen3.5-2B": ("v1a", ("2026-12-09_245_rl-qwen3-5-2b-v1a", "rl-qwen3-5-2b-v1a-test", "rl-qwen3-5-2b-v1a-val"),
                   "best", [("2026-12-08_157_rl-qwen3-5-2b-v1a", "rl-qwen3-5-2b-v1a"),
                            ("2026-12-09_175_rl-qwen3-5-2b-v1a-r1", "rl-qwen3-5-2b-v1a-r1"),
                            ("2026-12-09_209_rl-qwen3-5-2b-v1a-r2b", "rl-qwen3-5-2b-v1a-r2b"),
                            ("2026-12-09_229_rl-qwen3-5-2b-v1a-r3", "rl-qwen3-5-2b-v1a-r3")]),
    "Qwen3.5-4B": ("v1a", ("2026-12-11_265_rl-qwen3-5-4b-v1a", "rl-qwen3-5-4b-v1a-test", "rl-qwen3-5-4b-v1a-val"),
                   "best", [("2026-12-08_155_rl-qwen3-5-4b-v1a", "rl-qwen3-5-4b-v1a"),
                            ("2026-12-09_187_rl-qwen3-5-4b-v1a-r1", "rl-qwen3-5-4b-v1a-r1"),
                            ("2026-12-09_201_rl-qwen3-5-4b-v1a-r2", "rl-qwen3-5-4b-v1a-r2"),
                            ("2026-12-09_231_rl-qwen3-5-4b-v1a-r3", "rl-qwen3-5-4b-v1a-r3"),
                            ("2026-12-10_249_rl-qwen3-5-4b-v1a-r4", "rl-qwen3-5-4b-v1a-r4"),
                            ("2026-12-10_257_rl-qwen3-5-4b-v1a-r5", "rl-qwen3-5-4b-v1a-r5"),
                            ("2026-12-11_263_rl-qwen3-5-4b-v1a-r6", "rl-qwen3-5-4b-v1a-r6")]),
    # The vLLM engine (variant v1b) replaced the transformers engine of v1a after one hour.
    "Gemma 4 E2B": ("v1b", ("2026-12-09_241_rl-gemma-4-e2b-v1b", "rl-gemma-4-e2b-v1b-test", "rl-gemma-4-e2b-v1b-val"),
                    "best", [("2026-12-08_167_rl-gemma-4-e2b-v1b", "rl-gemma-4-e2b-v1b"),
                             ("2026-12-09_179_rl-gemma-4-e2b-v1b-r1", "rl-gemma-4-e2b-v1b-r1"),
                             ("2026-12-09_197_rl-gemma-4-e2b-v1b-r2", "rl-gemma-4-e2b-v1b-r2"),
                             ("2026-12-09_219_rl-gemma-4-e2b-v1b-r3", "rl-gemma-4-e2b-v1b-r3")]),
    # Job 171 stopped with a CUDA error and lost its steps. Its record has no time, so the GPU hours are too low.
    # The team stopped this run after epoch 1 (STOPPED_AFTER_EPOCH_1). The evaluation takes `best/` (step 25) from
    # job 267. The later jobs have no higher validation score, so their `best/` is the same adapter.
    "Gemma 4 E4B": ("v1a", ("2026-12-12_275_rl-gemma-4-e4b-v1a", "rl-gemma-4-e4b-v1a-test", "rl-gemma-4-e4b-v1a-val"),
                    "best", [("2026-12-08_159_rl-gemma-4-e4b-v1a", "rl-gemma-4-e4b-v1a"),
                                          ("2026-12-09_171_rl-gemma-4-e4b-v1a-r1", "rl-gemma-4-e4b-v1a-r1"),
                                          ("2026-12-09_189_rl-gemma-4-e4b-v1a-r2", "rl-gemma-4-e4b-v1a-r2"),
                                          ("2026-12-09_223_rl-gemma-4-e4b-v1a-r3", "rl-gemma-4-e4b-v1a-r3"),
                                          ("2026-12-09_233_rl-gemma-4-e4b-v1a-r4", "rl-gemma-4-e4b-v1a-r4"),
                                          ("2026-12-10_247_rl-gemma-4-e4b-v1a-r5", "rl-gemma-4-e4b-v1a-r5"),
                                          ("2026-12-10_255_rl-gemma-4-e4b-v1a-r6", "rl-gemma-4-e4b-v1a-r6"),
                                          ("2026-12-11_261_rl-gemma-4-e4b-v1a-r7", "rl-gemma-4-e4b-v1a-r7"),
                                          ("2026-12-11_267_rl-gemma-4-e4b-v1a-r8", "rl-gemma-4-e4b-v1a-r8"),
                                          ("2026-12-11_271_rl-gemma-4-e4b-v1a-r9", "rl-gemma-4-e4b-v1a-r9"),
                                          ("2026-12-12_277_rl-gemma-4-e4b-v1a-r10", "rl-gemma-4-e4b-v1a-r10")]),
}
# The runs that the team stopped after epoch 1, because the validation score did not go up.
STOPPED_AFTER_EPOCH_1 = {"Gemma 4 E4B"}
TRAIN_TASKS = 962
STAGES = [("before", "Before SFT", BEFORE), ("sft", "After SFT", AFTER), ("rl", "After RL", RL_COLOR)]
# The digests of the tool calls of the SFT test run and of the RL test run (jobs 112, 140, 142, 144, 152, 251, 269,
# 279).
DIGESTS = {
    "Bielik 1.5B": ("2026-12-03_112_calls-digest-sft/output/calls-digest/calls-sft-bielik-1-5b-v1-test.jsonl",
                    "2026-12-10_251_calls-digest-f/output/calls-digest/calls-rl-bielik-1-5b-v1-test.jsonl"),
    "Bielik 4.5B": ("2026-12-05_140_calls-digest-a/output/calls-digest/calls-sft-bielik-4-5b-v1-test.jsonl",
                    "2026-12-10_251_calls-digest-f/output/calls-digest/calls-rl-bielik-4-5b-v1-test.jsonl"),
    "Qwen3.5-2B": ("2026-12-05_144_calls-digest-c/output/calls-digest/calls-sft-qwen3-5-2b-v1-fix-test.jsonl",
                   "2026-12-10_251_calls-digest-f/output/calls-digest/calls-rl-qwen3-5-2b-v1a-test.jsonl"),
    "Qwen3.5-4B": ("2026-12-05_152_calls-digest-d/output/calls-digest/calls-sft-qwen3-5-4b-v1-e1-test.jsonl",
                   "2026-12-11_269_calls-digest-g/output/calls-digest/calls-rl-qwen3-5-4b-v1a-test.jsonl"),
    "Gemma 4 E2B": ("2026-12-05_140_calls-digest-a/output/calls-digest/calls-sft-gemma-4-e2b-v1-test.jsonl",
                    "2026-12-10_251_calls-digest-f/output/calls-digest/calls-rl-gemma-4-e2b-v1b-test.jsonl"),
    "Gemma 4 E4B": ("2026-12-05_142_calls-digest-b/output/calls-digest/calls-sft-gemma-4-e4b-v1-test.jsonl",
                    "2026-12-12_279_calls-digest-h/output/calls-digest/calls-rl-gemma-4-e4b-v1a-test.jsonl"),
}
TASKS = Path("data/tasks/test/queries.json")
ISSUE_KEY = re.compile(r"\b[A-Z][A-Z0-9]*-\d+\b")


def error_counts(results: dict[str, dict], digest: str) -> dict:
    """The counts of the table "Errors" of the SFT comparison, with one rule for all runs.

    A digest cuts each tool result after 1500 characters, so the rule looks for text, not for valid JSON.
    """
    keys = {t["id"]: bool(ISSUE_KEY.search(t["instruction"])) for t in json.loads(TASKS.read_text(encoding="utf-8"))}
    calls = {}
    for line in (RUNS / digest).read_text(encoding="utf-8").splitlines():
        t = json.loads(line)
        calls[t["task_id"]] = [c for c in t["calls"] if c["name"].endswith("search")]
    if set(calls) != set(results) or len(keys) != len(results):
        raise ValueError(f"{digest}: the digest does not have the tasks of the run")
    failed = [i for i, r in results.items() if not keys[i] and r["grade"] not in PASS]
    empty = [i for i in failed if calls[i] and all('"issues": []' in c["result"] for c in calls[i])]
    found = [i for i in failed if i not in empty and any('"key"' in c["result"] for c in calls[i])]
    return {"key_correct": sum(keys[i] and r["grade"] in PASS for i, r in results.items()),
            "no_key_correct": sum(not keys[i] and r["grade"] in PASS for i, r in results.items()),
            "all_searches_empty": len(empty), "issue_found_wrong": len(found),
            "loop_stops": sum(r["stop_reason"] in ("loop_same", "loop_errors") for r in results.values())}


def read_training(jobs: list[tuple[str, str]]) -> dict:
    """The validation scores during RL, the last step, the status and the GPU hours of the RL jobs."""
    validation, hours, status, step, job_steps, steps, times = {}, 0.0, None, 0, {}, {}, []
    for folder, codename in jobs:
        out = RUNS / folder / "output" / codename
        record = json.loads((out / "status.json").read_text(encoding="utf-8"))
        hours += record.get("elapsed_h") or 0.0
        status, step = record["status"], record["step"]
        job_steps[codename] = step
        for line in (out / "metrics.jsonl").read_text(encoding="utf-8").splitlines():
            m = json.loads(line)
            if m.get("kind") == "validation":
                validation[m["step"]] = m["score"]
                times.append(m["time_s"])
            elif m.get("kind") == "step":
                steps[m["step"]] = m
    # The run keeps `best/` only for a higher score, so the first step with the highest score is the best step.
    best = max(sorted(validation), key=lambda s: validation[s])
    return {"validation": validation, "gpu_hours": round(hours, 1), "status": status, "steps": step,
            "best_step": best, "best_score": validation[best], "job_steps": job_steps, "step_records": steps,
            "validation_h": sum(times) / len(times) / 3600}


def estimate_all_epochs(training: dict, epochs: int = 3, tasks_per_step: int = 8) -> tuple[float, int]:
    """The estimated GPU hours and steps of a run that stopped after epoch 1, if it did all epochs.

    Epoch 2 has the tasks that are not solved at its start. Epoch 3 gets the share of these tasks that epoch 2 did not
    solve up to now. Each new step takes the mean time of the epoch 2 steps, and each 25 steps add one validation.
    """
    records = training["step_records"]
    first = min(s for s, m in records.items() if m["epoch"] == 0 and s + 1 in records and records[s + 1]["epoch"] == 1)
    # The order of epoch 2 comes before the last step of epoch 1, so it skips the tasks that were solved before it.
    open_tasks = TRAIN_TASKS - records[first - 1]["solved_tasks"]
    later = [m for s, m in records.items() if s > first]
    done_tasks = sum(m["tasks"] for m in later) + tasks_per_step - (TRAIN_TASKS - (first - 1) * tasks_per_step)
    solved_share = (records[max(records)]["solved_tasks"] - records[first - 1]["solved_tasks"]) / done_tasks
    left = open_tasks - done_tasks + round(open_tasks * (1 - solved_share)) * (epochs - 2)
    left_steps = -(-left // tasks_per_step)
    step_h = sum(m["generate_s"] + m["update_s"] for m in later) / len(later) / 3600
    hours = training["gpu_hours"] + left_steps * step_h + (left_steps // 25 + 1) * training["validation_h"]
    return round(hours), training["steps"] + left_steps


def add_scores(row: dict, label: str, runs: dict) -> None:
    rows = list(runs.values())
    row[f"{label}_all"] = share(rows)
    for t in TYPES:
        row[f"{label}_{t}"] = share([r for r in rows if r["difficulty"] == t])
    for c in CATEGORIES:
        row[f"{label}_cat_{c}"] = share([r for r in rows if r["category"] == c])
    row[f"{label}_loop_same_tasks"] = sum(r["stop_reason"] == "loop_same" for r in rows)
    row[f"{label}_no_call_tasks"] = sum(r["tool_calls"] == 0 for r in rows)
    row[f"{label}_task_time_s"] = round(sum(r["time_s"] for r in rows))


def build_row(name, baseline, sft, epoch, sft_val) -> dict:
    variant, evaluation, adapter, jobs = RL_RUNS[name]
    before, after_sft = read_results(*baseline), read_results(*sft)
    training = read_training(jobs)
    row = {"model": name, "rl_variant": variant, "rl_complete": evaluation is not None,
           "sft_codename": sft[1], "rl_codename": evaluation[1] if evaluation else "",
           "rl_adapter": adapter if evaluation else "", "rl_steps": training["steps"],
           "rl_adapter_step": "", "rl_gpu_hours": training["gpu_hours"], "sft_validation": sft_val,
           "rl_validation": ""}
    add_scores(row, "before", before)
    add_scores(row, "sft", after_sft)
    row.update({f"sft_{k}": v for k, v in error_counts(after_sft, DIGESTS[name][0]).items()})
    if evaluation is None:
        return row
    after_rl = read_results(evaluation[0], evaluation[1])
    if not set(before) == set(after_sft) == set(after_rl):
        raise ValueError(f"{name}: the three runs do not have the same tasks")
    if training["status"] != "complete":
        raise ValueError(f"{name}: the last RL job has the status {training['status']}")
    val = json.loads((RUNS / evaluation[0] / "output" / evaluation[2] / "metrics.json").read_text(encoding="utf-8"))
    used = [a for a in val["adapters"] if "/rl-" in a]
    # An earlier job has the same `best/` as the last job if the best step is not after the end of that job.
    sources = [c for c, last in training["job_steps"].items()
               if c == jobs[-1][1] or (adapter == "best" and last >= training["best_step"])]
    if len(used) != 1 or not any(used[0].endswith(f"{c}/{adapter}") for c in sources):
        raise ValueError(f"{name}: the evaluation does not use {jobs[-1][1]}/{adapter}: {val['adapters']}")
    row["rl_adapter_step"] = training["best_step"] if adapter == "best" else training["steps"]
    row["rl_validation"] = round(val["score"], 4)
    row["rl_stopped_after_epoch_1"] = name in STOPPED_AFTER_EPOCH_1
    if name in STOPPED_AFTER_EPOCH_1:
        row["rl_gpu_hours_all_epochs_estimate"], row["rl_steps_all_epochs_estimate"] = estimate_all_epochs(training)
    add_scores(row, "rl", after_rl)
    gain = sum(after_rl[i]["grade"] in PASS and after_sft[i]["grade"] not in PASS for i in after_rl)
    loss = sum(after_sft[i]["grade"] in PASS and after_rl[i]["grade"] not in PASS for i in after_rl)
    row.update(solved_only_rl=gain, solved_only_sft=loss, mcnemar_p=f"{mcnemar(gain, loss):.1e}")
    for t in TYPES:
        row[f"solved_only_rl_{t}"] = sum(after_rl[i]["grade"] in PASS and after_sft[i]["grade"] not in PASS
                                         for i in after_rl if after_rl[i]["difficulty"] == t)
        row[f"solved_only_sft_{t}"] = sum(after_sft[i]["grade"] in PASS and after_rl[i]["grade"] not in PASS
                                          for i in after_rl if after_rl[i]["difficulty"] == t)
    row.update({f"rl_{k}": v for k, v in error_counts(after_rl, DIGESTS[name][1]).items()})
    return row


def training_curves() -> dict[str, dict]:
    return {name: read_training(jobs)["validation"] for name, (_, _, _, jobs) in RL_RUNS.items()}


# Figures

def save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / name, dpi=150, bbox_inches="tight")
    plt.close(fig)


def stage_bars(ax, labels, values, label_last=True, digits=3, size=8):
    """Three bars for each model: before SFT, after SFT and after RL. If the RL value is None, the model has no RL bar."""
    x = np.arange(len(labels))
    width = 0.27
    for k, (key, label, color) in enumerate(STAGES):
        offset = (k - 1) * (width + 0.02)
        heights = [v[k] if v[k] is not None else 0.0 for v in values]
        bars = ax.bar(x + offset, heights, width, color=color, label=label)
        for bar, v in zip(bars, values):
            if v[k] is None:
                ax.text(bar.get_x() + bar.get_width() / 2, 0.02, "in\nprogress", ha="center", va="bottom",
                        fontsize=size - 2, color=TEXT)
            elif label_last and key != "before":
                ax.text(bar.get_x() + bar.get_width() / 2, v[k] + 0.015, f"{v[k]:.{digits}f}", ha="center",
                        va="bottom", fontsize=size - 1, color=TEXT, rotation=90 if digits == 2 else 0)
    ax.set_xticks(x, labels)
    ax.set_ylim(0, 1.12)
    style(ax)


def values(rows, field):
    return [(r[f"before_{field}"], r[f"sft_{field}"], r.get(f"rl_{field}")) for r in rows]


def plot_overall(rows):
    fig, ax = plt.subplots(figsize=(11, 4.8))
    stage_bars(ax, [r["model"] for r in rows], values(rows, "all"))
    ax.set_ylabel("Score on the 200 test tasks", color=TEXT)
    ax.set_title("Score before SFT, after SFT and after RL, same test set", color=TEXT, loc="left")
    ax.legend(frameon=False, loc="upper left", ncol=3)
    save(fig, "1-before-after.png")


def plot_types(rows):
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6), sharey=True)
    for ax, t in zip(axes, TYPES):
        stage_bars(ax, [short(r["model"]) for r in rows], values(rows, t), digits=2, size=8)
        ax.set_title(t, color=TEXT, loc="left")
        ax.tick_params(axis="x", labelsize=8)
    axes[0].set_ylabel("Score", color=TEXT)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.06))
    fig.suptitle("Score by task type before SFT, after SFT and after RL, on the 200 test tasks", color=TEXT,
                 x=0.125, y=1.15, ha="left", fontsize=12)
    save(fig, "2-types-before-after.png")


def plot_categories(rows):
    done = [r for r in rows if r["rl_complete"]]
    data = np.array([[r[f"rl_cat_{c}"] for c in CATEGORIES] for r in done])
    change = np.array([[r[f"rl_cat_{c}"] - r[f"sft_cat_{c}"] for c in CATEGORIES] for r in done])
    fig, ax = plt.subplots(figsize=(9, 0.55 * len(done) + 1.2))
    image = ax.imshow(data, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(CATEGORIES)), CATEGORIES)
    ax.set_yticks(range(len(done)), [r["model"] for r in done])
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            ax.text(j, i, f"{data[i, j]:.2f}\n({change[i, j]:+.2f})", ha="center", va="center", fontsize=7,
                    color="white" if data[i, j] > 0.6 else TEXT)
    ax.set_title("Score by category after RL (change against SFT), on the 200 test tasks", color=TEXT, loc="left")
    fig.colorbar(image, ax=ax, fraction=0.03)
    save(fig, "3-categories-after.png")


def plot_validation(rows):
    done = [r for r in rows if r["rl_complete"]]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    x = np.arange(len(done))
    width = 0.38
    val = ax.bar(x - width / 2 - 0.01, [r["rl_validation"] for r in done], width, color=BEFORE,
                 label="Validation (120 tasks)")
    test = ax.bar(x + width / 2 + 0.01, [r["rl_all"] for r in done], width, color=AFTER, label="Test (200 tasks)")
    for bars in (val, test):
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.015, f"{bar.get_height():.3f}",
                    ha="center", va="bottom", fontsize=8, color=TEXT)
    ax.set_xticks(x, [r["model"] for r in done])
    ax.set_ylim(0, 1.05)
    style(ax)
    ax.set_ylabel("Score after RL", color=TEXT)
    ax.set_title("Validation score and test score after RL", color=TEXT, loc="left")
    ax.legend(frameon=False, loc="upper left")
    save(fig, "4-validation-and-test.png")


def plot_curves(rows, curves):
    fig, axes = plt.subplots(2, 3, figsize=(13, 6.2), sharex=True, sharey=True)
    for ax, r in zip(axes.flat, rows):
        points = sorted(curves[r["model"]].items())
        ax.axvline(EPOCH_STEPS, color="#999999", linewidth=1, linestyle=":")
        ax.plot([p[0] for p in points], [p[1] for p in points], color=RL_COLOR, linewidth=2, marker="o",
                markersize=4)
        if r["rl_complete"]:
            step = r["rl_adapter_step"]
            ax.plot([step], [curves[r["model"]][step]], marker="o", markersize=9, markerfacecolor="none",
                    markeredgecolor=TEXT, linestyle="none")
            ax.text(0.02, 0.04, f"adapter of the test: step {step}", transform=ax.transAxes, fontsize=8, color=TEXT)
            if r["rl_stopped_after_epoch_1"]:
                ax.text(0.98, 0.04, "stopped after epoch 1", transform=ax.transAxes, fontsize=8, color=TEXT,
                        ha="right")
        else:
            ax.text(0.02, 0.04, "in progress", transform=ax.transAxes, fontsize=8, color=TEXT)
        ax.set_title(r["model"], color=TEXT, loc="left", fontsize=10)
        ax.set_xlim(-5, 205)
        ax.set_xticks(range(0, 201, 25))
        ax.set_ylim(0.75, 1.0)
        style(ax)
    axes[0, 0].text(EPOCH_STEPS + 3, 0.985, "end of epoch 1", fontsize=7, color="#666666", va="top")
    for ax in axes[:, 0]:
        ax.set_ylabel("Validation score", color=TEXT)
    for ax in axes[1]:
        ax.set_xlabel("RL step", color=TEXT)
    fig.suptitle("Validation score during RL (120 tasks, every 25 steps)", color=TEXT, x=0.07, ha="left",
                 fontsize=12)
    fig.tight_layout()
    save(fig, "5-validation-during-rl.png")


def main():
    rows = [build_row(*m) for m in SFT_MODELS]
    RL.mkdir(parents=True, exist_ok=True)
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with OUTPUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n", restval="")
        writer.writeheader()
        writer.writerows(rows)
    plot_overall(rows)
    plot_types(rows)
    plot_categories(rows)
    plot_validation(rows)
    plot_curves(rows, training_curves())
    for r in rows:
        print(r["model"], r["before_all"], "->", r["sft_all"], "->", r.get("rl_all", "in progress"),
              "p", r.get("mcnemar_p", "-"))


if __name__ == "__main__":
    main()
