# Comparison of the simulator and real Jira

This file compares five local models on 20 test tasks of the board `test-data`: on the simulator and on a real Jira Cloud site. Each model runs before SFT, after SFT and after RL. All numbers are in `results_real_jira.csv`. The script `src/jira_comparison.py` makes the CSV file and the figures from the `results.jsonl` files of the runs.

Gemma 4 E4B is not complete. Its RL adapter is not ready, so it has no run on real Jira yet.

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
| Gemma 4 E4B | in progress | | | | | |
| Mean of 5 models | 0.26 | 0.20 | 0.65 | 0.65 | 0.70 | 0.71 |

- After SFT and after RL, the mean score on real Jira is the same as on the simulator.
- Before SFT, the score on real Jira is 0.06 lower. Four of the five base models lose 1 or 2 tasks.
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

- 17 of 300 grades are different: 8 of 100 before SFT and 9 of 200 after SFT or RL.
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

- The time of a task is the time of the agent: the generation of the model and the tool calls. The reset and the snapshots are in a separate column.
- After RL, a task on real Jira takes 6 to 16 s more than on the simulator. Each tool call is a request to Jira through the server process.
- The reset and the two snapshots take 6 to 11 s for each task. The simulator does not need them.
- The runs on the simulator and on Jira are different Kaggle jobs with T4 GPUs. A base model with many loops makes the time less stable.

## Conclusion

- The models learned only on the simulator. On real Jira, they keep the full gain of SFT and of RL.
- The simulator is a correct model of real Jira for these tasks. After SFT and RL, the mean score is the same on the two systems.
- The best model on real Jira is Qwen3.5-4B after RL (0.85). Bielik 4.5B after RL is second (0.80).
