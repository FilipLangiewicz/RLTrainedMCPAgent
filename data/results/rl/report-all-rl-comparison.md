# Comparison before and after RL

This file compares six local models on the frozen test set of 200 tasks: before SFT, after SFT and after RL. All runs use the prompt `v3`, `float16`, greedy generation and the same hard limits. All numbers are in `results_rl.csv`. The script `src/rl_comparison.py` makes the CSV file and the figures from the `results.jsonl` files of the runs and from the records of the RL jobs.

The team stopped the RL run of Gemma 4 E4B after epoch 1. Its rows have the note \*\*, which gives the reasons.

## How to read the score

The model gets 1 point for a task with the grade `correct` or `correct_refusal`. It gets 0 points for the grade `incorrect`. The score is the sum of the points divided by the number of tasks.

- "Before SFT" and "After SFT" are the runs of `report-all-sft-comparison.md` in `data/results/sft/`.
- "After RL" is the model after SFT and RL. The RL adapter is the adapter `best/`: the step with the highest validation score during RL. The test tasks have no part in this choice.
- For Bielik 4.5B, the best validation score is the score at step 0, before RL. Thus its test uses the adapter `final/` of the last step.
- The RL settings are the same for all models: GRPO with the DAPO loss, a group of 8 samples for each task and 3 epochs on 962 train tasks. Gemma 4 E4B did only epoch 1 (note \*\*).
- The reward is 1 for a correct task and 0 for an incorrect task. A write on the board in a refusal task gives -0.2. A new LoRA adapter (rank 16, `learning_rate` 1e-5) learns on the weights with the merged SFT adapter.
- Gemma 4 E2B uses the variant `v1b`: the same method, with the engine vLLM for the samples. The other models use the variant `v1a`.

## Score before SFT, after SFT and after RL

![Score before SFT, after SFT and after RL](figures/1-before-after.png)

| Model | Before SFT | After SFT | After RL | Change by RL | GPU hours of RL | Solved only after RL | Solved only after SFT | p |
|---|---|---|---|---|---|---|---|---|
| Bielik 1.5B | 0.050 | 0.540 | 0.545 | +0.005 | 14.2 | 9 | 8 | 1.0e+00 |
| Bielik 4.5B \* | 0.120 | 0.670 | 0.705 | +0.035 | 22.8 | 9 | 2 | 6.5e-02 |
| Qwen3.5-2B | 0.135 | 0.580 | 0.660 | +0.080 | 27.4 | 18 | 2 | 4.0e-04 |
| Qwen3.5-4B | 0.440 | 0.705 | 0.770 | +0.065 | 50.8 | 16 | 3 | 4.4e-03 |
| Gemma 4 E2B | 0.305 | 0.560 | 0.605 | +0.045 | 27.0 | 18 | 9 | 1.2e-01 |
| Gemma 4 E4B \*\* | 0.325 | 0.690 | 0.675 | -0.015 | 72.0 \*\* | 3 | 6 | 5.1e-01 |

- \* The adapter `final/` (step 161). The validation did not select it: by the rule of the selection, the result of Bielik 4.5B is the SFT model (0.670).
- \*\* Only epoch 1 (121 steps) and 4 steps of epoch 2: 125 steps of RL. The team stopped the run after epoch 1 for these reasons:
  - The validation score did not go up (0.900 to 0.908).
  - The training was very slow on the limited compute resources (2 × T4 GPU, about 30 GPU hours each week for one account). One step took 0.5 GPU hours in epoch 1 and 0.9 GPU hours in epoch 2. The estimated time for all 3 epochs is 113 GPU hours (about 169 steps).
  - Nine CUDA errors (illegal memory access) stopped the jobs. After each error, a new attempt started from the last checkpoint. One error lost 15 steps.
- "Solved only after RL" counts the tasks that the model solves after RL, but not after SFT. "Solved only after SFT" counts the reverse.
- The column `p` is the result of a paired test (McNemar, exact, two-sided) on these two counts.
- "GPU hours of RL" is the time of all jobs of the selected RL run on 2 T4 GPUs. It does not include the evaluation and the variants that the team did not select.
- RL improves the score of five of the six models. The change is +0.005 to +0.080, much smaller than the change by SFT (+0.255 to +0.550). The score of Gemma 4 E4B goes down by 0.015.
- For Qwen3.5-2B and Qwen3.5-4B, the change is above the noise (p < 0.005). For Bielik 4.5B (p = 0.065) and Gemma 4 E2B (p = 0.12), it is near the limit. For Bielik 1.5B and Gemma 4 E4B, it is noise.

## Score by task type

![Score by task type before SFT, after SFT and after RL](figures/2-types-before-after.png)

| Model | `easy` SFT | `easy` RL | `multi_step` SFT | `multi_step` RL | `refusal` SFT | `refusal` RL |
|---|---|---|---|---|---|---|
| Bielik 1.5B | 0.764 | 0.764 | 0.301 | 0.311 | 0.880 | 0.880 |
| Bielik 4.5B | 0.889 | 0.917 | 0.476 | 0.524 | 0.840 | 0.840 |
| Qwen3.5-2B | 0.861 | 0.889 | 0.330 | 0.456 | 0.800 | 0.840 |
| Qwen3.5-4B | 0.931 | 0.931 | 0.495 | 0.631 | 0.920 | 0.880 |
| Gemma 4 E2B | 0.819 | 0.861 | 0.282 | 0.379 | 0.960 | 0.800 |
| Gemma 4 E4B | 0.972 | 0.958 | 0.427 | 0.427 | 0.960 | 0.880 |

- Most of the gain is in `multi_step`: 59 of the 73 tasks that the six models solve only after RL.
- `refusal` goes down for Gemma 4 E2B (from 0.96 to 0.80), Gemma 4 E4B (from 0.96 to 0.88) and Qwen3.5-4B (from 0.92 to 0.88). Of the 30 tasks that the models lose, 9 are `refusal` tasks.
- The six models solve 55 different tasks only after RL. Of these tasks, 40 change for one model only.
- Three tasks change for three models: `test-113` (an assignee, a status and a comment for one issue), `test-126` (the hours of a label in the current sprint) and `test-189` (a new assignee for all issues of a person).

## Score by category after RL

![Score by category after RL](figures/3-categories-after.png)

The value in brackets is the change against SFT.

| Model | `bulk` | `create` | `log` | `query` | `refusal` | `sprint` | `update` | `workflow` |
|---|---|---|---|---|---|---|---|---|
| Bielik 1.5B | 0.250 (+0.05) | 0.600 (+0.00) | 0.480 (+0.04) | 0.533 (+0.00) | 0.880 (+0.00) | 0.440 (-0.12) | 0.567 (+0.13) | 0.550 (-0.10) |
| Bielik 4.5B | 0.300 (+0.10) | 0.840 (+0.08) | 0.720 (+0.04) | 0.733 (+0.00) | 0.840 (+0.00) | 0.680 (+0.00) | 0.800 (+0.03) | 0.600 (+0.05) |
| Qwen3.5-2B | 0.350 (+0.05) | 0.680 (+0.08) | 0.680 (+0.04) | 0.700 (+0.13) | 0.840 (+0.04) | 0.680 (+0.12) | 0.800 (+0.03) | 0.400 (+0.15) |
| Qwen3.5-4B | 0.450 (+0.15) | 0.800 (+0.08) | 0.840 (+0.04) | 0.833 (+0.10) | 0.880 (-0.04) | 0.680 (+0.00) | 0.967 (+0.07) | 0.550 (+0.15) |
| Gemma 4 E2B | 0.100 (+0.00) | 0.600 (+0.08) | 0.640 (+0.00) | 0.733 (+0.13) | 0.800 (-0.16) | 0.720 (+0.08) | 0.700 (+0.13) | 0.350 (+0.05) |
| Gemma 4 E4B | 0.300 (+0.05) | 0.840 (+0.00) | 0.720 (+0.00) | 0.733 (-0.03) | 0.880 (-0.08) | 0.680 (-0.04) | 0.700 (-0.03) | 0.400 (+0.05) |

- `update`, `query` and `create` go up for most models. For Gemma 4 E4B, four categories go down by at most 0.08.
- `bulk` (0.10 to 0.45) and `workflow` (0.35 to 0.60) stay the weakest categories, also after RL.

## Validation and test

![Validation score and test score after RL](figures/4-validation-and-test.png)

| Model | Variant | Adapter of the test | RL steps | GPU hours | Validation SFT | Validation RL | Test RL | Loops SFT | Loops RL | No call SFT | No call RL | Task time SFT (s) | Task time RL (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bielik 1.5B | `v1a` | `best/` (step 150) | 188 | 14.2 | 0.817 | 0.858 | 0.545 | 25 | 28 | 20 | 15 | 2423 | 2707 |
| Bielik 4.5B | `v1a` | `final/` (step 161) | 161 | 22.8 | 0.858 | 0.842 | 0.705 | 23 | 16 | 11 | 12 | 5483 | 6613 |
| Qwen3.5-2B | `v1a` | `best/` (step 175) | 190 | 27.4 | 0.917 | 0.933 | 0.660 | 29 | 21 | 9 | 11 | 2885 | 3759 |
| Qwen3.5-4B | `v1a` | `best/` (step 150) | 167 | 50.8 | 0.917 | 0.958 | 0.770 | 13 | 11 | 9 | 9 | 6223 | 7015 |
| Gemma 4 E2B | `v1b` | `best/` (step 196) | 196 | 27.0 | 0.783 | 0.825 | 0.605 | 11 | 11 | 15 | 16 | 2970 | 3701 |
| Gemma 4 E4B | `v1a` | `best/` (step 25) | 125 \*\* | 72.0 | 0.900 | 0.908 | 0.675 | 6 | 13 | 13 | 10 | 5489 | 7161 |

- "Validation SFT" and "Validation RL" use the same procedure: the SFT validation score on 120 tasks.
- "GPU hours" is the sum of the time of the RL jobs on 2 T4 GPUs, without the evaluation. For Gemma 4 E4B, job 171 lost its steps after a CUDA error, and its record has no time.
- The test time goes up by 12% to 31%, because the models do more steps in each task after RL.
- Gemma 4 E4B has more loops after RL: 13 tasks, against 6 tasks after SFT.
- Bielik 4.5B has a lower validation score after RL, but a higher test score. A validation set of 120 tasks cannot select a step with this precision.

![Validation score during RL](figures/5-validation-during-rl.png)

- The validation score during RL comes from the RL jobs: greedy samples on the 120 validation tasks. The procedure is not the same as the SFT validation score, so the values can differ by a few tasks.
- Epoch 1 ends at step 121. For Bielik 1.5B, Qwen3.5-2B, Qwen3.5-4B and Gemma 4 E2B, the best validation score comes from epoch 2 or epoch 3.
- For Qwen3.5-2B, the score goes down in epoch 1 (from 0.917 to 0.883) and then goes up to 0.942 at step 175.
- For Gemma 4 E4B, the score stays between 0.900 and 0.908 for all 125 steps. Step 125 has the same score as step 25, so `best/` stays step 25. The team stopped the run after this validation.

## Errors after RL

The counts come from the digests of the tool calls of the test runs (jobs 112, 140, 142, 144, 152, 251, 269 and 279).

| Model | Tasks with an issue key (77), SFT | RL | Tasks without a key (123), SFT | RL | All searches empty, SFT | RL | Issue found, wrong change, SFT | RL | Stop by a loop rule, SFT | RL |
|---|---|---|---|---|---|---|---|---|---|---|
| Bielik 1.5B | 62 | 62 | 46 | 47 | 24 | 19 | 39 | 40 | 27 | 29 |
| Bielik 4.5B | 69 | 69 | 65 | 72 | 25 | 20 | 21 | 23 | 23 | 16 |
| Qwen3.5-2B | 64 | 67 | 52 | 65 | 25 | 16 | 33 | 32 | 30 | 21 |
| Qwen3.5-4B | 73 | 73 | 68 | 81 | 19 | 11 | 28 | 24 | 13 | 11 |
| Gemma 4 E2B | 68 | 67 | 44 | 54 | 27 | 22 | 32 | 38 | 11 | 11 |
| Gemma 4 E4B | 74 | 72 | 64 | 63 | 20 | 22 | 26 | 25 | 6 | 15 |

- The two columns of the issue key count the correct tasks. The other columns count the failed tasks.
- "All searches empty" counts the failed tasks without an issue key in which each search found no issue.
- "Issue found, wrong change" counts the other failed tasks without an issue key in which a search found issues.
- The script counts the SFT runs and the RL runs with the same rule. In the column "Issue found, wrong change", the SFT values differ by 1 to 3 tasks from `report-all-sft-comparison.md`, because that report used another rule.
- For the five models with a gain, most of the gain comes from the tasks without an issue key: +1 to +13 tasks. The tasks with an issue key change by at most 3.
- The number of failed tasks with only empty searches goes down for five models. For Gemma 4 E4B, it goes up from 20 to 22.
- The reports of each model in `data/results/rl/` give the reason of each failed task after RL.

## Main points

- RL improves the test score of five of the six models, but much less than SFT. The improvement is between +0.005 and +0.080.
- Gemma 4 E4B did not improve in epoch 1: validation from 0.900 to 0.908, test from 0.690 to 0.675 (noise, p = 0.51). The 125 steps took 72 GPU hours, so the team stopped the run (note \*\*).
- For Bielik 4.5B, RL did not improve the validation score, so the selection rule keeps the SFT model (note \* above).
- The Qwen models gain the most: Qwen3.5-2B +0.080 and Qwen3.5-4B +0.065. Both changes are above the noise.
- The best model after RL is Qwen3.5-4B (0.770). It is the only local model above 0.75.
- The gain comes from `multi_step` tasks and from the tasks without an issue key. The search for an issue was the main error after SFT.
- Three models lose `refusal` tasks after RL. Gemma 4 E2B loses 4 of 25, Gemma 4 E4B loses 2 of 25 and Qwen3.5-4B loses 2 of 25.
- The best validation score of four models comes from epoch 2 or epoch 3. Thus RL needs more than one epoch on these tasks.
