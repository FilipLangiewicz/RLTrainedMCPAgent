# Final report: a small local model for Jira tasks

## Problem

A team can give Jira tasks to an AI agent, for example "move the open bugs with the label frontend to the next sprint". A large API model does these tasks well. But each task sends the board data to an external service, and each task has a price.

A small open model can run on a GPU of the company. The data stays inside, and no API fee is necessary. But a small model without changes does these tasks badly. We asked these questions:

1. Can SFT and RL make a small local model good enough for Jira tasks?
2. Is the cost of SFT and RL too high?
3. Is the local model too slow for real use?
4. Does a model that learned only on a simulator also work on real Jira?

The research question of the project: can a small local model, with fine-tuning for one task, come near a large API model? The size of the model is not a variable. Thus we compare the method on six local models of three families, and we use the API models only as a reference point.

## Summary

- SFT gives the largest gain: the mean score of the six local models goes from 0.229 to 0.624. RL adds 0.036 more, to 0.660.
- The best local model is Qwen3.5-4B after SFT and RL: 0.770. Haiku 5.5 has 0.785. Sonnet 5.5 (0.945) and Opus 5.5 (0.980) stay far above all local models.
- SFT and RL of all six models took 280.4 hours on 2 × T4 GPU.
- A task takes 13.5 to 35.8 s on a T4 GPU. A Claude model needs 3.8 to 6.1 s.
- On real Jira, the trained models keep their score: the mean after RL is 0.708 on the simulator and 0.717 on real Jira, on the same 20 tasks.

## Models

We compare six open local models of three families. Four API models are only a reference point. The size of the model is not a variable of the project.

| Model | Family | Parameters | Weights | Date of download |
|---|---|---|---|---|
| Bielik 1.5B | Bielik v3 | 1.6B | [speakleash/Bielik-1.5B-v3.0-Instruct](https://huggingface.co/speakleash/Bielik-1.5B-v3.0-Instruct) | 2026-11-05 |
| Bielik 4.5B | Bielik v3 | 4.6B | [speakleash/Bielik-4.5B-v3.0-Instruct](https://huggingface.co/speakleash/Bielik-4.5B-v3.0-Instruct) | 2026-11-05 |
| Qwen3.5-2B | Qwen3.5 | 2B | [Qwen/Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) | 2026-11-05 |
| Qwen3.5-4B | Qwen3.5 | 4B (5B with the vision encoder) | [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) | 2026-11-05 |
| Gemma 4 E2B | Gemma 4 | 2.3B effective (5.1B with embeddings) | [google/gemma-4-E2B-it](https://huggingface.co/google/gemma-4-E2B-it) | 2026-11-05 |
| Gemma 4 E4B | Gemma 4 | 4.5B effective (8B with embeddings) | [google/gemma-4-E4B-it](https://huggingface.co/google/gemma-4-E4B-it) | 2026-11-05 |

| Model | Provider | Parameters | Access | Date of the test runs |
|---|---|---|---|---|
| Haiku 5.5 | Anthropic | not public | API | 2026-11-06 |
| Sonnet 5.5 | Anthropic | not public | API | 2026-11-06 |
| Opus 5.5 | Anthropic | not public | API | 2026-11-07 |
| Gemini 4 Argon | Google | not public | API | 2026-11-07 |

- All six local models have the Apache 2.0 license. The numbers of parameters come from the model cards.
- In 16 bits, the weights of Gemma 4 E4B with its embeddings need 16 GB, the full memory of one T4 GPU. Thus it runs on two GPUs, and its RL was slow.
- We froze the weights of the local models on the date of the download. All runs use these weights.
- All models use the same system prompt (`v3`) and the same limits. The local models use greedy generation on Kaggle T4 GPUs, in `float16`. The API models use temperature 0.

## System

```mermaid
flowchart LR
    I["Instruction<br/>(Polish)"] --> A["Agent loop"]
    A <-->|"messages,<br/>tool schemas"| M["Model"]
    A <-->|"tool calls<br/>and results"| S["MCP server<br/>(14 tools)"]
    S <--> J["Jira simulator<br/>or real Jira"]
    J -->|"board before<br/>and after"| V["Verifier"]
    A -->|final answer| V
    X["Expected result"] --> V
    V --> G["correct / correct refusal /<br/>incorrect"]
```

- The model gets an instruction in Polish and the schemas of 14 tools. The tools have the names, the schemas and the result format of `mcp-atlassian` 0.23.1, a real MCP server for Jira.
- The agent loop sends the tool calls to the server and gives the results back to the model. It stops at a final answer, or after 25 tool calls, or when the model repeats a call.
- For SFT, RL and the main test, the tools operate on a simulator of Jira. For the last test, the same agent loop uses the real server on a Jira Cloud site.
- The verifier compares the board before and after the task, and the final answer, with the expected result. It gives each task one grade. There is no partial credit.

## Data

All data is synthetic. There is no personal data. The boards of the three sets belong to different invented companies. No board, issue, person or instruction occurs in two sets.

| Set | Tasks | Boards | easy | multi_step | refusal |
|---|---|---|---|---|---|
| train | 1000 | 25 | 375 | 500 | 125 |
| validation | 120 | 3 | 45 | 60 | 15 |
| test | 200 | 5 | 72 | 103 | 25 |

- `easy`: the instruction gives the issue key, and the task has one operation.
- `multi_step`: the model must find the issue with a search, or the task has more than one operation.
- `refusal`: no tool can do the request, or the request is not clear. The correct answer is a refusal.

The team froze the test set at E1, before SFT and RL. All variants use the same 200 test tasks. SFT and RL use the train set. The validation set selects the best epoch of SFT and the best step of RL. The test set has no part in these choices.

`docs/TASKS.md` describes the data and the 8 categories of tasks.

## Method

```mermaid
flowchart LR
    B["Base model<br/>+ prompt"] -->|"E1: baseline"| T1["Test<br/>(200 tasks)"]
    B --> S["SFT<br/>(LoRA, correct examples)"]
    S -->|E2| T2["Test<br/>(200 tasks)"]
    S --> R["RL<br/>(LoRA, reward from the verifier)"]
    R -->|E3| T3["Test<br/>(200 tasks)"]
    R -->|E3| JR["Real Jira<br/>(20 tasks)"]
```

**Baseline (E1).** Each model does the test tasks with the prompt only, without changes to its weights.

**SFT (E2).** The reference solution of each train task runs in the agent loop and the simulator. Each run gives one conversation with real tool results. The model learns to give the same tool calls. The loss uses only the tokens of the model turns. A LoRA adapter (rank 16) learns, and the base weights do not change. Each run has 3 epochs. The epoch with the best validation score gives the adapter.

**RL (E3).** RL starts from the model after SFT and trains a new LoRA adapter. In each step, the model does 8 train tasks, each task 8 times, with temperature 1.0. The verifier gives the reward: 1 for a correct task, 0 for an incorrect task. The advantage of a sample is its reward minus the mean reward of its group (Dr. GRPO). The loss clips the change of each token (DAPO). Every 25 steps, the run measures the validation score. The best step gives the adapter.

All six models use the same settings in each phase. `docs/E2_REPORT.md` and `docs/E3_REPORT.md` give all settings. `docs/RL_METHODS.md` tells why we selected this RL method.

## Results

### Score before SFT, after SFT and after RL

![Score of each model before SFT, after SFT and after RL](../data/results/final/figures/1-score-by-stage.png)

| Model | Before SFT | After SFT | After RL | SFT change | RL change | SFT: new / lost | RL: new / lost | RL: p |
|---|---|---|---|---|---|---|---|---|
| Qwen3.5-4B | 0.440 | 0.705 | **0.770** | +0.265 | +0.065 | 61 / 8 | 16 / 3 | 4.4e-03 |
| Bielik 4.5B \* | 0.120 | 0.670 | **0.705** | +0.550 | +0.035 | 110 / 0 | 9 / 2 | 6.5e-02 |
| Gemma 4 E4B \*\* | 0.325 | 0.690 | **0.675** | +0.365 | -0.015 | 76 / 3 | 3 / 6 | 5.1e-01 |
| Qwen3.5-2B | 0.135 | 0.580 | **0.660** | +0.445 | +0.080 | 90 / 1 | 18 / 2 | 4.0e-04 |
| Gemma 4 E2B | 0.305 | 0.560 | **0.605** | +0.255 | +0.045 | 55 / 4 | 18 / 9 | 1.2e-01 |
| Bielik 1.5B | 0.050 | 0.540 | **0.545** | +0.490 | +0.005 | 98 / 0 | 9 / 8 | 1.0e+00 |

"New / lost" counts the test tasks that only the later stage solves, and the tasks that only the earlier stage solves. "p" is a paired test (McNemar, exact) of RL against SFT on the same 200 tasks. For SFT, p is below 1e-10 for all six models.

\* RL did not raise the validation score of Bielik 4.5B. By the rule of the selection, its result is the SFT model (0.670). The test used the last step.

\*\* The RL run of Gemma 4 E4B stopped after epoch 1. The validation score did not go up, and the run was very slow.

- SFT raises all six models, by 0.255 to 0.550. The mean goes from 0.229 to 0.624. SFT breaks at most 8 tasks that the base model solved.
- RL raises five of six models, by 0.005 to 0.080. The mean goes from 0.624 to 0.660. Only the gains of the two Qwen models are clearly above the noise (p < 0.005).
- The models with the lowest baseline gain the most from SFT: Bielik 4.5B goes from 0.120 to 0.670. After SFT, the order of the models is different from the order before SFT.
- After RL, Qwen3.5-4B (0.770) is 0.015 below Haiku 5.5 (0.785). This difference is 3 of 200 tasks.

**The best local model is Qwen3.5-4B after SFT and RL (0.770).** It has the highest test score of all local models and stages. The figure and the table of task types show it separately.

### Score by task type

![Score by task type](../data/results/final/figures/2-types-by-stage.png)

| Model or stage | easy | multi_step | refusal |
|---|---|---|---|
| Before SFT (mean of 6 local) | 0.410 | 0.084 | 0.307 |
| After SFT (mean of 6 local) | 0.873 | 0.385 | 0.893 |
| After RL (mean of 6 local) | 0.887 | 0.455 | 0.853 |
| Qwen3.5-4B after RL (best local) | 0.931 | 0.631 | 0.880 |
| Haiku 5.5 | 0.750 | 0.786 | 0.880 |
| Sonnet 5.5 | 0.986 | 0.913 | 0.960 |
| Opus 5.5 | 1.000 | 0.971 | 0.960 |
| Gemini 4 Argon | 0.986 | 0.971 | 1.000 |

- For `easy` and `refusal`, the local models after SFT are near the external models. For `easy`, the mean of the local models is above Haiku 5.5.
- `multi_step` stays the large gap: 0.455 for the local models against 0.786 to 0.971 for the external models. Most of the gain of RL (0.070) is in this type.
- RL lowers `refusal` from 0.893 to 0.853. Some models after RL do a task that they must refuse.
- The best local model, Qwen3.5-4B after RL, is above Haiku 5.5 in `easy` (0.931 against 0.750) and equal in `refusal` (0.880). In `multi_step`, it has 0.631 against 0.786.

### Score by category

![Score by category after RL](../data/results/final/figures/6-categories.png)

- `bulk` (a change of many issues) and `workflow` (more than one operation on one issue) are the weakest categories of all local models.
- Haiku 5.5 has 0.00 in `create`. It asks the user for the project key and does not read it from a tool. The local models after RL solve 0.60 to 0.84 of these tasks.

### Time and cost of use

![Time and cost on the simulator](../data/results/final/figures/3-quality-time-cost.png)

| Model | Score | Time of a task (s) | Tasks in one hour | Cost of 200 tasks (USD) | Cost of a correct task (cent) | SFT and RL (GPU h) |
|---|---|---|---|---|---|---|
| Bielik 1.5B after RL | 0.545 | 13.5 | 267 | 0.00 | 0.00 | 18.1 |
| Bielik 4.5B after RL | 0.705 | 33.1 | 109 | 0.00 | 0.00 | 32.5 |
| Qwen3.5-2B after RL | 0.660 | 18.8 | 191 | 0.00 | 0.00 | 40.6 |
| Qwen3.5-4B after RL | 0.770 | 35.1 | 103 | 0.00 | 0.00 | 71.8 |
| Gemma 4 E2B after RL | 0.605 | 18.5 | 195 | 0.00 | 0.00 | 34.2 |
| Gemma 4 E4B after RL | 0.675 | 35.8 | 101 | 0.00 | 0.00 | 83.2 \*\* |
| Haiku 5.5 | 0.785 | 3.8 | 947 | 0.16 | 0.10 | – |
| Sonnet 5.5 | 0.945 | 4.0 | 900 | 3.02 | 1.60 | – |
| Opus 5.5 | 0.980 | 6.1 | 590 | 4.93 | 2.52 | – |
| Gemini 4 Argon | 0.980 | 56.4 | 64 | 5.60 | 2.86 | – |

\*\* The RL run of Gemma 4 E4B stopped after epoch 1 of 3. The estimate for all 3 epochs is 113 hours of RL, or 124 hours of SFT and RL.

- The time of a task is the mean of the 200 test tasks: the generation of the model and the tool calls. "Tasks in one hour" is for one copy of the model, with one task after the other.
- The cost of an external model is the API price of its tokens. The local models have no API fee. They need a GPU, and the table does not give a price for it.
- A local model needs 2 to 9 times more time for a task than a Claude model. Gemini 4 Argon is slower than all local models.
- The API cost of the test tasks is low: 0.10 to 2.86 cent for a correct task.

### Cost of SFT and RL

![Time of SFT and RL and the change of the test score](../data/results/final/figures/4-training-hours.png)

| Model | SFT (h) | Best SFT epoch | SFT change | RL (h) | RL change | All (h) |
|---|---|---|---|---|---|---|
| Bielik 1.5B | 3.9 | 3 | +0.490 | 14.2 | +0.005 | 18.1 |
| Bielik 4.5B | 9.7 | 3 | +0.550 | 22.8 | +0.035 | 32.5 |
| Qwen3.5-2B | 13.2 | 1 | +0.445 | 27.4 | +0.080 | 40.6 |
| Qwen3.5-4B | 21.0 | 1 | +0.265 | 50.8 | +0.065 | 71.8 |
| Gemma 4 E2B | 7.2 | 1 | +0.255 | 27.0 | +0.045 | 34.2 |
| Gemma 4 E4B | 11.2 | 1 | +0.365 | 72.0 \*\* | -0.015 | 83.2 \*\* |

\*\* The RL run of Gemma 4 E4B stopped after epoch 1 of 3. The estimate for all 3 epochs is 113 hours of RL, or 124 hours of SFT and RL.

- The hours are the time of the runs that made the adapters, on 2 × T4 GPU. They include the validation, but not the test.
- SFT took 66.2 hours for all six models, and RL took 214.2 hours. RL took 76% of the time and gave a mean change of +0.036. SFT gave +0.395.
- For four models, the best SFT epoch is epoch 1 of 3. More epochs of SFT did not raise their validation score. After this limit of SFT, RL raised the test score of three of these four models.

### Real Jira

![Real Jira and the simulator on the same 20 tasks](../data/results/final/figures/5-sim-and-jira.png)

| Model | Base: sim | Base: Jira | SFT: sim | SFT: Jira | RL: sim | RL: Jira | Time of a task on Jira (s) |
|---|---|---|---|---|---|---|---|
| Bielik 1.5B | 0.10 | 0.05 | 0.70 | 0.75 | 0.75 | 0.75 | 17.3 |
| Bielik 4.5B | 0.10 | 0.10 | 0.70 | 0.65 | 0.75 | 0.80 | 36.2 |
| Qwen3.5-2B | 0.25 | 0.15 | 0.55 | 0.60 | 0.65 | 0.65 | 29.8 |
| Qwen3.5-4B | 0.55 | 0.45 | 0.80 | 0.75 | 0.80 | 0.85 | 39.6 |
| Gemma 4 E2B | 0.30 | 0.25 | 0.50 | 0.50 | 0.55 | 0.50 | 30.0 |
| Gemma 4 E4B | 0.35 | 0.30 | 0.75 | 0.75 | 0.75 | 0.75 | 38.8 |
| Haiku 5.5 | 0.70 | 0.75 | | | | | 9.3 |
| Sonnet 5.5 | 0.95 | 0.95 | | | | | 10.3 |
| Opus 5.5 | 0.95 | 0.95 | | | | | 11.6 |
| Gemini 4 Argon | 1.00 | 0.95 | | | | | 25.0 |

The local models learned only on the simulator. For the last test, all models did 20 of the 40 tasks of one test board on a Jira Cloud site, through the real server `mcp-atlassian` 0.23.1. The time of a task is for the model after RL, or for the external model.

- The mean of the six local models is the same on the two systems after SFT (0.667 and 0.667) and after RL (0.708 and 0.717).
- Before SFT, the mean on real Jira is lower: 0.217 against 0.275. The base models react more to small differences, for example other ids and another order of the tools.
- On real Jira, Qwen3.5-4B after RL (0.85) is above Haiku 5.5 (0.75) and below the other external models (0.95).
- One task is 0.05 of the score. A difference of 1 to 3 tasks is noise. `docs/E3_REPORT_REAL_JIRA.md` gives the paired tests.

## Error analysis

The main problem after SFT and RL is to find the issue when the instruction does not give its key. The test set has 77 tasks with an issue key and 123 tasks without a key.

| Model | Key: SFT | Key: RL | No key: SFT | No key: RL | No key: failed after RL | of these: all searches empty | of these: issue found, wrong result |
|---|---|---|---|---|---|---|---|
| Bielik 1.5B | 0.81 | 0.81 | 0.37 | 0.38 | 76 | 19 | 40 |
| Bielik 4.5B | 0.90 | 0.90 | 0.53 | 0.59 | 51 | 20 | 23 |
| Qwen3.5-2B | 0.83 | 0.87 | 0.42 | 0.53 | 58 | 16 | 32 |
| Qwen3.5-4B | 0.95 | 0.95 | 0.55 | 0.66 | 42 | 11 | 24 |
| Gemma 4 E2B | 0.88 | 0.87 | 0.36 | 0.44 | 69 | 22 | 38 |
| Gemma 4 E4B | 0.96 | 0.94 | 0.52 | 0.51 | 60 | 22 | 25 |

- With an issue key, the models solve 0.81 to 0.96 of the tasks. Without a key, they solve 0.38 to 0.66 after RL.
- RL raises the tasks without a key for five models. The tasks with a key change little.

Before SFT, the local models made up project keys and transition ids, asked the user for an issue key, or did not call a tool. SFT removed most of these errors. After RL, these errors stay:

- The model searches the topic word in the summary, not in the labels. Then a list or a bulk change takes the wrong issues.
- After an empty search, the model repeats the same search. It does not try another form of the Polish word.
- The model adds words of the request to a comment, for example "Dziękuję!", or it puts the comment text into the worklog.
- The model replaces all labels of an issue with the new label.
- On real Jira, the server refuses `status` in the fields of an update. Some models then read the transitions and use the id. Others stop or report a wrong status.

The reports of each run in `data/results/` give the reason of each failed task.

## Conclusions

1. **Good enough?** Partly. The best local model (0.770) is near Haiku 5.5 (0.785), and above it on real Jira. It solves almost all `easy` and `refusal` tasks. For tasks with more than one step, it is far below Sonnet 5.5 and Opus 5.5.
2. **Cost of SFT and RL?** One model takes 18.1 to 83.2 hours on 2 × T4 GPU. SFT alone takes 3.9 to 21.0 hours and gives most of the gain. RL costs about three times more than SFT, but it gives a gain that SFT cannot give. For four models, more epochs of SFT did not help after epoch 1. RL then raised three of them, by 0.045 to 0.080, mostly in `multi_step` tasks. RL learns from the result of the task, not from examples. Thus it can teach the model what SFT does not show.
3. **Too slow?** A task takes 13.5 to 35.8 s on a T4 GPU, 2 to 9 times longer than with a Claude model. For one person who sends a request, this time is acceptable. For many users, the team needs more GPUs.
4. **Works on real Jira?** Yes. After SFT and RL, the score on real Jira is the same as on the simulator, on the same tasks.

The API cost of the external models was low in this test: at most 5.60 USD for 200 tasks. Thus the main reason for a local model is the data: the board stays inside the company. The cost is a reason only for a very large number of tasks.

## Limits

- The test set has 200 tasks. A difference of a few tasks is noise. The test on real Jira has only 20 tasks.
- The validation score after SFT and RL is higher than the test score for each model. The train and validation tasks come from one process, and the test tasks come from another.
- The RL run of Gemma 4 E4B stopped after epoch 1, so its RL result is not complete.
- The times of the local models come from Kaggle T4 GPUs and `transformers`, with one task at a time. A faster GPU or a server for batch generation can make them shorter.
- All tasks are synthetic and in Polish. The test does not show the result on the data of a real company.

## Sources of the numbers

`python -m src.final_comparison` makes all tables and figures of the results in this report. It writes `data/results/final/results_final.csv` and `data/results/final/figures/`. The script reads these files:

| File | Content |
|---|---|
| `data/results/baseline/results_baseline.csv` | baseline of all ten models: score, time, tokens, cost |
| `data/results/sft/results_sft.csv` | local models before and after SFT, paired test |
| `data/results/rl/results_rl.csv` | local models after RL, hours of RL, error counts |
| `data/results/real_jira/results_real_jira.csv` | the 20 tasks on the simulator and on real Jira |
| `status.json` of each SFT run in `jobs/runs/` | hours of SFT (no table above has them) |
| `data/tasks/*/expected.json`, `data/tasks/test/queries.json` | the counts of the data sets and of the tasks with a key |

The script stops if two tables have different values for the same model and stage. The settings of the method come from the configs of the runs and from the reports of E2 and E3. The data of the models comes from `docs/MODELS.md` and from the records of the runs.

The milestone reports give more detail: `docs/E1_REPORT_CORRECTED.md`, `docs/E2_REPORT.md`, `docs/E3_REPORT.md` and `docs/E3_REPORT_REAL_JIRA.md`.
