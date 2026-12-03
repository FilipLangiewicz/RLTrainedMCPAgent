# Proposal

## Why

E2 needs the score of each model before and after fine-tuning on examples of correct solutions (issue idm-pro-037). The repository can evaluate a model with a LoRA adapter, but it has no code that trains an adapter from the reference solutions of the train set.

## What Changes

- Add an SFT run: `python -m src.rl.sft <config.yaml> --output <folder> [--resume <folder>]`. It trains a LoRA adapter on the train split for each model of the families `qwen3.5`, `gemma4` and `bielik`.
- An SFT sample is the full conversation of one task. The run makes it from the reference solution of the task:
  - the reference calls go through the agent loop and the simulator of the evaluation, one call in each turn;
  - the chat template of the family renders the conversation;
  - the loss uses only the tokens of the model turns.
- The run ignores a fixed list of tasks for all models: 38 train tasks and 4 validation tasks. Their samples are too long for the backward pass of the larger models on a T4.
- The run checks the length of all samples before the first step. A sample that is too long stops the run at the start, not during the training.
- The run trains on two GPUs with one model copy on each GPU (data parallel).
- During an epoch, the run measures the loss on the validation samples. After each epoch, it can do the 120 validation tasks with the agent loop and the verifier. The best epoch gives the adapter for the evaluation on the test set.
- The run saves a checkpoint after each epoch and at the time limit of a Kaggle session. The next job continues from it.
- The defaults: 3 epochs, LoRA rank 16 and alpha 32, learning rate 1e-4 with a cosine schedule and a warmup of 3%, 16 conversations in each step, the mean loss over the model tokens, no thinking mode.
- The train and validation solutions use `return_fields` in each `jira_update_issue` call (commit `9876a92`). The spec of the task set records this rule.

Out of scope:

- The selection of the SFT settings (idm-pro-038), the training of the six models (idm-pro-039 to idm-pro-045) and the comparison of the results (idm-pro-046). `jobs/JOBS.md` and `docs/WORKLOG.md` record this research work.
- A change of the evaluation. It already runs a model with an adapter (`model.adapters`).
- A change of the RL code. The SFT run uses its parts, but the behavior of an RL run does not change.
- Several tool calls in one turn, and other variants of the data.
- The access of other Kaggle accounts to the private model weights.

## Capabilities

### New Capabilities

- `sft-training`: the supervised training of a LoRA adapter on the reference solutions of the train tasks. It covers the samples, the ignored tasks, the length check, the update on two GPUs, the validation, the checkpoints and the records of a run.

### Modified Capabilities

- `task-set`: the solutions of the train and validation splits use short results of `jira_update_issue`.

## Impact

- New code: `src/rl/sft.py`.
- New tests in `tests/test_rl.py` for the parts that do not need a GPU.
- No change of `src/rl/train.py`, `src/rl/policy.py`, `src/rl/tokens.py` and the evaluation, except small changes that let the SFT run use their parts.
- Kaggle jobs in `jobs/runs/`: smoke tests of the six models on the GPU.
- The lock does not change.
