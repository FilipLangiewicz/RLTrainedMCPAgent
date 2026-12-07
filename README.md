# RLTrainedMCPAgent

We train a small open language model to do multi-step tasks in a project management system with MCP tools. The model gets an instruction in Polish and uses the tools of a Jira simulator to do the task. It learns first from correct examples (SFT), then from a reward for a correct task (RL).

The project plan is in `docs/project.md`. The rules for the team and the setup of the environment are in `AGENTS.md`.

## Status

| Milestone | Content | Report |
|---|---|---|
| E1 | Jira simulator with 14 MCP tools, test set of 200 tasks, baseline of 6 local and 4 external models | `docs/E1_REPORT.md` (original), `docs/E1_REPORT_CORRECTED.md` (corrected Qwen baselines) |
| E2 | SFT with LoRA for the 6 local models, score before and after on the same test set | `docs/E2_REPORT.md` |
| E3 | RL (GRPO) after SFT, test on a real Jira Cloud site | next |

## Results on the test set (200 tasks)

| Model | Before SFT | After SFT |
|---|---|---|
| Qwen3.5-4B | 0.440 | 0.705 |
| Gemma 4 E4B | 0.325 | 0.690 |
| Bielik 4.5B | 0.120 | 0.670 |
| Qwen3.5-2B | 0.135 | 0.580 |
| Gemma 4 E2B | 0.305 | 0.560 |
| Bielik 1.5B | 0.050 | 0.540 |

The external models have these scores with no training: Opus 5.5 0.980, Gemini 4 Argon 0.980, Sonnet 5.5 0.945, Haiku 5.5 0.785. The Qwen baselines are the values after a fix of the generation (see `docs/E1_REPORT_CORRECTED.md`).

## Repository

| Folder | Content |
|---|---|
| `src/` | Simulator, MCP tools, JQL, agent loop, verifier, models and evaluation |
| `src/rl/` | SFT run (`sft.py`) and RL code |
| `data/environments/`, `data/tasks/` | Boards and tasks of the train, validation and test sets |
| `data/results/` | Reports, tables and figures of the baseline and of SFT |
| `jobs/` | Kaggle jobs: `JOBS.md` has the list, `runs/` has the configs and the small output files |
| `docs/` | Plan, task and tool descriptions, milestone reports, `WORKLOG.md` |
| `tests/` | Tests |

## Main commands

To run the tests:

```bash
uv run --no-project python -m pytest
```

To evaluate a model on the tasks of a config:

```bash
python -m src.evaluate <codename or config.yaml> --output <folder>
```

To train a LoRA adapter with SFT:

```bash
python -m src.rl.sft <config.yaml> --output <folder>
```

The evaluation and the training of the local models need a GPU. We run them on Kaggle (see `KAGGLE.md` and `jobs/`).
