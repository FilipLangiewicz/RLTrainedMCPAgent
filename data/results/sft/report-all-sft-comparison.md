# Comparison before and after SFT

This file compares six local models on the frozen test set of 200 tasks, before and after SFT. All runs use the prompt `v3`, `float16`, greedy decoding and the same hard limits. All numbers are in `results_sft.csv`. The script `src/sft_comparison.py` makes the CSV file and the figures from the `results.jsonl` files of the runs.

## How to read the score

The model gets 1 point for a task with the grade `correct` or `correct_refusal`. It gets 0 points for the grade `incorrect`. The score is the sum of the points divided by the number of tasks.

- "Before SFT" is the baseline of the model with no training.
- "After SFT" is the same model with the LoRA adapter of its best epoch. The best epoch has the highest score on the 120 validation tasks. The test tasks have no part in this choice.
- The SFT settings are the same for all models: 962 train tasks, 3 epochs, LoRA rank 16, learning rate 1e-4. These are the default settings (variant `v1` of idm-pro-038).

## Score before and after SFT

![Score before and after SFT](figures/1-before-after.png)

| Model | Before SFT | After SFT | Change | Solved only after | Solved only before | p |
|---|---|---|---|---|---|---|
| Bielik 1.5B | 0.050 | 0.540 | +0.490 | 98 | 0 | 6.3e-30 |
| Bielik 4.5B | 0.120 | 0.670 | +0.550 | 110 | 0 | 1.5e-33 |
| Qwen3.5-2B | 0.135 | 0.580 | +0.445 | 90 | 1 | 7.4e-26 |
| Qwen3.5-4B | 0.440 | 0.705 | +0.265 | 61 | 8 | 3.2e-11 |
| Gemma 4 E2B | 0.305 | 0.560 | +0.255 | 55 | 4 | 1.7e-12 |
| Gemma 4 E4B | 0.325 | 0.690 | +0.365 | 76 | 3 | 2.7e-19 |

- "Solved only after" counts the tasks that the model solves after SFT, but not before. "Solved only before" counts the reverse.
- The column `p` is the result of a paired test (McNemar, exact, two-sided) on these two counts. A small `p` tells that the change is not noise.
- All six changes are far above the noise. SFT breaks at most 8 of the 200 tasks that the baseline solved.

The baselines of the two Qwen models are not the values of E1 (0.120 and 0.265). In E1, the generation of Qwen3.5 did not stop at the end of a turn. Qwen3.5 has no generation config, and its config gives only `<|endoftext|>` as the end token. After its tool call, the model wrote a false turn of the user and a false answer, and the parser lost the tool call. Commit `33731cd` fixes this error. Jobs 134 and 136 measure the baselines again with the fix. The other four models have the same end tokens before and after the fix (job 148).

## Score by task type

![Score by task type before and after SFT](figures/2-types-before-after.png)

| Model | `easy` before | `easy` after | `multi_step` before | `multi_step` after | `refusal` before | `refusal` after |
|---|---|---|---|---|---|---|
| Bielik 1.5B | 0.139 | 0.764 | 0.000 | 0.301 | 0.000 | 0.880 |
| Bielik 4.5B | 0.319 | 0.889 | 0.010 | 0.476 | 0.000 | 0.840 |
| Qwen3.5-2B | 0.264 | 0.861 | 0.049 | 0.330 | 0.120 | 0.800 |
| Qwen3.5-4B | 0.722 | 0.931 | 0.291 | 0.495 | 0.240 | 0.920 |
| Gemma 4 E2B | 0.458 | 0.819 | 0.058 | 0.282 | 0.880 | 0.960 |
| Gemma 4 E4B | 0.556 | 0.972 | 0.097 | 0.427 | 0.600 | 0.960 |

- After SFT, all models solve most `easy` tasks (0.76 to 0.97) and most `refusal` tasks (0.80 to 0.96).
- `multi_step` stays the weak type (0.28 to 0.50). These tasks need a search for the issue or more than one operation.

## Score by category after SFT

![Score by category after SFT](figures/3-categories-after.png)

| Model | `bulk` | `create` | `log` | `query` | `refusal` | `sprint` | `update` | `workflow` |
|---|---|---|---|---|---|---|---|---|
| Bielik 1.5B | 0.200 | 0.600 | 0.440 | 0.533 | 0.880 | 0.560 | 0.433 | 0.650 |
| Bielik 4.5B | 0.200 | 0.760 | 0.680 | 0.733 | 0.840 | 0.680 | 0.767 | 0.550 |
| Qwen3.5-2B | 0.300 | 0.600 | 0.640 | 0.567 | 0.800 | 0.560 | 0.767 | 0.250 |
| Qwen3.5-4B | 0.300 | 0.720 | 0.800 | 0.733 | 0.920 | 0.680 | 0.900 | 0.400 |
| Gemma 4 E2B | 0.100 | 0.520 | 0.640 | 0.600 | 0.960 | 0.640 | 0.567 | 0.300 |
| Gemma 4 E4B | 0.250 | 0.840 | 0.720 | 0.767 | 0.960 | 0.720 | 0.733 | 0.350 |

- `create` was 0.000 to 0.080 before SFT for all models. After SFT, it is 0.52 to 0.84.
- `bulk` (0.10 to 0.30) and `workflow` (0.25 to 0.65) stay the weakest categories.

## Validation and test

![Validation score and test score after SFT](figures/4-validation-and-test.png)

| Model | Best epoch | Validation (120) | Test (200) | Loops before | Loops after | No call before | No call after | Task time before (s) | Task time after (s) |
|---|---|---|---|---|---|---|---|---|---|
| Bielik 1.5B | 3 | 0.817 | 0.540 | 15 | 25 | 4 | 20 | 3618 | 2423 |
| Bielik 4.5B | 3 | 0.858 | 0.670 | 28 | 23 | 16 | 11 | 11851 | 5483 |
| Qwen3.5-2B | 1 | 0.917 | 0.580 | 94 | 29 | 11 | 9 | 5755 | 2885 |
| Qwen3.5-4B | 1 | 0.917 | 0.705 | 50 | 13 | 11 | 9 | 10760 | 6223 |
| Gemma 4 E2B | 1 | 0.783 | 0.560 | 0 | 11 | 75 | 15 | 1818 | 2970 |
| Gemma 4 E4B | 1 | 0.900 | 0.690 | 0 | 6 | 73 | 13 | 2998 | 5489 |

- "Loops" counts the tasks that stop at 3 equal calls in a row. "No call" counts the tasks with no tool call. A correct refusal also has no call.
- The test score is 0.19 to 0.34 lower than the validation score for each model. A control job (110) gave the same validation score with `src.evaluate` as the SFT run. Thus the difference does not come from the evaluation.
- The difference comes from the task sets. The train and validation tasks come from one process, and the test tasks come from another process:
  - In 91% of the train text searches, the search word is in the instruction in the same form. In the test, this is true for 74%. In Polish, the word of the instruction often has another form than the summary.
  - The train solutions find the project with `jira_get_agile_boards` first. The models use this step also when the instruction gives the issue key.
- The validation score does not separate the models well. Qwen3.5-2B and Qwen3.5-4B both have 0.917, with different failed tasks. On the test, Qwen3.5-4B solves 33 tasks that Qwen3.5-2B does not solve, and the reverse is true for 8 tasks.
- For four models, epoch 1 is the best epoch. Epochs 2 and 3 change their validation score by at most 3 tasks of 120.

## Errors after SFT

The counts come from the digests of the tool calls of the test runs (jobs 112, 140, 142 and 144).

| Model | Tasks with an issue key (77) | Tasks without a key (123) | All searches empty | Issue found, wrong change | Stop by a loop rule |
|---|---|---|---|---|---|
| Bielik 1.5B | 62 | 46 | 24 | 40 | 27 |
| Bielik 4.5B | 69 | 65 | 25 | 20 | 23 |
| Qwen3.5-2B | 64 | 52 | 25 | 30 | 30 |
| Qwen3.5-4B | 73 | 68 | n/a | n/a | 13 |
| Gemma 4 E2B | 68 | 44 | 27 | 34 | 11 |
| Gemma 4 E4B | 74 | 64 | 20 | 25 | 6 |

- "All searches empty" counts the failed tasks without an issue key in which each text search found no issue.
- "Issue found, wrong change" counts the failed tasks without an issue key in which a search found issues, but the final board is not correct. Examples: the value `High` in place of `Highest`, a search for a `bulk` task that is too wide, or an unknown tool such as `jira_add_label`.
- The test run of Qwen3.5-4B has no digest yet. Its first two columns come from `results.jsonl`.

## Main points

- SFT improves each of the six models on the same test set. The improvement is between +0.255 and +0.550, and each change is far above the noise.
- The best model after SFT is Qwen3.5-4B (0.705). Gemma 4 E4B (0.690) and Bielik 4.5B (0.670) are near it. The difference between these three models is in the noise.
- The models with a weak baseline gain the most. Most of their gain comes from the format of the tool calls and from the refusals.
- After SFT, the larger model of each family has the better test score. The gap is large for Qwen (0.580 and 0.705) and Bielik (0.540 and 0.670).
- The main open problems are the search for an issue without its key and the tasks with many issues (`bulk`). They are the targets for RL in E3.
