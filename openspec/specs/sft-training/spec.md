# sft-training Specification

## Purpose
The SFT run trains a LoRA adapter on the reference solutions of the train tasks. It gives the start weights for the evaluation of E2 and for RL, for each model family of the model layer.

## Requirements

### Requirement: Config of an SFT run
An SFT run SHALL start from a YAML config with the sections `model`, `agent` and `sft`. Each key that the config does not give SHALL get its default. An unknown key SHALL stop the run before the model loads. The run SHALL record the full config with the defaults. The split `test` SHALL not be allowed. `model.thinking: true` SHALL stop the run, because the reference solutions have no thinking text.

#### Scenario: Defaults
- **WHEN** the config gives only the model family, the model path and `sft.max_sample_tokens`
- **THEN** the run uses 3 epochs, LoRA rank 16 and alpha 32, the learning rate 1e-4 with a cosine schedule, and 16 conversations in each step

#### Scenario: Typo in a key
- **WHEN** the config has the key `sft.epoch`
- **THEN** the run stops before the model loads with an error that names the key

#### Scenario: Test split
- **WHEN** the config gives `sft.split: test` or `sft.eval_split: test`
- **THEN** the run stops before the model loads

### Requirement: Samples from the reference solutions
Each sample SHALL be the conversation of one task. The run SHALL make it with the agent loop, the tools, the simulator and the system prompt of the evaluation. Each reference call SHALL be one model turn, and the reference answer SHALL be the last model turn. The chat template and the tool-call format of the model family SHALL render the conversation. The grade of each replayed task SHALL be correct, else the run SHALL stop before the first step.

#### Scenario: Task with three calls
- **WHEN** the reference solution has three calls and an answer
- **THEN** the sample has four model turns and three tool results from the simulator

#### Scenario: Wrong reference solution
- **WHEN** the replay of a train task gets the grade `incorrect`
- **THEN** the run stops before the first step with an error that names the task

### Requirement: Loss on the model tokens
The loss SHALL use only the tokens of the model turns. The system prompt, the instruction, the tool results and the template tokens around a turn SHALL not count. The tokens of a model turn SHALL include the token that ends the generation of this turn. The loss of a step SHALL be the mean over all model tokens of the step.

#### Scenario: Tool result
- **WHEN** a sample has a tool result between two model turns
- **THEN** the tokens of the tool result do not count in the loss

#### Scenario: End of a turn
- **WHEN** a model turn ends with a tool call
- **THEN** the loss includes the token that stops the generation after this call

### Requirement: Ignored tasks
The run SHALL ignore the tasks of `sft.ignore_tasks`. The default list SHALL have 38 train tasks and 4 validation tasks, and it SHALL be the same for all models. An ignored task SHALL not give a sample for the loss. The task score of the validation SHALL still include it. An id that is not in the train or validation split SHALL stop the run before the model loads.

#### Scenario: Default list
- **WHEN** the config does not give `sft.ignore_tasks`
- **THEN** the run trains on 962 train tasks and measures the validation loss on 116 tasks

#### Scenario: Unknown id
- **WHEN** `sft.ignore_tasks` has the id `train-9999`
- **THEN** the run stops before the model loads with an error that names the id

### Requirement: Length check before the first step
Before the first step, the run SHALL compute the length of each sample for the loss. A sample longer than `sft.max_sample_tokens` SHALL stop the run before the first step. The error SHALL name each such task. After the first step, the length of a sample SHALL not stop the run.

#### Scenario: Sample too long
- **WHEN** a train sample has 7500 tokens and `sft.max_sample_tokens` is 7168
- **THEN** the run stops before the first step with an error that names the task

#### Scenario: Out of memory in a step
- **WHEN** one sample of a step runs out of GPU memory
- **THEN** the step continues without this sample, and the records show it

### Requirement: Update on two GPUs
With two GPUs, the run SHALL keep one model copy on each GPU. Each copy SHALL compute the gradients of about one half of the tokens of a step. The update SHALL use the sum of the gradients of both copies. After each update, both copies SHALL have the same LoRA weights. With one GPU or no GPU, the run SHALL use one copy.

#### Scenario: Same weights after a step
- **WHEN** a step with two copies ends
- **THEN** the largest difference of the LoRA weights of the two copies is 0, and the records show it

### Requirement: Validation
The run SHALL compute the loss on the validation samples every `sft.eval_loss_every` steps and at the end of each epoch. With `sft.eval_score: true`, the run SHALL also do all validation tasks after each epoch, with greedy decoding, the agent loop and the verifier. The score SHALL be the share of the grades `correct` and `correct_refusal`.

#### Scenario: Score after an epoch
- **WHEN** an epoch ends and `sft.eval_score` is true
- **THEN** the records have the validation loss and the score on the 120 validation tasks for this epoch

#### Scenario: Score off
- **WHEN** `sft.eval_score` is false
- **THEN** the run computes only the validation loss

### Requirement: Best adapter
At the end of each epoch, the run SHALL keep the adapter of the best epoch in the folder `best/`. The best epoch SHALL have the highest validation score. If two epochs have the same score, the lower validation loss SHALL decide. Without a score, it SHALL have the lowest validation loss. The folder `final/` SHALL have the adapter of the last epoch. Each adapter folder SHALL name its epoch and its validation results.

#### Scenario: Earlier epoch is better
- **WHEN** epoch 2 has the score 0.60 and epoch 3 has the score 0.55
- **THEN** `best/` has the adapter of epoch 2, and `final/` has the adapter of epoch 3

### Requirement: Checkpoints and continuation
The run SHALL save a checkpoint with the adapter, the optimizer state, the epoch and the position in the task order at the end of each epoch. It SHALL also save one at `sft.deadline_hours`, and then stop with the status `deadline`. A run with `--resume` SHALL continue from the last checkpoint. A config that differs from the checkpoint, except in the length of the run, SHALL stop the run before the first step.

#### Scenario: Stop and continue
- **WHEN** a job stops at the deadline in epoch 2 and the next job starts with `--resume`
- **THEN** the next job continues epoch 2 at the saved position with the saved optimizer state

#### Scenario: Changed learning rate
- **WHEN** the config of the next job has another `sft.learning_rate`
- **THEN** the run stops before the first step with an error that names the key

### Requirement: Records of a run
The output folder SHALL get only small files: `run.json`, `metrics.jsonl`, `status.json` and the adapters. `run.json` SHALL record the config, the commit, the versions of the packages, the model data and the statistics of the samples. `metrics.jsonl` SHALL have one line for each step and for each validation. The run SHALL not end with an error code, so that Kaggle keeps the output, and `status.json` SHALL show the error.

#### Scenario: Statistics of the samples
- **WHEN** the run starts
- **THEN** `run.json` has the number of samples, the ignored tasks, and the length of the longest sample of each split

#### Scenario: Error in a step
- **WHEN** an error stops the run in epoch 2
- **THEN** the exit code is 0, `status.json` has the status `error` and the message
