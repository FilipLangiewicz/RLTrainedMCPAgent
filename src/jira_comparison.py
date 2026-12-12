"""Make data/results/real_jira/results_real_jira.csv and its figures: the simulator and real Jira on the same tasks.

The script reads the grade and the time of each task from `results.jsonl`. It reads the test runs on the
simulator and the runs on real Jira. The runs on the simulator are the runs of the SFT and RL comparisons. The script compares
each model before SFT, after SFT and after RL on the 20 tasks of real Jira, with a paired test (McNemar, exact,
two-sided). It skips a model without results of real Jira.

Usage: python -m src.jira_comparison [--sim-ref <git ref>]
"""

import argparse
import csv
import json
import subprocess
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.sft_comparison import (
    BEFORE,
    CATEGORIES,
    PASS,
    RUNS,
    TEXT,
    TYPES,
    mcnemar,
    short,
    style,
)

REAL = Path("data/results/real_jira")
OUTPUT = REAL / "results_real_jira.csv"
OUTPUT_REFERENCE = REAL / "results_real_jira_reference.csv"
FIGURES = REAL / "figures"
STAGES = ("base", "sft", "rl")
STAGE_NAMES = {"base": "Before SFT", "sft": "After SFT", "rl": "After RL"}
JIRA = "#1a9e77"  # The third slot of the categorical palette. The simulator keeps the blue of the SFT figures.

# Display name, the job of real Jira, and the simulator test runs (folder, codename) before SFT, after SFT and after RL.
MODELS = [
    ("Gemma 4 E2B", "2026-12-12_327_jira-gemma-4-e2b-r2", "gemma-4-e2b", (
        ("2026-11-06_20_baseline-gemma-4-e2b-v2", "baseline-gemma-4-e2b-v2"),
        ("2026-12-03_110_sft-eval-a", "sft-gemma-4-e2b-v1-test"),
        ("2026-12-09_241_rl-gemma-4-e2b-v1b", "rl-gemma-4-e2b-v1b-test"))),
    ("Bielik 1.5B", "2026-12-12_329_jira-bielik-1-5b-r3", "bielik-1-5b", (
        ("2026-11-06_22_baseline-bielik-1-5b-v3-v2", "baseline-bielik-1-5b-v3-v2"),
        ("2026-12-03_100_sft-bielik-1-5b-v1-test", "sft-bielik-1-5b-v1-test"),
        ("2026-12-09_213_rl-bielik-1-5b-v1", "rl-bielik-1-5b-v1-test"))),
    ("Qwen3.5-2B", "2026-12-12_325_jira-qwen3-5-2b-r2", "qwen3-5-2b", (
        ("2026-12-05_134_baseline-qwen3-5-2b-v3", "baseline-qwen3-5-2b-v3"),
        ("2026-12-05_138_sft-qwen3-5-2b-v1-fix", "sft-qwen3-5-2b-v1-fix-test"),
        ("2026-12-09_245_rl-qwen3-5-2b-v1a", "rl-qwen3-5-2b-v1a-test"))),
    ("Qwen3.5-4B", "2026-12-12_319_jira-qwen3-5-4b", "qwen3-5-4b", (
        ("2026-12-05_136_baseline-qwen3-5-4b-v4", "baseline-qwen3-5-4b-v4"),
        ("2026-12-05_146_sft-qwen3-5-4b-v1-e1-fix", "sft-qwen3-5-4b-v1-e1-test"),
        ("2026-12-11_265_rl-qwen3-5-4b-v1a", "rl-qwen3-5-4b-v1a-test"))),
    ("Bielik 4.5B", "2026-12-12_321_jira-bielik-4-5b", "bielik-4-5b", (
        ("2026-11-06_23_baseline-bielik-4-5b-v3-v2", "baseline-bielik-4-5b-v3-v2"),
        ("2026-12-05_114_sft-bielik-4-5b-v1-test", "sft-bielik-4-5b-v1-test"),
        ("2026-12-09_243_rl-bielik-4-5b-v1", "rl-bielik-4-5b-v1-test"))),
    ("Gemma 4 E4B", "2026-12-12_337_jira-gemma-4-e4b", "gemma-4-e4b", (
        ("2026-11-06_21_baseline-gemma-4-e4b-v2", "baseline-gemma-4-e4b-v2"),
        ("2026-12-05_116_sft-gemma-4-e4b-v1-test", "sft-gemma-4-e4b-v1-test"),
        ("2026-12-12_275_rl-gemma-4-e4b-v1a", "rl-gemma-4-e4b-v1a-test"))),
]

# The reference models of the baseline (job 35 on the simulator, job 333 on real Jira): display name and codename.
REFERENCE_SIM, REFERENCE_JIRA = "2026-11-07_35_kaggle-reference", "2026-12-12_333_jira-reference"
REFERENCES = [
    ("Haiku 5.5", "claude-haiku-5-5"),
    ("Sonnet 5.5", "claude-sonnet-5-5"),
    ("Opus 5.5", "claude-opus-5-5"),
    ("Gemini 4 Argon", "gemini-4-argon"),
]


def read_results(folder: str, codename: str, ref: str | None = None) -> dict[str, dict] | None:
    """The result lines by task id. With `ref`, a file that is not in the work tree comes from this git ref."""
    path = RUNS / folder / "output" / codename / "results.jsonl"
    if path.exists():
        text = path.read_text(encoding="utf-8")
    elif ref:
        out = subprocess.run(["git", "show", f"{ref}:{path.as_posix()}"], check=False, capture_output=True, text=True)
        if out.returncode != 0:
            return None
        text = out.stdout
    else:
        return None
    return {r["task_id"]: r for r in map(json.loads, (line for line in text.splitlines() if line.strip()))}


def score(rows: list[dict]) -> float:
    return round(sum(r["grade"] in PASS for r in rows) / len(rows), 4) if rows else 0.0


def add_scores(row: dict, label: str, results: list[dict]) -> None:
    row[f"{label}_all"] = score(results)
    for t in TYPES:
        row[f"{label}_{t}"] = score([r for r in results if r["difficulty"] == t])
    for c in CATEGORIES:
        row[f"{label}_cat_{c}"] = score([r for r in results if r["category"] == c])
    row[f"{label}_task_time_s"] = round(sum(r["time_s"] for r in results) / len(results), 1)
    row[f"{label}_loop_stops"] = sum(r["stop_reason"] in ("loop_same", "loop_errors") for r in results)


def build_row(name: str, job: str, slug: str, sim_runs, sim_ref: str | None) -> dict | None:
    row = {"model": name, "jira_job": job}
    found = False
    for stage, (folder, codename) in zip(STAGES, sim_runs):
        jira = read_results(job, f"jira-{slug}-{stage}")
        if not jira:
            continue
        sim = read_results(folder, codename, sim_ref)
        if sim is None:
            raise FileNotFoundError(f"{name} {stage}: no simulator results in {folder}")
        ids = sorted(jira)
        found = True
        row[f"{stage}_tasks"] = len(ids)
        add_scores(row, f"{stage}_sim", [sim[i] for i in ids])
        add_scores(row, f"{stage}_jira", [jira[i] for i in ids])
        env = [jira[i]["env_time_s"] for i in ids if "env_time_s" in jira[i]]
        row[f"{stage}_jira_env_time_s"] = round(sum(env) / len(env), 1) if env else ""
        only_jira = sum(jira[i]["grade"] in PASS and sim[i]["grade"] not in PASS for i in ids)
        only_sim = sum(sim[i]["grade"] in PASS and jira[i]["grade"] not in PASS for i in ids)
        row[f"{stage}_solved_only_jira"], row[f"{stage}_solved_only_sim"] = only_jira, only_sim
        row[f"{stage}_mcnemar_p"] = f"{mcnemar(only_jira, only_sim):.1e}"
    return row if found else None


def build_reference_row(name: str, codename: str) -> dict | None:
    """One reference model on the same tasks: the score, the time, the tokens and the cost on the two systems."""
    jira = read_results(REFERENCE_JIRA, f"jira-{codename}")
    sim = read_results(REFERENCE_SIM, f"baseline-{codename}")
    if not jira or sim is None:
        return None
    ids = sorted(jira)
    row = {"model": name, "tasks": len(ids)}
    for label, results in (("sim", [sim[i] for i in ids]), ("jira", [jira[i] for i in ids])):
        add_scores(row, label, results)
        row[f"{label}_cost_usd"] = round(sum(r.get("cost_usd") or 0.0 for r in results), 4)
        row[f"{label}_input_tokens"] = sum(r.get("input_tokens") or 0 for r in results)
        row[f"{label}_output_tokens"] = sum(r.get("output_tokens") or 0 for r in results)
    env = [jira[i]["env_time_s"] for i in ids if "env_time_s" in jira[i]]
    row["jira_env_time_s"] = round(sum(env) / len(env), 1) if env else ""
    only_jira = sum(jira[i]["grade"] in PASS and sim[i]["grade"] not in PASS for i in ids)
    only_sim = sum(sim[i]["grade"] in PASS and jira[i]["grade"] not in PASS for i in ids)
    row["solved_only_jira"], row["solved_only_sim"] = only_jira, only_sim
    row["mcnemar_p"] = f"{mcnemar(only_jira, only_sim):.1e}"
    return row


def save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / name, dpi=150, bbox_inches="tight")
    plt.close(fig)


def stage_pairs(ax, labels, sim, jira, size=8):
    x = np.arange(len(labels))
    width = 0.38
    ax.bar(x - width / 2 - 0.01, sim, width, color=BEFORE, label="Simulator")
    bars = ax.bar(x + width / 2 + 0.01, jira, width, color=JIRA, label="Real Jira")
    for bar, value in zip(bars, jira):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 0.015, f"{value:.2f}", ha="center", va="bottom",
                fontsize=size, color=TEXT)
    ax.set_xticks(x, labels, fontsize=8)
    ax.set_ylim(0, 1.05)
    style(ax)


def plot_scores(rows):
    fig, axes = plt.subplots(1, 3, figsize=(17, 4.4), sharey=True)
    for ax, stage in zip(axes, STAGES):
        have = [r for r in rows if f"{stage}_tasks" in r]
        stage_pairs(ax, [short(r["model"]) for r in have], [r[f"{stage}_sim_all"] for r in have],
                    [r[f"{stage}_jira_all"] for r in have])
        ax.set_title(STAGE_NAMES[stage], color=TEXT, loc="left")
    axes[0].set_ylabel("Score on the same 20 test tasks", color=TEXT)
    axes[0].legend(frameon=False, loc="upper left")
    fig.suptitle("Score on the simulator and on real Jira, same 20 test tasks", color=TEXT, x=0.07, ha="left")
    save(fig, "1-sim-and-jira.png")


def plot_time(rows):
    have = [r for r in rows if "rl_tasks" in r]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    x = np.arange(len(have))
    width = 0.38
    env = [r["rl_jira_env_time_s"] or 0.0 for r in have]
    ax.bar(x - width / 2 - 0.01, [r["rl_sim_task_time_s"] for r in have], width, color=BEFORE, label="Simulator")
    ax.bar(x + width / 2 + 0.01, [r["rl_jira_task_time_s"] for r in have], width, color=JIRA, label="Real Jira: agent")
    ax.bar(x + width / 2 + 0.01, env, width, bottom=[r["rl_jira_task_time_s"] for r in have], color="#9fd8c7",
           label="Real Jira: reset and snapshots")
    ax.set_xticks(x, [short(r["model"]) for r in have])
    top = max([r["rl_sim_task_time_s"] for r in have] + [r["rl_jira_task_time_s"] + e for r, e in zip(have, env)])
    ax.set_ylim(0, top * 1.35)  # Space for the legend above the bars.
    ax.set_ylabel("Mean time of a task (s)", color=TEXT)
    ax.set_title("Time of a task after RL, same 20 test tasks", color=TEXT, loc="left")
    ax.legend(frameon=False, loc="upper left", ncol=3)
    style(ax)
    save(fig, "2-time-after-rl.png")


def plot_local_and_reference(rows, references):
    """The score and the time of each model on real Jira: the local models after RL and the reference models."""
    names = [short(r["model"]) for r in rows if "rl_tasks" in r] + [short(r["model"]) for r in references]
    scores = [r["rl_jira_all"] for r in rows if "rl_tasks" in r] + [r["jira_all"] for r in references]
    times = [r["rl_jira_task_time_s"] for r in rows if "rl_tasks" in r] + [r["jira_task_time_s"] for r in references]
    local = sum("rl_tasks" in r for r in rows)
    colors = [JIRA] * local + ["#7f63b8"] * len(references)
    fig, (left, right) = plt.subplots(1, 2, figsize=(18, 4.4))
    x = np.arange(len(names))
    for ax, values, title, label in ((left, scores, "Score on real Jira", "{:.2f}"),
                                     (right, times, "Mean time of a task on real Jira (s)", "{:.0f}")):
        bars = ax.bar(x, values, 0.7, color=colors)
        for bar, value in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, value, label.format(value), ha="center", va="bottom", fontsize=8,
                    color=TEXT)
        ax.set_xticks(x, names, fontsize=8)
        ax.set_title(title, color=TEXT, loc="left")
        style(ax)
    left.set_ylim(0, 1.1)
    right.set_ylim(0, max(times) * 1.15)
    handles = [plt.Rectangle((0, 0), 1, 1, color=JIRA), plt.Rectangle((0, 0), 1, 1, color="#7f63b8")]
    left.legend(handles, ["Local model after RL", "Reference model"], frameon=False, loc="upper left", ncol=2)
    fig.suptitle("Local models after RL and reference models on real Jira, same 20 test tasks", color=TEXT, x=0.07,
                 ha="left")
    save(fig, "3-local-and-reference.png")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Compare the simulator and real Jira on the same tasks.")
    parser.add_argument("--sim-ref", help="git ref for simulator results that are not in the work tree")
    args = parser.parse_args(argv)
    rows = [r for r in (build_row(*m, args.sim_ref) for m in MODELS) if r]
    if not rows:
        raise SystemExit("no results of real Jira yet")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    REAL.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, restval="")
        writer.writeheader()
        writer.writerows(rows)
    plot_scores(rows)
    if any("rl_tasks" in r for r in rows):
        plot_time(rows)
    for r in rows:
        print(r["model"], {s: (r.get(f"{s}_sim_all"), r.get(f"{s}_jira_all")) for s in STAGES})
    references = [r for r in (build_reference_row(*m) for m in REFERENCES) if r]
    if references:
        with open(OUTPUT_REFERENCE, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in references for k in r)), restval="")
            writer.writeheader()
            writer.writerows(references)
        plot_local_and_reference(rows, references)
        for r in references:
            print(r["model"], (r["sim_all"], r["jira_all"]), r["jira_task_time_s"], r["jira_cost_usd"])


if __name__ == "__main__":
    main()
