# E3: RL with rewards

## Goal

After SFT, the six local models had a test score of 0.540 to 0.705. The main errors were the search for an issue without its key and the tasks with more than one operation. In E3, we train each SFT model further with RL: the model does train tasks, and a program gives a reward for a correct result. Then we measure it again on the same frozen test set of 200 tasks. The prompt, the greedy generation and the limits are the same as in E1 and E2. Greedy generation always takes the token with the highest probability, so the result does not depend on random samples.

## Method

```mermaid
flowchart LR
    T["Train tasks<br/>(8 in each step)"] --> G["8 samples of each task<br/>(agent loop and simulator)"]
    G --> V["Verifier<br/>(reward 1 or 0)"]
    V --> A["Advantage<br/>(reward minus group mean)"]
    A --> L["Update of the LoRA adapter<br/>(clipped loss on the model turns)"]
    L --> G
    L --> S["Validation score<br/>every 25 steps"]
    S --> B["Best step"]
    B --> X["Test<br/>(200 tasks)"]
```

RL starts from the model after SFT. The weights of the SFT adapter are merged into the base weights, and RL trains a new LoRA adapter on these weights. At the start, the new adapter changes nothing. For the test, the evaluation merges the SFT adapter and then the RL adapter into the base weights.

1. Each step takes 8 train tasks. The model does each task 8 times in the agent loop and the simulator, with temperature 1.0.
2. The verifier compares the final board and the answer with the expected result. The reward is 1 for a correct task and 0 for an incorrect task.
3. A write on the board in a refusal task gives -0.2. The reward checks the answers to questions strictly: a list of candidates gets 0.
4. The advantage of a sample is its reward minus the mean reward of its group of 8 (Dr. GRPO). A group with equal rewards gives no signal, so the update skips it.
5. The loss uses only the tokens of the model turns, not the prompt and not the tool results. For each token, the ratio compares its probability after the update with its probability in the sample. The loss clips this ratio to 0.8 and 1.28 (DAPO), so one update cannot change a token too much. The upper limit is higher than in PPO (1.2), so a rare token of a correct sample can grow faster. The loss has no KL term, which pulls the model back to the SFT model. Only the clip and the small `learning_rate` keep the changes small.
6. At step 0 and every 25 steps, the run measures the score on the validation set with greedy generation. The step with the best score gives the final adapter. The test set has no part in this choice.

| Setting | Value |
|---|---|
| Train tasks | 962, the same as in SFT |
| Validation tasks | 120 |
| Epochs | 3. Epochs 2 and 3 skip the tasks that a full group solved before. |
| Samples in each step | 8 tasks × 8 samples = 64 |
| Reward | 1 or 0, -0.2 for a write in a refusal task |
| LoRA | new adapter, rank 16, alpha 32, the linear layers of the attention and the MLP blocks |
| Learning rate | 1e-5, constant, AdamW |
| Hardware | 2 × T4 GPU on Kaggle, `float16` |

All six models use the same settings and the same train tasks. Two extra runs tested `learning_rate` 3e-5 on Bielik 1.5B and Qwen3.5-2B. The validation score did not improve, so all models kept 1e-5.

The samples of Bielik and Qwen come from vLLM on one GPU, and the trainer uses the other GPU. Gemma 4 E2B also uses vLLM (variant `v1b`). Gemma 4 E4B does not fit into vLLM on one T4, so it uses `transformers` on both GPUs.

A Kaggle job stops after 12 hours. Thus the run saves a checkpoint after each step, and the next job continues from it. One run took 4 to 11 jobs and 14 to 72 GPU hours (2 × T4), without the evaluation. The team stopped the run of Gemma 4 E4B after epoch 1 (note \*\*).

## Results

### Score before SFT, after SFT and after RL

![Score before SFT, after SFT and after RL](../data/results/rl/figures/1-before-after.png)

| Model | Before SFT | After SFT | After RL | Change by RL | GPU hours of RL | Adapter of the test |
|---|---|---|---|---|---|---|
| Qwen3.5-4B | 0.440 | 0.705 | **0.770** | +0.065 | 50.8 | step 150 |
| Bielik 4.5B \* | 0.120 | 0.670 | **0.705** | +0.035 | 22.8 | step 161 |
| Gemma 4 E4B \*\* | 0.325 | 0.690 | **0.675** | -0.015 | 72.0 \*\* | step 25 |
| Qwen3.5-2B | 0.135 | 0.580 | **0.660** | +0.080 | 27.4 | step 175 |
| Gemma 4 E2B | 0.305 | 0.560 | **0.605** | +0.045 | 27.0 | step 196 |
| Bielik 1.5B | 0.050 | 0.540 | **0.545** | +0.005 | 14.2 | step 150 |

\* RL did not raise the validation score of Bielik 4.5B: its best step is step 0, the SFT model. The test uses the last step (161). By the rule of the selection, the result of Bielik 4.5B is the SFT model (0.670).

\*\* Only epoch 1 (121 steps) and 4 steps of epoch 2: 125 steps of RL. The team stopped the run after epoch 1 for these reasons:

- The validation score did not go up (0.900 to 0.908).
- The training was very slow on the limited compute resources (2 × T4 GPU, about 30 GPU hours each week for one account). One step took 0.5 GPU hours in epoch 1 and 0.9 GPU hours in epoch 2. The estimated time for all 3 epochs is 113 GPU hours (about 169 steps).
- Nine CUDA errors (illegal memory access) stopped the jobs. After each error, a new attempt started from the last checkpoint. One error lost 15 steps.

- RL raises the test score of five of the six models, but much less than SFT: +0.005 to +0.080. The score of Gemma 4 E4B goes down by 0.015.
- A paired test on the same 200 tasks gives p < 0.005 for Qwen3.5-2B and Qwen3.5-4B. For Bielik 4.5B (p = 0.065) and Gemma 4 E2B (p = 0.12), the change is near the limit. For Bielik 1.5B and Gemma 4 E4B (p = 0.51), it is noise.
- RL breaks few tasks: 2 to 9 of the tasks that the SFT model solved.
- Qwen3.5-4B is the best local model after RL. It is the only local model above 0.75.

### Score by task type and category

![Score by task type before SFT, after SFT and after RL](../data/results/rl/figures/2-types-before-after.png)

![Score by category after RL](../data/results/rl/figures/3-categories-after.png)

- Most of the gain is in `multi_step`: 59 of the 73 tasks that the six models solve only after RL. Qwen3.5-4B goes from 0.495 to 0.631 and Qwen3.5-2B from 0.330 to 0.456.
- The gain comes from the tasks without an issue key in the instruction. The tasks with an issue key change by at most 3 tasks for each model.
- `easy` changes by at most 3 of 72 tasks.
- `refusal` goes down for Gemma 4 E2B (from 0.96 to 0.80), Gemma 4 E4B (from 0.96 to 0.88) and Qwen3.5-4B (from 0.92 to 0.88).
- `bulk` (0.10 to 0.45) and `workflow` (0.35 to 0.60) stay the weakest categories.

### Comparison with the external models

| Model | Score | Task time (s) | Cost (USD) |
|---|---|---|---|
| Opus 5.5 | 0.980 | 1219 | 4.93 |
| Gemini 4 Argon | 0.980 | 11276 | 5.60 |
| Sonnet 5.5 | 0.945 | 806 | 3.02 |
| Haiku 5.5 | 0.785 | 757 | 0.16 |
| Qwen3.5-4B + SFT + RL | 0.770 | 7015 | local |
| Bielik 4.5B + SFT + RL \* | 0.705 | 6613 | local |
| Qwen3.5-2B + SFT + RL | 0.660 | 3759 | local |

- After SFT, the gap between Qwen3.5-4B and Haiku 5.5 was 0.08. After RL, it is 0.015. A paired test finds no difference between Qwen3.5-4B after RL and Haiku 5.5 (p = 0.79).
- In the `create` and `log` categories, Qwen3.5-4B after RL is better than Haiku 5.5. In `refusal`, both models have 0.88.
- Sonnet 5.5, Opus 5.5 and Argon stay far above the local models.
- On a T4 GPU, the local models need 3 to 9 times more task time than Opus 5.5, Sonnet 5.5 and Haiku 5.5. They have no token cost.

### Validation and test

![Validation score and test score after RL](../data/results/rl/figures/4-validation-and-test.png)

![Validation score during RL](../data/results/rl/figures/5-validation-during-rl.png)

The validation score after RL (0.825 to 0.958) is higher than the test score for each model, by 0.14 to 0.31. The cause is the same as in E2: the train and validation tasks come from one generation process, and the test tasks come from another.

For four models, the best validation score comes from epoch 2 or epoch 3. For Qwen3.5-2B, the score goes down in epoch 1 (from 0.917 to 0.883) and then goes up to 0.942 at step 175. Thus RL needs more than one epoch on these tasks. For Gemma 4 E4B, the score stays between 0.900 and 0.908 for all 125 steps. The team stopped this run after epoch 1 (note \*\*).

The validation set of 120 tasks is small for the choice of a step. Bielik 4.5B has a lower validation score after RL (0.842 against 0.858), but a higher test score (0.705 against 0.670).

## Main errors after RL

- The model searches the topic word in the summary, not in the labels, or it uses no topic filter. Then a list, a count or a bulk change takes wrong issues.
- After an empty search, the model repeats the same search until the loop rule. It does not try a shorter stem, another word or the label.
- The model adds extra words to a comment, for example "Dziękuję!", or it puts the comment text into the worklog.
- The model replaces all labels of an issue with the new label.
- The model searches a user with a nickname or an inflected form of the first name, finds nobody and fails.

These errors are the same types as after SFT, but there are fewer of them. The number of failed tasks with only empty searches goes down for five of the six models. For Gemma 4 E4B, it goes up from 20 to 22, and the stops by the loop rule go up from 6 to 13 tasks. The reports of each model in `data/results/rl/` have the reason of each failed task. `data/results/rl/report-all-rl-comparison.md` has all tables of the comparison.
