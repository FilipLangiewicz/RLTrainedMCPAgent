# Design

## Context

See `proposal.md` for the reasons. The repository already has most parts of an SFT run:

| Part | Where | State |
|---|---|---|
| Agent loop, tools, simulator, verifier | `src/agent.py`, `src/tools.py`, `src/verifier.py` | used by the evaluation |
| Chat format of each family | `src/models.py` (`Family.prepare`, `format_calls`, `parse`) | used by the evaluation and RL |
| Token ids and the mask of the model tokens of a conversation | `src/rl/tokens.py` (`conversation_tokens`) | written for SFT, not used yet |
| Trainer model: fp16 weights, LoRA, PLE table of Gemma 4 in CPU memory, log-probabilities in chunks | `src/rl/policy.py` (`Policy`) | used by RL |
| Two model copies, sum of gradients, sync of the LoRA weights | `src/rl/train.py` (`Updater`, `split_samples`) | used by RL |
| Memory check, records, checkpoints, `--resume`, deadline | `src/rl/train.py`, `src/rl/checkpoint.py` | used by RL |
| Greedy rollouts with the verifier on two GPUs | `src/rl/engines.py` (`TransformersEngine`), `src/rl/rollouts.py` | used by the RL validation |
| Evaluation of a model with an adapter | `model.adapters` in `src/models.py` | used by the evaluation |

Constraints:

- A Kaggle session has two T4 GPUs (15 GB each), about 30 GB of RAM and a limit of 12 hours.
- The system prompt with the tools has 5197 tokens for Qwen3.5, 4419 for Gemma 4 and 4018 for Bielik (compact tool list). Thus each sample starts long.
- The test split is frozen. The train and validation solutions changed on 2026-12-03: each `jira_update_issue` call has `return_fields` (commit `9876a92`).

## Goals / Non-Goals

**Goals:**

- One SFT run trains one model. The same code works for the six models and the three families.
- The samples are the same conversations that the model sees in the evaluation, token for token.
- All models train on the same set of tasks.
- A run never loses hours of work: a length problem stops it at the start, and the deadline saves a checkpoint.

**Non-Goals:**

- New parts of the model layer, the evaluation or the RL run.
- Packing of several conversations into one sequence. Each sample is one conversation.
- A choice of the best settings. Issue idm-pro-038 does it with this code.

## Decisions

### Decision 1: Own loop on the parts of `src/rl`, not `SFTTrainer` of TRL

The SFT run is a short loop in `src/rl/sft.py`. It uses `Policy`, `conversation_tokens`, the records, the memory check and the checkpoints of `src/rl`.

```mermaid
flowchart LR
    S["solutions.json<br/>(train, validation)"] --> R["Replay: agent loop<br/>+ simulator"]
    R --> M["messages<br/>(as in the evaluation)"]
    M --> T["conversation_tokens<br/>(family template)"]
    T --> X["ids + mask"]
    X --> L["Length check<br/>(before step 1)"]
    L --> P["Policy copy on GPU 0<br/>Policy copy on GPU 1"]
    P --> U["Sum of gradients,<br/>AdamW, sync"]
    U --> V["Validation: loss<br/>and task score"]
    V --> A["best/ and final/<br/>adapters"]
    A --> E["Evaluation on the test set<br/>(model.adapters)"]
```

Reasons:

- `Policy` already solves the problems of our models on a T4: the PLE table of Gemma 4 in CPU memory, the log-probabilities in chunks of 256 positions (vocabularies up to 262k tokens), the SDPA fix for GQA and the two copies with shared PLE tables.
- `SFTTrainer` renders the conversations with its own code. Bielik has its own format of tool calls and tool results in `Family.prepare`. The SFT samples must have the same tokens as the evaluation and the RL rollouts.
- RL starts from the SFT adapter. The same LoRA settings and the same token path make the two stages agree.

Alternative: `SFTTrainer` with ready `input_ids` and `labels`. It needs less loop code, but it does not have the PLE offload, the chunks of the logits or the two copies. The risk of an OOM error with Gemma 4 E4B is high.

### Decision 2: Samples from a replay of the reference solutions

For each task, a scripted model of the trained family gives `family.format_calls([call])` for each reference call, and then the reference answer. The agent loop parses each output, runs the call on a new copy of the board and adds the tool result. Thus the messages and the tool schemas are the same as in the evaluation. The run keeps the messages and the tool list of the replay and calls `conversation_tokens`.

- One reference call is one model turn (decision of the team). The model sees the result of each write before the next write.
- The run checks the grade of each replay. A wrong grade stops the run before the first step, because a wrong sample teaches a wrong behavior.
- The replay of all 1120 train and validation tasks takes about 2 minutes on a CPU. Thus the run makes the samples at each start and stores no sample files.

A check with the cached tokenizers of the three families showed:

- the tokens of the generation prompt of each turn are a prefix of the tokens of the full conversation;
- the mask of each model turn ends with the token that stops the generation: `<|im_end|>` (Qwen3.5, Bielik), `<|tool_response>` after a call and `<turn|>` after an answer (Gemma 4).

The mask also includes the newline after `<|im_end|>` and `<turn|>`. The generation stops before this token, so it has no effect at inference. A test with the real tokenizers keeps these facts true.

### Decision 3: One fixed list of ignored tasks

The default of `sft.ignore_tasks` is a list of 38 train tasks and 4 validation tasks in `src/rl/sft.py`. A comment gives its source. The list comes from a measurement with the tokenizers of the pinned weight revisions, after the change of `return_fields`. It holds all tasks that are too long for at least one model:

| Model | `max_sample_tokens` | Too long (train) | Longest kept sample |
|---|---|---|---|
| Qwen3.5-2B | 12288 | 0 | 7562 |
| Qwen3.5-4B | 8192 | 19 | 7562 |
| Gemma 4 E2B | 12288 | 0 | 6874 |
| Gemma 4 E4B | 8192 | 2 | 6874 |
| Bielik 1.5B | 8192 | 12 | 7156 |
| Bielik 4.5B | 7168 | 38 | 7156 |

- The 38 train tasks are 31 `bulk`, 5 `query` and 2 `sprint` tasks. 69 of 100 `bulk` tasks stay.
- The validation ids are `validation-028`, `validation-044`, `validation-071` and `validation-108`.
- One list for all models keeps the train data the same. Thus a difference of two models after SFT does not come from different data (decision of the team).
- A rule "too long for any model" cannot run in a job, because a job has only the tokenizer of its model. Thus the list is fixed.

Alternatives: cut a sample at a turn boundary, or shorten the tool results. A cut loses the end of `bulk` tasks. A shorter tool result gives a context that the model never sees in the evaluation. The team selected the fixed list.

### Decision 4: Length check only before the first step

The tokenizer alone gives the lengths. Thus the run makes and measures all samples before it loads the weights. A sample above `sft.max_sample_tokens` stops the run with the list of tasks after about 2 minutes. After the weights load, the memory check of `src/rl/train.py` runs one backward pass of `sft.max_sample_tokens` tokens on each copy. After the first step, no length rule can stop the run.

```text
start --> config --> replay + tokens --> length check --> weights --> memory check --> epochs
                                         (stop here)                  (stop here)     (no length stop)
```

An OOM error in one sample of a step skips this sample and goes to the records, as in RL. More than 2 OOM errors in a step cancel the update of this step, but the run continues.

### Decision 5: Loss and update

- The loss of a sample is the negative sum of the log-probabilities of its model tokens. The loss of a step is the sum over the samples of the step, divided by the number of model tokens of the step. Thus a long `bulk` conversation counts by its tokens.
- A step has `sft.batch_size` = 16 conversations. `split_samples` gives each copy about one half of the tokens. Each copy does one backward pass for each sample and adds the gradients.
- The weights are fp16, as in RL. The run uses the same manual loss scale as `Updater`: start at 1024, divide by 2 after a gradient that is not finite (and skip the update), multiply by 2 after 50 good updates.
- AdamW, gradient norm limit 1.0, no weight decay.
- The schedule is a linear warmup over 3% of all steps, then a cosine decay to 0 at the end of `sft.epochs`. With 962 tasks: 61 steps in each epoch, 183 steps in 3 epochs, 6 warmup steps.
- `Policy.logprobs` uses the temperature of its settings. SFT gives it the temperature 1.0.
- The order of the tasks is a new shuffle in each epoch from `sft.seed` (`epoch_order`).

### Decision 6: Two copies as in the RL engine `transformers`

The run loads one `Policy` on each GPU. The copy on the last GPU has the optimizer. The copy on GPU 0 shares the PLE tables of Gemma 4 with it, so the RAM has one table. After each update, the sync copies the LoRA weights to the other copy and records the largest difference. `sft.copies` can force one copy, for example if the RAM is too small for Gemma 4 E4B.

### Decision 7: Validation

| Measure | When | Data | Cost |
|---|---|---|---|
| Validation loss | every `sft.eval_loss_every` steps (default 15, about 1/4 of an epoch) and at the end of each epoch | 116 validation samples, forward pass only | a few minutes |
| Task score | after each epoch, if `sft.eval_score` is true (default) | all 120 validation tasks, greedy, agent loop and verifier | 10 to 65 minutes, from the baseline times |

The task score uses `TransformersEngine` and `run_rollouts` with temperature 0 on the two copies, as the RL validation does. The LoRA adapter is not merged, so the generation is a little slower than in the evaluation. The context limit of these rollouts is `sft.eval_max_context_tokens` (default 32768), so that no validation task stops at the context limit. The agent limits come from the section `agent`, with the defaults of the evaluation.

The score decides the best epoch, because the loss does not show if the tool calls are correct. The loss shows the learning curve and overfitting.

### Decision 8: Checkpoints, deadline and adapters

- A checkpoint uses `src/rl/checkpoint.py`: the adapter, the optimizer state, the random states and the state (epoch, position, step, best epoch, best score, loss scale).
- The run saves a checkpoint at the end of each epoch, after the validation. It keeps the optimizer state only in the last 2 checkpoints.
- After each step, the run checks `sft.deadline_hours` (default 11). Past the deadline, it saves a checkpoint at the current position and stops with the status `deadline`. If the deadline comes after the last step of an epoch but before its validation, the state records the pending validation, and `--resume` does it first.
- `--resume` uses the last checkpoint and checks the config with `differences`. Only `sft.deadline_hours` can change. A change of `sft.epochs` would change the schedule, so it stops the run.
- `best/` and `final/` are adapter folders of `Policy.save_adapter`, with `base_model.json`. Thus `check_adapters` of the evaluation accepts them. Each folder also has `epoch.json` with the epoch, the validation loss and the score.

Estimated times on two T4 GPUs, from the backward times of the RL probe and the baseline times:

| Model | One epoch | Task score (120 tasks) | 3 epochs with score | Jobs of 11 h |
|---|---|---|---|---|
| Bielik 1.5B | about 45 min | about 20 min | about 3.3 h | 1 |
| Gemma 4 E2B | about 1.5 h | about 10 min | about 5 h | 1 |
| Bielik 4.5B | about 2 h | about 65 min | about 9 h | 1 |
| Qwen3.5-2B | about 3 h | about 60 min | about 12 h | 2 |
| Gemma 4 E4B | about 3 h | about 30 min | about 10.5 h | 1 or 2 |
| Qwen3.5-4B | about 5 h | about 55 min | about 18 h | 2 |

### Decision 9: Config

The config has the sections `model` and `agent` with the keys and defaults of the RL config, and the section `sft`. An unknown key stops the run.

| Key | Default | Meaning |
|---|---|---|
| `sft.split`, `sft.eval_split` | `train`, `validation` | `test` stops the run |
| `sft.ignore_tasks` | the list of Decision 3 | tasks without a sample for the loss |
| `sft.limit`, `sft.eval_limit` | null | only the first N train tasks or validation tasks, for smoke tests |
| `sft.max_sample_tokens` | 8192 | the length limit of a sample, per model (12288, 8192 or 7168) |
| `sft.epochs` | 3 | |
| `sft.batch_size` | 16 | conversations in one step |
| `sft.learning_rate` | 1e-4 | |
| `sft.warmup_share` | 0.03 | share of all steps |
| `sft.weight_decay`, `sft.max_grad_norm` | 0.0, 1.0 | |
| `sft.lora_rank`, `sft.lora_alpha`, `sft.lora_dropout` | 16, 32, 0.0 | the same as RL |
| `sft.seed` | 0 | |
| `sft.copies` | null | null uses one copy on each GPU |
| `sft.eval_loss_every` | 15 | steps; 0 means only at the end of an epoch |
| `sft.eval_score`, `sft.eval_max_context_tokens` | true, 32768 | |
| `sft.memory_check`, `sft.loss_scale`, `sft.logprob_chunk` | true, 1024, 256 | as in RL |
| `sft.deadline_hours`, `sft.keep_checkpoints` | 11, 2 | |

`model.thinking: true` stops the run. `model.adapters` is not allowed, because SFT starts from the base weights.

### Decision 10: Small changes of the RL code

`Policy` and `memory_check` read their settings from a dict with the RL keys (`lora_rank`, `lora_alpha`, `lora_dropout`, `logprob_chunk`, `temperature`). The SFT run gives them such a dict from its own keys. The error text of `memory_check` names the key `rl.max_sample_tokens`. A parameter gives the name of the key, so that the SFT error names `sft.max_sample_tokens`. The behavior of an RL run does not change.

## Risks / Trade-offs

- [Gemma 4 E4B needs about 29.6 GB of RAM with two copies (job 79)] → The copies share the PLE tables. If the RAM is not sufficient, the job uses `sft.copies: 1`, and an epoch takes about two times longer.
- [Bielik 4.5B has a small margin: the longest kept sample has 7156 tokens, and the limit is 7168] → The length check and the memory check at the start show a problem before the training. The memory check at 7168 tokens passed in job 77 (12.3 GB).
- [Overfitting after 2 or 3 epochs on 962 tasks] → The best epoch by the validation score gives the adapter. Issue idm-pro-038 selects the number of epochs.
- [Instability of fp16 training] → The loss scale skips the steps with a gradient that is not finite. The records show these steps.
- [The task score costs up to about 1 hour for each epoch of the slow models] → `sft.eval_score: false` turns it off. The validation loss stays.
- [The replay uses the simulator, and a change of the simulator changes the samples] → `run.json` records the commit and the statistics of the samples.
- [Without `return_fields` on the test split, the test conversations of a base model stay long] → This is correct. The test set is frozen, and the method teaches the model to ask for short results.

## Migration Plan

No migration. The change adds a new entry point and does not change the evaluation or RL. To roll back, remove `src/rl/sft.py` and its tests.
