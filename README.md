# RLTrainedMCPAgent

Can a small local language model come near a large API model in Jira tasks? We train six open models (1.6B to 8B parameters) to do tasks in Jira with the tools of an MCP server. The model gets an instruction in Polish, for example:

> Proszę przypisać Michałowi wszystkie nieprzypisane bugi z etykietą security.

First, the model learns from correct examples (SFT). Then it learns from a reward for a correct task (RL). A local model keeps the data of the board inside the company and has no API fee.

![Score of each model before SFT, after SFT and after RL](data/results/final/figures/1-score-by-stage.png)

## Results

Score on the same 200 test tasks, and on 20 of these tasks on a real Jira Cloud site. The API models get no SFT and no RL.

| Model | Before SFT | After SFT | After RL | Real Jira, after RL |
|---|---|---|---|---|
| Qwen3.5-4B | 0.440 | 0.705 | **0.770** | 0.85 |
| Bielik 4.5B | 0.120 | 0.670 | **0.705** | 0.80 |
| Gemma 4 E4B | 0.325 | 0.690 | **0.675** | 0.75 |
| Qwen3.5-2B | 0.135 | 0.580 | **0.660** | 0.65 |
| Gemma 4 E2B | 0.305 | 0.560 | **0.605** | 0.50 |
| Bielik 1.5B | 0.050 | 0.540 | **0.545** | 0.75 |
| Haiku 5.5 (API) | 0.785 | | | 0.75 |
| Sonnet 5.5 (API) | 0.945 | | | 0.95 |
| Opus 5.5 (API) | 0.980 | | | 0.95 |
| Gemini 4 Argon (API) | 0.980 | | | 0.95 |

- SFT gives the largest gain: the mean score of the six local models goes from 0.229 to 0.624. RL adds 0.036 more, to 0.660.
- The best local model, Qwen3.5-4B after SFT and RL, is 3 tasks below Haiku 5.5 on the test set, and above it on real Jira.
- SFT and RL of one model take 18.1 to 83.2 hours on 2 × T4 GPU. A task takes 13.5 to 35.8 s on a T4 GPU.
- The models learned only on a simulator. On real Jira, they keep their score.

The full analysis is in [`docs/FINAL_REPORT.md`](docs/FINAL_REPORT.md).

## How it works

```mermaid
flowchart LR
    I["Instruction<br/>(Polish)"] --> A["Agent loop"]
    A <--> M["Model"]
    A <-->|"tool calls<br/>and results"| S["MCP server<br/>(14 tools)"]
    S <--> J["Jira simulator<br/>or real Jira"]
    J -->|"board before<br/>and after"| V["Verifier"]
    A -->|final answer| V
    V --> G["correct / incorrect"]
```

- The tools have the names and the schemas of `mcp-atlassian` 0.23.1, a real MCP server for Jira.
- A Jira simulator with synthetic boards gives the tasks for SFT, RL and the main test. There is no personal data.
- The verifier compares the board and the final answer with the expected result of the task.
- The test set has 200 tasks of three types: `easy`, `multi_step` and `refusal`. We froze it before SFT and RL. No board, person or instruction of the test set occurs in the train data.

## Demo

The folder `demo/` has eight videos of real runs on the Jira Cloud site. Each video shows the board of Jira while the agent does a task, with subtitles and the grade of the verifier. For example, `test-148-qwen3-5-4b-rl.mp4` shows Qwen3.5-4B after RL. Its search for "Mark" finds nobody, and it tries "Marek".

## Documents

| Document | Content |
|---|---|
| [`docs/FINAL_REPORT.md`](docs/FINAL_REPORT.md) | The full project: problem, method, all results, errors, conclusions |
| [`docs/E1_REPORT_CORRECTED.md`](docs/E1_REPORT_CORRECTED.md) | E1: the system, the data and the baseline |
| [`docs/E2_REPORT.md`](docs/E2_REPORT.md) | E2: SFT |
| [`docs/E3_REPORT.md`](docs/E3_REPORT.md) | E3: RL |
| [`docs/E3_REPORT_REAL_JIRA.md`](docs/E3_REPORT_REAL_JIRA.md) | E3: the test on real Jira |
| [`docs/TASKS.md`](docs/TASKS.md), [`docs/JIRA_TOOLS.md`](docs/JIRA_TOOLS.md) | The tasks and the tools |
| [`docs/MODELS.md`](docs/MODELS.md) | The models, the frozen weights and the adapters |

## Code

| Folder | Content |
|---|---|
| `src/` | Simulator, MCP tools, agent loop, verifier, models, evaluation, comparison of the results |
| `src/rl/` | SFT and RL |
| `data/` | Boards, tasks, and the results of all phases in `data/results/` |
| `jobs/` | The configs and the small output files of the Kaggle jobs |
| `tests/` | Tests |

To make the environment, install [uv](https://docs.astral.sh/uv/getting-started/installation/). Then do these commands in the root folder of the repository:

```bash
uv venv --python 3.13 .venv
uv pip sync --python .venv requirements.txt --index-strategy unsafe-best-match
```

These commands run the tests, the evaluation, SFT and RL:

```bash
uv run --no-project python -m pytest                              # tests
python -m src.evaluate <codename or config.yaml> --output <folder>  # evaluation
python -m src.rl.sft <config.yaml> --output <folder>                # SFT
python -m src.rl.train <config.yaml> --output <folder>              # RL
```

The evaluation, SFT and RL of a local model need a GPU. We run them on Kaggle.
