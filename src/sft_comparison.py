"""Make data/results/sft/results_sft.csv and its figures: the score of each model before and after SFT.

The script reads the grade of each task from `results.jsonl` of the baseline run and of the SFT run of each model.
It checks that both runs have the same 200 test tasks, and it computes a paired test (McNemar, exact, two-sided).

Usage: python -m src.sft_comparison
"""

import csv
import json
from math import comb
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RUNS = Path("jobs/runs")
SFT = Path("data/results/sft")
OUTPUT = SFT / "results_sft.csv"
FIGURES = SFT / "figures"

# Display name, baseline run (folder, codename), SFT test run (folder, codename), best epoch and its validation score.
# The Qwen baselines are the runs with the fix of the end tokens (jobs 134 and 136), not the runs of E1.
MODELS = [
    ("Bielik 1.5B", ("2026-11-06_22_baseline-bielik-1-5b-v3-v2", "baseline-bielik-1-5b-v3-v2"),
     ("2026-12-03_100_sft-bielik-1-5b-v1-test", "sft-bielik-1-5b-v1-test"), 3, 0.8167),
    ("Bielik 4.5B", ("2026-11-06_23_baseline-bielik-4-5b-v3-v2", "baseline-bielik-4-5b-v3-v2"),
     ("2026-12-05_114_sft-bielik-4-5b-v1-test", "sft-bielik-4-5b-v1-test"), 3, 0.8583),
    ("Qwen3.5-2B", ("2026-12-05_134_baseline-qwen3-5-2b-v3", "baseline-qwen3-5-2b-v3"),
     ("2026-12-05_138_sft-qwen3-5-2b-v1-fix", "sft-qwen3-5-2b-v1-fix-test"), 1, 0.9167),
    ("Qwen3.5-4B", ("2026-12-05_136_baseline-qwen3-5-4b-v4", "baseline-qwen3-5-4b-v4"),
     ("2026-12-05_146_sft-qwen3-5-4b-v1-e1-fix", "sft-qwen3-5-4b-v1-e1-test"), 1, 0.9167),
    ("Gemma 4 E2B", ("2026-11-06_20_baseline-gemma-4-e2b-v2", "baseline-gemma-4-e2b-v2"),
     ("2026-12-03_110_sft-eval-a", "sft-gemma-4-e2b-v1-test"), 1, 0.7833),
    ("Gemma 4 E4B", ("2026-11-06_21_baseline-gemma-4-e4b-v2", "baseline-gemma-4-e4b-v2"),
     ("2026-12-05_116_sft-gemma-4-e4b-v1-test", "sft-gemma-4-e4b-v1-test"), 1, 0.9000),
]
TYPES = ["easy", "multi_step", "refusal"]
CATEGORIES = ["bulk", "create", "log", "query", "refusal", "sprint", "update", "workflow"]
PASS = ("correct", "correct_refusal")
N_TASKS = 200
# The first two slots of the categorical palette (blue, orange). They pass the CVD checks as a pair.
BEFORE, AFTER = "#257de0", "#f47230"
TEXT, GRID = "#191919", "#e5e5e5"


def read_results(folder: str, codename: str) -> dict[str, dict]:
    rows = (RUNS / folder / "output" / codename / "results.jsonl").read_text(encoding="utf-8").splitlines()
    results = {r["task_id"]: r for r in map(json.loads, rows)}
    if len(results) != N_TASKS:
        raise ValueError(f"{codename}: {len(results)} tasks, not {N_TASKS}")
    return results


def share(rows: list[dict]) -> float:
    return round(sum(r["grade"] in PASS for r in rows) / len(rows), 4) if rows else 0.0


def mcnemar(gain: int, loss: int) -> float:
    """The exact two-sided p value of the tasks that only one of two paired runs solves."""
    n = gain + loss
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(gain, loss) + 1)) / 2**n)


def build_row(name, baseline, sft, epoch, val_score) -> dict:
    before, after = read_results(*baseline), read_results(*sft)
    if set(before) != set(after):
        raise ValueError(f"{name}: the two runs do not have the same tasks")
    row = {"model": name, "baseline_codename": baseline[1], "sft_codename": sft[1], "best_epoch": epoch,
           "validation_score": val_score}
    for label, runs in (("before", before), ("after", after)):
        rows = list(runs.values())
        row[f"{label}_all"] = share(rows)
        for t in TYPES:
            row[f"{label}_{t}"] = share([r for r in rows if r["difficulty"] == t])
        for c in CATEGORIES:
            row[f"{label}_cat_{c}"] = share([r for r in rows if r["category"] == c])
        row[f"{label}_loop_same_tasks"] = sum(r["stop_reason"] == "loop_same" for r in rows)
        row[f"{label}_no_call_tasks"] = sum(r["tool_calls"] == 0 for r in rows)
        row[f"{label}_task_time_s"] = round(sum(r["time_s"] for r in rows))
    gain = sum(after[i]["grade"] in PASS and before[i]["grade"] not in PASS for i in after)
    loss = sum(before[i]["grade"] in PASS and after[i]["grade"] not in PASS for i in after)
    row.update(solved_only_after=gain, solved_only_before=loss, mcnemar_p=f"{mcnemar(gain, loss):.1e}")
    return row


# Figures

def style(ax):
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#999999")
    ax.tick_params(colors=TEXT)


def save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / name, dpi=150, bbox_inches="tight")
    plt.close(fig)


def short(name: str) -> str:
    """A model name in two lines, so that the labels of small figures do not overlap."""
    return name.replace("-", "\n", 1) if "-" in name else name.replace(" ", "\n", 1)


def paired_bars(ax, labels, before, after, label_after=True, digits=3, size=8):
    x = np.arange(len(labels))
    width = 0.38
    ax.bar(x - width / 2 - 0.01, before, width, color=BEFORE, label="Before SFT")
    bars = ax.bar(x + width / 2 + 0.01, after, width, color=AFTER, label="After SFT")
    if label_after:
        for bar, value in zip(bars, after):
            ax.text(bar.get_x() + bar.get_width() / 2, value + 0.015, f"{value:.{digits}f}", ha="center",
                    va="bottom", fontsize=size, color=TEXT)
    ax.set_xticks(x, labels)
    ax.set_ylim(0, 1.05)
    style(ax)


def plot_overall(rows):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    paired_bars(ax, [r["model"] for r in rows], [r["before_all"] for r in rows], [r["after_all"] for r in rows])
    ax.set_ylabel("Score on the 200 test tasks", color=TEXT)
    ax.set_title("Score before and after SFT, same test set", color=TEXT, loc="left")
    ax.legend(frameon=False, loc="upper left")
    save(fig, "1-before-after.png")


def plot_types(rows):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4), sharey=True)
    for ax, t in zip(axes, TYPES):
        paired_bars(ax, [short(r["model"]) for r in rows], [r[f"before_{t}"] for r in rows],
                    [r[f"after_{t}"] for r in rows], digits=2, size=7)
        ax.set_title(t, color=TEXT, loc="left")
        ax.tick_params(axis="x", labelsize=8)
    axes[0].set_ylabel("Score", color=TEXT)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.06))
    fig.suptitle("Score by task type before and after SFT, on the 200 test tasks", color=TEXT, x=0.125,
                 y=1.15, ha="left", fontsize=12)
    save(fig, "2-types-before-after.png")


def plot_categories(rows):
    data = np.array([[r[f"after_cat_{c}"] for c in CATEGORIES] for r in rows])
    fig, ax = plt.subplots(figsize=(9, 3.8))
    image = ax.imshow(data, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(CATEGORIES)), CATEGORIES)
    ax.set_yticks(range(len(rows)), [r["model"] for r in rows])
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            ax.text(j, i, f"{data[i, j]:.2f}", ha="center", va="center", fontsize=8,
                    color="white" if data[i, j] > 0.6 else TEXT)
    ax.set_title("Score by category after SFT, on the 200 test tasks", color=TEXT, loc="left")
    fig.colorbar(image, ax=ax, fraction=0.03)
    save(fig, "3-categories-after.png")


def plot_validation(rows):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    x = np.arange(len(rows))
    width = 0.38
    val = ax.bar(x - width / 2 - 0.01, [r["validation_score"] for r in rows], width, color=BEFORE,
                 label="Validation (120 tasks, best epoch)")
    test = ax.bar(x + width / 2 + 0.01, [r["after_all"] for r in rows], width, color=AFTER, label="Test (200 tasks)")
    for bars in (val, test):
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.015, f"{bar.get_height():.3f}",
                    ha="center", va="bottom", fontsize=8, color=TEXT)
    ax.set_xticks(x, [r["model"] for r in rows])
    ax.set_ylim(0, 1.05)
    style(ax)
    ax.set_ylabel("Score after SFT", color=TEXT)
    ax.set_title("Validation score and test score after SFT", color=TEXT, loc="left")
    ax.legend(frameon=False, loc="upper left")
    save(fig, "4-validation-and-test.png")


def main():
    rows = [build_row(*m) for m in MODELS]
    SFT.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    plot_overall(rows)
    plot_types(rows)
    plot_categories(rows)
    plot_validation(rows)
    for r in rows:
        print(r["model"], r["before_all"], "->", r["after_all"], "p", r["mcnemar_p"])


if __name__ == "__main__":
    main()
