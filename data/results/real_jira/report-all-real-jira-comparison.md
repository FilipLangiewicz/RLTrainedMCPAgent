# Comparison of the simulator and real Jira

This file compares six local models on 20 test tasks of the board `test-data`: on the simulator and on a real Jira Cloud site. Each model runs before SFT, after SFT and after RL. All numbers are in `results_real_jira.csv`. As in the baseline, the column `group` tells a local model (`local`) from a reference model (`external`). The script `src/jira_comparison.py` makes the CSV file and the figures from the `results.jsonl` files of the runs.

## How to read the score

The model gets 1 point for a task with the grade `correct` or `correct_refusal`. It gets 0 points for the grade `incorrect`. The score is the sum of the points divided by 20.

- "Simulator" is the result of the same model on the same 20 tasks in the runs of the SFT and RL reports. The script takes these tasks from the full runs of 200 tasks.
- "Real Jira" is the result of a new run on the Jira project `DATA` with the tool server `mcp-atlassian` 0.23.1.
- The prompt, the adapters, the limits and the verifier are the same. The tool list comes from the real server, in its own order.
- Each Jira run is one Kaggle job for each model: the base model, `sft-v1` and `rl-v1`, one after the other.

## Score on the simulator and on real Jira

![Score on the simulator and on real Jira](figures/1-sim-and-jira.png)

| Model | Base: simulator | Base: Jira | SFT: simulator | SFT: Jira | RL: simulator | RL: Jira |
|---|---|---|---|---|---|---|
| Gemma 4 E2B | 0.30 | 0.25 | 0.50 | 0.50 | 0.55 | 0.50 |
| Bielik 1.5B | 0.10 | 0.05 | 0.70 | 0.75 | 0.75 | 0.75 |
| Qwen3.5-2B | 0.25 | 0.15 | 0.55 | 0.60 | 0.65 | 0.65 |
| Qwen3.5-4B | 0.55 | 0.45 | 0.80 | 0.75 | 0.80 | 0.85 |
| Bielik 4.5B | 0.10 | 0.10 | 0.70 | 0.65 | 0.75 | 0.80 |
| Gemma 4 E4B | 0.35 | 0.30 | 0.75 | 0.75 | 0.75 | 0.75 |
| Mean of 6 models | 0.28 | 0.22 | 0.67 | 0.67 | 0.71 | 0.72 |

- After SFT and after RL, the mean score on real Jira is the same as on the simulator.
- Before SFT, the score on real Jira is 0.06 lower. Five of the six base models lose 1 or 2 tasks.
- The gain of SFT on real Jira is +0.25 to +0.70. The gain of RL on real Jira is 0.00 to +0.15, the same order as on the simulator.
- A change of one task is 0.05. With 20 tasks, a difference of 1 to 3 tasks is noise.

## Tasks with a different grade

A task has a different grade when the model solves it on one system only.

| Model | Base: only simulator | Base: only Jira | SFT: only simulator | SFT: only Jira | RL: only simulator | RL: only Jira | p (RL) |
|---|---|---|---|---|---|---|---|
| Gemma 4 E2B | 1 | 0 | 0 | 0 | 1 | 0 | 1.0 |
| Bielik 1.5B | 1 | 0 | 0 | 1 | 1 | 1 | 1.0 |
| Qwen3.5-2B | 2 | 0 | 0 | 1 | 0 | 0 | 1.0 |
| Qwen3.5-4B | 3 | 1 | 1 | 0 | 0 | 1 | 1.0 |
| Bielik 4.5B | 0 | 0 | 1 | 0 | 0 | 1 | 1.0 |
| Gemma 4 E4B | 1 | 0 | 1 | 1 | 0 | 0 | 1.0 |

- 20 of 360 grades are different: 9 of 120 before SFT and 11 of 240 after SFT or RL.
- The column `p` is the result of a paired test (McNemar, exact, two-sided) on the two counts of RL. All values of `p` in the CSV file, also for the base and SFT runs, are 0.5 or higher.
- The models after SFT and RL keep their grade better than the base models. The base models react more to small changes of the input, for example other ids and another order of the tools.

## Score by task type after RL

| Model | `easy` simulator | `easy` Jira | `multi_step` simulator | `multi_step` Jira | `refusal` simulator | `refusal` Jira |
|---|---|---|---|---|---|---|
| Gemma 4 E2B | 0.71 | 0.57 | 0.40 | 0.40 | 0.67 | 0.67 |
| Bielik 1.5B | 0.86 | 0.86 | 0.60 | 0.60 | 1.00 | 1.00 |
| Qwen3.5-2B | 0.86 | 0.86 | 0.40 | 0.40 | 1.00 | 1.00 |
| Qwen3.5-4B | 1.00 | 1.00 | 0.60 | 0.70 | 1.00 | 1.00 |
| Bielik 4.5B | 1.00 | 1.00 | 0.60 | 0.70 | 0.67 | 0.67 |
| Gemma 4 E4B | 1.00 | 1.00 | 0.50 | 0.50 | 1.00 | 1.00 |

The selection has 7 `easy`, 10 `multi_step` and 3 `refusal` tasks. One `easy` task is 0.14, one `multi_step` task is 0.10 and one `refusal` task is 0.33.

## Time of a task

![Time of a task after RL](figures/2-time-after-rl.png)

The values are the mean time of a task in seconds.

| Model | Base: simulator | Base: Jira | SFT: simulator | SFT: Jira | RL: simulator | RL: Jira | Reset and snapshots on Jira |
|---|---|---|---|---|---|---|---|
| Gemma 4 E2B | 9.8 | 11.1 | 12.7 | 20.7 | 15.8 | 30.0 | 6.6 to 7.1 |
| Bielik 1.5B | 17.2 | 16.1 | 9.5 | 15.9 | 11.7 | 17.3 | 8.8 to 11.0 |
| Qwen3.5-2B | 21.5 | 45.7 | 12.1 | 16.9 | 13.5 | 29.8 | 7.5 to 8.1 |
| Qwen3.5-4B | 55.8 | 43.6 | 27.3 | 32.3 | 29.8 | 39.6 | 6.0 to 6.6 |
| Bielik 4.5B | 48.9 | 96.2 | 28.4 | 34.7 | 27.0 | 36.2 | 8.8 to 9.2 |
| Gemma 4 E4B | 16.3 | 17.6 | 31.8 | 36.3 | 37.7 | 38.8 | 7.4 to 9.0 |

- The time of a task is the time of the agent: the generation of the model and the tool calls. The reset and the snapshots are in a separate column.
- After RL, a task on real Jira takes 1 to 16 s more than on the simulator. Each tool call is a request to Jira through the server process.
- The reset and the two snapshots take 6 to 11 s for each task. The simulator does not need them.
- The runs on the simulator and on Jira are different Kaggle jobs with T4 GPUs. A base model with many loops makes the time less stable.

## Reference models

The reference models of the baseline ran on the same 20 tasks on real Jira (job 333): Haiku 5.5, Sonnet 5.5, Opus 5.5 and Gemini 4 Argon. The settings are the settings of job 35. They run in a private benchmark task of Kaggle, because only this kind of job has the model proxy. The numbers are in `results_real_jira.csv`, in the rows with the group `external`. These models have no SFT and no RL, so their values are in the `base_` columns.

![Local models after RL and reference models on real Jira](figures/3-local-and-reference.png)

| Model | Simulator | Real Jira | Time of a task: simulator (s) | Time of a task: Jira (s) | Cost: simulator (USD) | Cost: Jira (USD) |
|---|---|---|---|---|---|---|
| Haiku 5.5 | 0.70 | 0.75 | 3.5 | 9.3 | 0.01 | 0.05 |
| Sonnet 5.5 | 0.95 | 0.95 | 4.0 | 10.3 | 0.30 | 0.88 |
| Opus 5.5 | 0.95 | 0.95 | 5.5 | 11.6 | 0.41 | 1.81 |
| Gemini 4 Argon | 1.00 | 0.95 | 40.9 | 25.0 | 0.51 | 0.97 |
| Qwen3.5-4B after RL (local) | 0.80 | 0.85 | 29.8 | 39.6 | 0 | 0 |

- The reference models also keep their score on real Jira. One task of Haiku 5.5 and one task of Argon change the grade.
- The best local model (Qwen3.5-4B after RL, 0.85) is between Haiku 5.5 (0.75) and Sonnet 5.5 (0.95).
- All four reference models fail test-154. Sonnet 5.5 and Opus 5.5 write "? Thank you!" of the request into the comment, and Argon writes "?". Haiku 5.5 makes no call and asks for the project key.
- A task of a Claude model takes 9 to 12 s on real Jira, and a task of Argon takes 25 s. A task of a local model after RL takes 17 to 40 s on a T4 GPU.
- The reset and the snapshots take 4 to 8 s for each task. These values are not in the time of a task.
- The cost on real Jira is 1.9 to 4.5 times the cost on the simulator, with almost the same number of tokens.
- For the three Claude models, 89% to 93% of the input tokens came from the cache of the service on the simulator. On real Jira, only 21% to 29% did. A probable reason: the real server gives a new order of the default of the argument `fields` at each start. Thus the tool list of a task is different from the tool list of the task before.
- Argon has the same part of cached tokens on the two systems (44% and 43%). The data does not show why its cost is 1.9 times higher.
- The cost comes from the free quota of the model proxy of Kaggle: 3.72 USD for all four models and a test on 3 tasks.

## Conclusion

- The models learned only on the simulator. On real Jira, they keep the full gain of SFT and of RL.
- The simulator is a correct model of real Jira for these tasks. After SFT and RL, the mean score is the same on the two systems.
- The best model on real Jira is Qwen3.5-4B after RL (0.85). Bielik 4.5B after RL is second (0.80).
- Gemma 4 E4B gets 0.75 after SFT and after RL on the two systems. On real Jira, its RL adapter gives the same grade as `sft-v1` in all 20 tasks.
