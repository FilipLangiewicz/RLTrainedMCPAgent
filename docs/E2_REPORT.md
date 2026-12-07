# E2: Supervised fine-tuning (SFT)

## Goal

Before training, the six local models solved 5% to 44% of the test tasks. The external models solved 79% to 98%. In E2, we train each local model on correct examples (SFT). Then we measure it again on the same frozen test set of 200 tasks, with the same prompt, the same greedy decoding and the same limits. The test tasks are separate from the training data. No board, person or instruction of the test set occurs in the train or validation tasks.

## Method

```mermaid
flowchart LR
    T["Train tasks<br/>(reference solutions)"] --> R["Replay in the<br/>agent loop and simulator"]
    R --> C["Conversations<br/>(one tool call per model turn)"]
    C --> L["LoRA training<br/>(loss on the model turns)"]
    L --> E["Adapter after<br/>each epoch"]
    V["Validation tasks"] --> S["Validation loss<br/>and score"]
    E --> S
    S --> B["Best epoch"]
    B --> X["Test<br/>(200 tasks)"]
```

Before the training, both team members reviewed all 1120 train and validation tasks. The review corrected 11 instructions.

1. The reference solution of each train task runs again in the agent loop and the simulator. Thus each example has the real tool results and the same format as a real run.
2. Each reference call is one turn of the model. The loss uses only the tokens of the model turns, not the prompt and not the tool results.
3. The training adds a LoRA adapter to the model. The weights of the base model do not change.
4. After each epoch, the run measures the loss and the score on the validation set. The epoch with the best validation score gives the final adapter. The test set has no part in this choice.

| Setting | Value |
|---|---|
| Train tasks | 962 |
| Validation tasks | 116 |
| Epochs | 3 |
| LoRA rank | 16 |
| Learning rate | 1e-4, short warmup, cosine decay |
| Conversations in each update | 16 |
| Hardware | 2 × T4 GPU on Kaggle, `float16` |

All six models use the same settings and the same train tasks. A run of 3 epochs took from about 4 hours (Bielik 1.5B) to about 22 hours (Qwen3.5-4B, in two Kaggle jobs). This time includes the validation score after each epoch.

We set these values before the training and did not tune them. The validation set selects only the best epoch.

The adapter covers the linear layers of the attention and the MLP blocks, with alpha 32. It has 11 to 50 million parameters, 0.4% to 1.3% of the model. In Qwen3.5, three of four layers use linear attention. In these layers, the adapter covers only the MLP block.

We did not quantize the models. The base weights stay in 16 bits and do not change. They use `float16`, because the T4 has no `bfloat16`.

## Results

### Score before and after SFT

![Score before and after SFT](../data/results/sft/figures/1-before-after.png)

| Model | Before SFT | After SFT | Change | Best epoch |
|---|---|---|---|---|
| Qwen3.5-4B | 0.440 | **0.705** | +0.265 | 1 |
| Gemma 4 E4B | 0.325 | **0.690** | +0.365 | 1 |
| Bielik 4.5B | 0.120 | **0.670** | +0.550 | 3 |
| Qwen3.5-2B | 0.135 | **0.580** | +0.445 | 1 |
| Gemma 4 E2B | 0.305 | **0.560** | +0.255 | 1 |
| Bielik 1.5B | 0.050 | **0.540** | +0.490 | 3 |

- SFT improves each model. A paired test on the same 200 tasks gives p < 1e-10 for each model.
- SFT breaks very few tasks: at most 8 of the tasks that the baseline solved.
- The models with the weakest baseline gain the most. Most of this gain comes from the correct format of the tool calls and from the correct refusals.
- In each family, the larger model is better after SFT.

### Score by task type and category

![Score by task type before and after SFT](../data/results/sft/figures/2-types-before-after.png)

![Score by category after SFT](../data/results/sft/figures/3-categories-after.png)

- `easy` tasks: 0.76 to 0.97 after SFT. `refusal` tasks: 0.80 to 0.96.
- `multi_step` stays the weak type: 0.28 to 0.50.
- `create` was 0.00 to 0.08 for all models before SFT. After SFT, it is 0.52 to 0.84.
- `bulk` (many issues of a filter) and `workflow` (many operations in one task) stay the weakest categories.

### Comparison with the external models

| Model | Score | Task time (s) | Cost (USD) |
|---|---|---|---|
| Opus 5.5 | 0.980 | 1219 | 4.93 |
| Gemini 4 Argon | 0.980 | 11276 | 5.60 |
| Sonnet 5.5 | 0.945 | 806 | 3.02 |
| Haiku 5.5 | 0.785 | 757 | 0.16 |
| Qwen3.5-4B + SFT | 0.705 | 6223 | local |
| Gemma 4 E4B + SFT | 0.690 | 5489 | local |
| Bielik 4.5B + SFT | 0.670 | 5483 | local |

- Before SFT, the gap between the best local model (Qwen3.5-4B, 0.440) and Haiku 5.5 was 0.345. After SFT, it is 0.08. A paired test does not find a significant difference between Qwen3.5-4B after SFT and Haiku 5.5 (p = 0.06).
- In the `create` and `refusal` categories, the best local models are better than Haiku 5.5.
- Sonnet 5.5, Opus 5.5 and Argon stay far above the local models.
- On a T4 GPU, the local models need 4 to 8 times more task time than Opus 5.5, Sonnet 5.5 and Haiku 5.5. They have no token cost.

### Validation and test

![Validation score and test score after SFT](../data/results/sft/figures/4-validation-and-test.png)

The validation score (0.78 to 0.92) is higher than the test score for each model. The train and validation tasks come from one generation process, and the test tasks come from another. For example, in the train tasks the search word usually occurs in the instruction in the same form as in the issue. In the test tasks, the Polish word often has another form. A control run gave the same validation score with the normal evaluation, so the difference does not come from the evaluation code.

For four models, epoch 1 has the best validation score. Epochs 2 and 3 change the validation score by at most a few tasks, so the models learn the task format in the first epoch.

## Main errors after SFT

- The model searches the name of a label in the summary, not in the labels. It then finds no issue or wrong issues.
- After an empty search, the model repeats the same search, or it refuses. It does not try another form of the Polish word or the English word.
- The model replaces all labels of an issue with the new label.
- The model searches a user with a short or inflected form of the first name, finds nobody and refuses.
- The model puts the text of a comment into the worklog, so the comment is missing.

These errors are the targets for RL in E3. The reports of each model in `data/results/sft/` have the reason of each failed task.
