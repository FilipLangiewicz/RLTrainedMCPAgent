"""Make data/results/final/results_final.csv, its figures and the tables of docs/FINAL_REPORT.md.

The script reads the four result tables of the project: the baseline, SFT, RL and real Jira. It does not read the
reports. The only other source is the record of each SFT job, because no table has the hours of SFT.
The script checks that the shared values of the tables are equal, and it prints the tables of the final report.

Usage: python -m src.final_comparison
"""

import csv
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RESULTS = Path("data/results")
RUNS = Path("jobs/runs")
FINAL = RESULTS / "final"
OUTPUT = FINAL / "results_final.csv"
FIGURES = FINAL / "figures"
TASKS = Path("data/tasks")

LOCAL = ["Bielik 1.5B", "Bielik 4.5B", "Qwen3.5-2B", "Qwen3.5-4B", "Gemma 4 E2B", "Gemma 4 E4B"]
EXTERNAL = ["Haiku 5.5", "Sonnet 5.5", "Opus 5.5", "Gemini 4 Argon"]
STAGES = ["base", "sft", "rl"]
STAGE_NAMES = {"base": "Before SFT", "sft": "After SFT", "rl": "After RL"}
TYPES = ["easy", "multi_step", "refusal"]
CATEGORIES = ["bulk", "create", "log", "query", "refusal", "sprint", "update", "workflow"]
TEST_TASKS = 200
# The same rule as in src/rl_comparison.py: an instruction with an issue key names the issue.
ISSUE_KEY = re.compile(r"\b[A-Z][A-Z0-9]*-\d+\b")

# The SFT jobs of the frozen adapters `sft-v1` (docs/MODELS.md). A run that stopped at the time limit of
# Kaggle continued with `--resume` in a second job, so its hours are the sum of both jobs.
SFT_JOBS = {
    "Bielik 1.5B": [("2026-12-03_98_sft-bielik-1-5b-v1", "sft-bielik-1-5b-v1")],
    "Bielik 4.5B": [("2026-12-03_102_sft-bielik-4-5b-v1", "sft-bielik-4-5b-v1")],
    "Qwen3.5-2B": [("2026-12-03_104_sft-qwen3-5-2b-v1", "sft-qwen3-5-2b-v1"),
                   ("2026-12-05_122_sft-qwen3-5-2b-v1-r", "sft-qwen3-5-2b-v1-r")],
    "Qwen3.5-4B": [("2026-12-03_108_sft-qwen3-5-4b-v1", "sft-qwen3-5-4b-v1"),
                   ("2026-12-05_124_sft-qwen3-5-4b-v1-r", "sft-qwen3-5-4b-v1-r")],
    "Gemma 4 E2B": [("2026-12-03_96_sft-gemma-4-e2b-v1", "sft-gemma-4-e2b-v1")],
    "Gemma 4 E4B": [("2026-12-03_106_sft-gemma-4-e4b-v1", "sft-gemma-4-e4b-v1"),
                    ("2026-12-05_120_sft-gemma-4-e4b-v1-r", "sft-gemma-4-e4b-v1-r")],
}

# The categorical palette of the SFT and RL figures, and one neutral color for the external models.
COLORS = {"base": "#257de0", "sft": "#f47230", "rl": "#00b894", "external": "#7a7a7a"}
TEXT, GRID = "#191919", "#e5e5e5"


def read_csv(path: Path) -> dict[str, dict]:
    with path.open(encoding="utf-8") as f:
        return {r["model"]: r for r in csv.DictReader(f)}


def num(value: str) -> float | None:
    return float(value) if value not in ("", None) else None


def sft_hours(name: str) -> float:
    hours = 0.0
    for folder, codename in SFT_JOBS[name]:
        record = json.loads((RUNS / folder / "output" / codename / "status.json").read_text(encoding="utf-8"))
        hours += record["elapsed_h"]
    if record["status"] != "complete" or record["epoch"] != 3:
        raise ValueError(f"{name}: the last SFT job did not complete 3 epochs")
    return round(hours, 1)


def check_equal(name: str, label: str, a: str, b: str) -> None:
    if abs(float(a) - float(b)) > 1e-9:
        raise ValueError(f"{name}: {label} is {a} in one table and {b} in another table")


def build_rows() -> list[dict]:
    """One row for each model and stage. The values of a stage come from the table of that stage."""
    baseline = read_csv(RESULTS / "baseline/results_baseline.csv")
    sft = read_csv(RESULTS / "sft/results_sft.csv")
    rl = read_csv(RESULTS / "rl/results_rl.csv")
    jira = read_csv(RESULTS / "real_jira/results_real_jira.csv")
    rows = []
    for name in LOCAL:
        b, s, r, j = baseline[name], sft[name], rl[name], jira[name]
        check_equal(name, "the score before SFT", b["score_all"], r["before_all"])
        check_equal(name, "the score before SFT", b["score_all"], s["before_all"])
        check_equal(name, "the score after SFT", s["after_all"], r["sft_all"])
        check_equal(name, "the time before SFT", b["task_time_s"], r["before_task_time_s"])
        hours_sft = sft_hours(name)
        stage_values = {
            "base": (b["score_all"], [b[f"score_{t}"] for t in TYPES], [b[f"cat_{c}"] for c in CATEGORIES],
                     b["task_time_s"], "", "", 0.0),
            "sft": (s["after_all"], [s[f"after_{t}"] for t in TYPES], [s[f"after_cat_{c}"] for c in CATEGORIES],
                    s["after_task_time_s"], s["solved_only_after"], s["solved_only_before"], hours_sft),
            "rl": (r["rl_all"], [r[f"rl_{t}"] for t in TYPES], [r[f"rl_cat_{c}"] for c in CATEGORIES],
                   r["rl_task_time_s"], r["solved_only_rl"], r["solved_only_sft"],
                   hours_sft + float(r["rl_gpu_hours"])),
        }
        p_values = {"base": "", "sft": s["mcnemar_p"], "rl": r["mcnemar_p"]}
        for stage in STAGES:
            score, types, cats, time_s, gain, loss, hours = stage_values[stage]
            row = {"model": name, "group": "local", "stage": stage, "score_all": float(score)}
            row.update({f"score_{t}": float(v) for t, v in zip(TYPES, types)})
            row.update({f"cat_{c}": float(v) for c, v in zip(CATEGORIES, cats)})
            row.update(time_per_task_s=round(float(time_s) / TEST_TASKS, 1), cost_usd=0.0,
                       cost_per_correct_task_usd=0.0, train_gpu_hours=round(hours, 1),
                       solved_only_now=gain, solved_only_before=loss, mcnemar_p=p_values[stage],
                       jira_tasks=int(j[f"{stage}_tasks"]), jira_sim_score=float(j[f"{stage}_sim_all"]),
                       jira_score=float(j[f"{stage}_jira_all"]),
                       jira_time_per_task_s=float(j[f"{stage}_jira_task_time_s"]), jira_cost_usd=0.0)
            rows.append(row)
    for name in EXTERNAL:
        b, j = baseline[name], jira[name]
        score, cost = float(b["score_all"]), float(b["cost_usd"])
        row = {"model": name, "group": "external", "stage": "base", "score_all": score}
        row.update({f"score_{t}": float(b[f"score_{t}"]) for t in TYPES})
        row.update({f"cat_{c}": float(b[f"cat_{c}"]) for c in CATEGORIES})
        row.update(time_per_task_s=round(float(b["task_time_s"]) / TEST_TASKS, 1), cost_usd=cost,
                   cost_per_correct_task_usd=round(cost / (score * TEST_TASKS), 5), train_gpu_hours=0.0,
                   solved_only_now="", solved_only_before="", mcnemar_p="",
                   jira_tasks=int(j["base_tasks"]), jira_sim_score=float(j["base_sim_all"]),
                   jira_score=float(j["base_jira_all"]), jira_time_per_task_s=float(j["base_jira_task_time_s"]),
                   jira_cost_usd=float(j["base_jira_cost_usd"]))
        rows.append(row)
    return rows


def task_counts() -> dict[str, dict]:
    counts = {}
    for split in ("train", "validation", "test"):
        tasks = json.loads((TASKS / split / "expected.json").read_text(encoding="utf-8"))
        counts[split] = {"tasks": len(tasks), "boards": len({t["board"] for t in tasks}),
                         **{t: sum(x["difficulty"] == t for x in tasks) for t in TYPES}}
    return counts


def best_local(rows) -> str:
    """The local model with the highest test score of all stages."""
    return max((r["score_all"], r["model"]) for r in rows if r["group"] == "local")[1]


def pick(rows, model, stage="base"):
    return next(r for r in rows if r["model"] == model and r["stage"] == stage)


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
    return name.replace("-", "\n", 1) if "-" in name else name.replace(" ", "\n", 1)


def stage_bars(ax, rows, field, size=6):
    """Three bars for each local model, then one bar for each external model."""
    x = np.arange(len(LOCAL))
    width = 0.27
    for k, stage in enumerate(STAGES):
        values = [pick(rows, m, stage)[field] for m in LOCAL]
        bars = ax.bar(x + (k - 1) * width, values, width * 0.95, color=COLORS[stage], label=STAGE_NAMES[stage])
        for bar, v in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, v + 0.015, f"{v:.3f}", ha="center", va="bottom",
                    fontsize=size, color=TEXT)
    xe = len(LOCAL) + 0.4 + np.arange(len(EXTERNAL)) * 0.6
    values = [pick(rows, m)[field] for m in EXTERNAL]
    bars = ax.bar(xe, values, width * 0.95, color=COLORS["external"], label="External model (no training)")
    for bar, v in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.015, f"{v:.3f}", ha="center", va="bottom", fontsize=size,
                color=TEXT)
    ax.axvline(len(LOCAL) - 0.45, color="#bbbbbb", linewidth=0.8)
    ax.set_xticks(list(x) + list(xe), [short(m) for m in LOCAL + EXTERNAL], fontsize=8)
    ax.set_ylim(0, 1.1)
    style(ax)


def plot_stages(rows):
    fig, ax = plt.subplots(figsize=(13, 4.8))
    stage_bars(ax, rows, "score_all")
    ax.set_ylabel("Score on the 200 test tasks", color=TEXT)
    ax.set_title("Score of each local model before SFT, after SFT and after RL, and of the external models",
                 color=TEXT, loc="left")
    ax.legend(frameon=False, loc="upper left", ncol=4, fontsize=8)
    save(fig, "1-score-by-stage.png")


def plot_types(rows):
    """The mean of the local models at each stage, the best local model, and the weakest and the strongest Claude
    model."""
    best = best_local(rows)
    bars = [(STAGE_NAMES[st] + " (mean of 6 local)", COLORS[st],
             [np.mean([pick(rows, m, st)[f"score_{t}"] for m in LOCAL]) for t in TYPES]) for st in STAGES]
    bars.append((f"{best} after RL (best local)", "#00664f", [pick(rows, best, "rl")[f"score_{t}"] for t in TYPES]))
    bars += [(m, color, [pick(rows, m)[f"score_{t}"] for t in TYPES])
             for m, color in (("Haiku 5.5", "#a6a6a6"), ("Opus 5.5", "#595959"))]
    fig, ax = plt.subplots(figsize=(12, 4.6))
    x = np.arange(len(TYPES))
    width = 0.14
    for k, (label, color, values) in enumerate(bars):
        drawn = ax.bar(x + (k - (len(bars) - 1) / 2) * width, values, width * 0.95, color=color, label=label)
        for bar, v in zip(drawn, values):
            ax.text(bar.get_x() + bar.get_width() / 2, v + 0.015, f"{v:.3f}", ha="center", va="bottom", fontsize=6,
                    color=TEXT)
    ax.set_xticks(x, TYPES)
    ax.set_ylim(0, 1.3)
    ax.set_ylabel("Score", color=TEXT)
    ax.set_title("Score by task type", color=TEXT, loc="left")
    ax.legend(frameon=False, loc="upper center", ncol=3, fontsize=8)
    style(ax)
    save(fig, "2-types-by-stage.png")


def plot_time_and_cost(rows):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [3, 2]})
    for m in LOCAL:
        r = pick(rows, m, "rl")
        ax1.scatter(r["time_per_task_s"], r["score_all"], color=COLORS["rl"], s=40, zorder=3)
        ax1.annotate(m, (r["time_per_task_s"], r["score_all"]), textcoords="offset points", xytext=(5, -3),
                     fontsize=7)
    for m in EXTERNAL:
        r = pick(rows, m)
        ax1.scatter(r["time_per_task_s"], r["score_all"], color=COLORS["external"], marker="s", s=40, zorder=3)
        ax1.annotate(m, (r["time_per_task_s"], r["score_all"]), textcoords="offset points", xytext=(5, -3),
                     fontsize=7)
    ax1.set_xscale("log")
    ticks = [3, 5, 10, 20, 50, 100]
    ax1.set_xticks(ticks, [str(t) for t in ticks])
    ax1.minorticks_off()
    ax1.set_xlim(2.5, 150)
    ax1.set_ylim(0, 1.05)
    ax1.set_xlabel("Mean time of a task (s), log scale", color=TEXT)
    ax1.set_ylabel("Score on the 200 test tasks", color=TEXT)
    ax1.scatter([], [], color=COLORS["rl"], label="Local model after RL (Kaggle T4)")
    ax1.scatter([], [], color=COLORS["external"], marker="s", label="External model (API)")
    ax1.legend(frameon=False, loc="lower right", fontsize=8)
    style(ax1)
    ax1.grid(axis="x", color=GRID, linewidth=0.8)
    models = [(m, "rl") for m in LOCAL] + [(m, "base") for m in EXTERNAL]
    costs = [pick(rows, m, st)["cost_usd"] for m, st in models]
    y = np.arange(len(models))
    ax2.barh(y, costs, color=[COLORS["rl"]] * len(LOCAL) + [COLORS["external"]] * len(EXTERNAL))
    for k, c in enumerate(costs):
        ax2.text(c + 0.08, k, f"{c:.2f}" if c else "0 (no API fee)", va="center", fontsize=7, color=TEXT)
    ax2.set_yticks(y, [m for m, _ in models], fontsize=8)
    ax2.invert_yaxis()
    ax2.set_xlim(0, max(costs) * 1.3)
    ax2.set_xlabel("API cost of the 200 test tasks (USD)", color=TEXT)
    style(ax2)
    ax2.grid(axis="y", visible=False)
    ax2.grid(axis="x", color=GRID, linewidth=0.8)
    fig.subplots_adjust(wspace=0.45)
    fig.suptitle("Time and cost on the simulator", color=TEXT, x=0.01, ha="left")
    save(fig, "3-quality-time-cost.png")


def plot_training(rows):
    fig, ax = plt.subplots(figsize=(10, 4))
    y = np.arange(len(LOCAL))
    s_hours = [pick(rows, m, "sft")["train_gpu_hours"] for m in LOCAL]
    r_hours = [pick(rows, m, "rl")["train_gpu_hours"] - h for m, h in zip(LOCAL, s_hours)]
    ax.barh(y, s_hours, color=COLORS["sft"], label="SFT")
    ax.barh(y, r_hours, left=s_hours, color=COLORS["rl"], label="RL")
    for k, m in enumerate(LOCAL):
        gain_sft = pick(rows, m, "sft")["score_all"] - pick(rows, m)["score_all"]
        gain_rl = pick(rows, m, "rl")["score_all"] - pick(rows, m, "sft")["score_all"]
        note = ", RL only epoch 1 of 3" if m in stopped_early() else ""
        ax.text(s_hours[k] + r_hours[k] + 1, k, f"SFT {gain_sft:+.3f}, RL {gain_rl:+.3f}{note}", va="center",
                fontsize=8, color=TEXT)
    ax.set_yticks(y, LOCAL)
    ax.invert_yaxis()
    ax.set_xlabel("Hours of training on 2 × T4 GPU (Kaggle)", color=TEXT)
    ax.set_xlim(0, max(a + b for a, b in zip(s_hours, r_hours)) * 1.6)
    ax.set_title("Training time and change of the test score", color=TEXT, loc="left")
    ax.legend(frameon=False, loc="upper right")
    style(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    save(fig, "4-training-hours.png")


def plot_jira(rows):
    fig, ax = plt.subplots(figsize=(11, 4.4))
    x = np.arange(len(LOCAL))
    width = 0.27
    for k, stage in enumerate(STAGES):
        sim = [pick(rows, m, stage)["jira_sim_score"] for m in LOCAL]
        real = [pick(rows, m, stage)["jira_score"] for m in LOCAL]
        ax.bar(x + (k - 1) * width, real, width * 0.95, color=COLORS[stage], label=f"{STAGE_NAMES[stage]}: Jira")
        ax.scatter(x + (k - 1) * width, sim, color=TEXT, marker="_", s=120, zorder=3,
                   label="Simulator, same 20 tasks" if k == 0 else None)
    xe = len(LOCAL) + 0.4 + np.arange(len(EXTERNAL)) * 0.6
    ax.bar(xe, [pick(rows, m)["jira_score"] for m in EXTERNAL], width * 0.95, color=COLORS["external"],
           label="External model: Jira")
    ax.scatter(xe, [pick(rows, m)["jira_sim_score"] for m in EXTERNAL], color=TEXT, marker="_", s=120, zorder=3)
    ax.axvline(len(LOCAL) - 0.45, color="#bbbbbb", linewidth=0.8)
    ax.set_xticks(list(x) + list(xe), [short(m) for m in LOCAL + EXTERNAL], fontsize=8)
    ax.set_ylim(0, 1.1)
    ax.set_ylabel("Score on 20 test tasks", color=TEXT)
    ax.set_title("Real Jira (bars) and the simulator (lines) on the same 20 tasks", color=TEXT, loc="left")
    ax.legend(frameon=False, loc="upper left", ncol=3, fontsize=7)
    style(ax)
    save(fig, "5-sim-and-jira.png")


def plot_categories(rows):
    models = [(m, "rl") for m in LOCAL] + [(m, "base") for m in EXTERNAL]
    data = np.array([[pick(rows, m, s)[f"cat_{c}"] for c in CATEGORIES] for m, s in models])
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.imshow(data, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    for i in range(data.shape[0]):
        for k in range(data.shape[1]):
            ax.text(k, i, f"{data[i, k]:.2f}", ha="center", va="center", fontsize=7,
                    color="white" if data[i, k] > 0.6 else TEXT)
    ax.set_xticks(range(len(CATEGORIES)), CATEGORIES, fontsize=8)
    labels = [f"{m} after RL" for m in LOCAL] + EXTERNAL
    ax.set_yticks(range(len(models)), labels, fontsize=8)
    ax.axhline(len(LOCAL) - 0.5, color="white", linewidth=3)
    ax.set_title("Score by category: local models after RL and external models", color=TEXT, loc="left")
    save(fig, "6-categories.png")


def table(header: list[str], lines: list[list]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(v) for v in line) + " |" for line in lines]
    return "\n".join(out)


def stopped_early() -> dict[str, float]:
    """The models with an RL run that stopped after epoch 1, and the estimated RL hours of all 3 epochs."""
    rl = read_csv(RESULTS / "rl/results_rl.csv")
    return {m: float(r["rl_gpu_hours_all_epochs_estimate"]) for m, r in rl.items()
            if r["rl_stopped_after_epoch_1"] == "True"}


def stop_mark(model: str) -> str:
    return " \\*\\*" if model in stopped_early() else ""


def print_tables(rows):
    counts = task_counts()
    print("## Data\n")
    print(table(["Set", "Tasks", "Boards", "easy", "multi_step", "refusal"],
                [[s, c["tasks"], c["boards"], c["easy"], c["multi_step"], c["refusal"]] for s, c in counts.items()]))

    print("\n## Score by stage\n")
    lines = []
    for m in sorted(LOCAL, key=lambda m: -pick(rows, m, "rl")["score_all"]):
        b, s, r = (pick(rows, m, st) for st in STAGES)
        lines.append([m, f"{b['score_all']:.3f}", f"{s['score_all']:.3f}", f"**{r['score_all']:.3f}**",
                      f"{s['score_all'] - b['score_all']:+.3f}", f"{r['score_all'] - s['score_all']:+.3f}",
                      f"{s['solved_only_now']} / {s['solved_only_before']}",
                      f"{r['solved_only_now']} / {r['solved_only_before']}", r["mcnemar_p"]])
    print(table(["Model", "Before SFT", "After SFT", "After RL", "SFT change", "RL change", "SFT: new / lost",
                 "RL: new / lost", "RL: p"], lines))
    sft_p = max(float(pick(rows, m, "sft")["mcnemar_p"]) for m in LOCAL)
    print(f"largest p of SFT: {sft_p:.1e}")
    print(f"largest number of tasks lost by SFT: {max(int(pick(rows, m, 'sft')['solved_only_before']) for m in LOCAL)}")
    for stage in STAGES:
        mean = np.mean([pick(rows, m, stage)["score_all"] for m in LOCAL])
        print(f"mean of local models, {stage}: {mean:.3f}")
    for m in EXTERNAL:
        print(f"{m}: {pick(rows, m)['score_all']:.3f}")

    print("\n## Score by type (mean of 6 local models)\n")
    lines = [[STAGE_NAMES[st]] + [f"{np.mean([pick(rows, m, st)[f'score_{t}'] for m in LOCAL]):.3f}" for t in TYPES]
             for st in STAGES]
    best = best_local(rows)
    lines.append([f"{best} after RL (best local)"] + [f"{pick(rows, best, 'rl')[f'score_{t}']:.3f}" for t in TYPES])
    lines += [[m] + [f"{pick(rows, m)[f'score_{t}']:.3f}" for t in TYPES] for m in EXTERNAL]
    print(table(["Model or stage", "easy", "multi_step", "refusal"], lines))
    cats = {m: pick(rows, m, "rl")["cat_create"] for m in LOCAL}
    print(f"create after RL: {min(cats.values()):.2f} to {max(cats.values()):.2f}; Haiku {pick(rows, 'Haiku 5.5')['cat_create']:.2f}")

    print("\n## Time and cost on the simulator (200 tasks)\n")
    lines = []
    for m, st in [(m, "rl") for m in LOCAL] + [(m, "base") for m in EXTERNAL]:
        r = pick(rows, m, st)
        per_hour = 3600 / r["time_per_task_s"]
        lines.append([m + (" after RL" if st == "rl" else ""), f"{r['score_all']:.3f}", r["time_per_task_s"],
                      f"{per_hour:.0f}", f"{r['cost_usd']:.2f}", f"{r['cost_per_correct_task_usd'] * 100:.2f}",
                      (f"{r['train_gpu_hours']}{stop_mark(m)}" if st == "rl" else "–")])
    print(table(["Model", "Score", "Time of a task (s)", "Tasks in one hour", "Cost of 200 tasks (USD)",
                 "Cost of a correct task (cent)", "Training (GPU h)"], lines))

    print("\n## Training hours\n")
    sft_csv = read_csv(RESULTS / "sft/results_sft.csv")
    lines = []
    for m in LOCAL:
        s, r = pick(rows, m, "sft"), pick(rows, m, "rl")
        gain_sft = s["score_all"] - pick(rows, m)["score_all"]
        gain_rl = r["score_all"] - s["score_all"]
        rl_h = round(r["train_gpu_hours"] - s["train_gpu_hours"], 1)
        lines.append([m, s["train_gpu_hours"], sft_csv[m]["best_epoch"], f"{gain_sft:+.3f}", f"{rl_h}{stop_mark(m)}",
                      f"{gain_rl:+.3f}", f"{r['train_gpu_hours']}{stop_mark(m)}"])
    print(table(["Model", "SFT (h)", "Best SFT epoch", "SFT change", "RL (h)", "RL change", "All (h)"], lines))
    sft_sum = sum(pick(rows, m, "sft")["train_gpu_hours"] for m in LOCAL)
    all_sum = sum(pick(rows, m, "rl")["train_gpu_hours"] for m in LOCAL)
    gain = {st: np.mean([pick(rows, m, st)["score_all"] for m in LOCAL]) for st in STAGES}
    for m, estimate in stopped_early().items():
        sft_h = pick(rows, m, "sft")["train_gpu_hours"]
        print(f"{m}: RL stopped after epoch 1; estimate of RL for 3 epochs {estimate:.0f} h, "
              f"SFT and RL {sft_h + estimate:.0f} h")
    print(f"hours: SFT {sft_sum:.1f}, RL {all_sum - sft_sum:.1f}, all {all_sum:.1f}, RL share {(all_sum - sft_sum) / all_sum:.0%}")
    print(f"mean change: SFT {gain['sft'] - gain['base']:+.3f}, RL {gain['rl'] - gain['sft']:+.3f}")
    rl_csv = read_csv(RESULTS / "rl/results_rl.csv")
    for m in LOCAL:
        r = rl_csv[m]
        print(f"{m}: best SFT epoch {sft_csv[m]['best_epoch']}, tasks new after RL: {r['solved_only_rl']}, "
              f"of these multi_step: {r['solved_only_rl_multi_step']}")

    print("\n## Errors after RL (from results_rl.csv)\n")
    queries = json.loads((TASKS / "test/queries.json").read_text(encoding="utf-8"))
    with_key = sum(bool(ISSUE_KEY.search(q["instruction"])) for q in queries)
    no_key = len(queries) - with_key
    print(f"test tasks with an issue key: {with_key}, without: {no_key}")
    rl = read_csv(RESULTS / "rl/results_rl.csv")
    lines = []
    for m in LOCAL:
        r = rl[m]
        failed = no_key - int(r["rl_no_key_correct"])
        lines.append([m, f"{int(r['sft_key_correct']) / with_key:.2f}", f"{int(r['rl_key_correct']) / with_key:.2f}",
                      f"{int(r['sft_no_key_correct']) / no_key:.2f}", f"{int(r['rl_no_key_correct']) / no_key:.2f}",
                      failed, r["rl_all_searches_empty"], r["rl_issue_found_wrong"], r["rl_loop_stops"]])
    print(table(["Model", "Key: SFT", "Key: RL", "No key: SFT", "No key: RL", "No key: failed after RL",
                 "of these: all searches empty", "of these: issue found, wrong result", "Loop stops (200 tasks)"],
                lines))

    print("\n## Real Jira (20 tasks)\n")
    lines = []
    for m in LOCAL:
        line = [m]
        for st in STAGES:
            r = pick(rows, m, st)
            line += [f"{r['jira_sim_score']:.2f}", f"{r['jira_score']:.2f}"]
        lines.append(line + [pick(rows, m, "rl")["jira_time_per_task_s"]])
    lines += [[m, f"{pick(rows, m)['jira_sim_score']:.2f}", f"{pick(rows, m)['jira_score']:.2f}", "", "", "", "",
               pick(rows, m)["jira_time_per_task_s"]] for m in EXTERNAL]
    print(table(["Model", "Base: sim", "Base: Jira", "SFT: sim", "SFT: Jira", "RL: sim", "RL: Jira",
                 "Time of a task on Jira (s)"], lines))
    for st in STAGES:
        sim = np.mean([pick(rows, m, st)["jira_sim_score"] for m in LOCAL])
        real = np.mean([pick(rows, m, st)["jira_score"] for m in LOCAL])
        print(f"mean of local models, {st}: sim {sim:.3f}, Jira {real:.3f}")
    for m in EXTERNAL:
        print(f"{m}: cost on Jira {pick(rows, m)['jira_cost_usd']:.2f} USD")


def main():
    rows = build_rows()
    FINAL.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    plot_stages(rows)
    plot_types(rows)
    plot_time_and_cost(rows)
    plot_training(rows)
    plot_jira(rows)
    plot_categories(rows)
    print_tables(rows)


if __name__ == "__main__":
    main()
