# Tasks

## 1. Config and samples

- [x] 1.1 Add `src/rl/sft.py` with the config of design Decision 9: the sections `model`, `agent` and `sft`, the defaults, the default list of ignored tasks with a comment on its source (Decision 3), and a stop on an unknown key. Also stop on the split `test`, `model.thinking: true`, `model.adapters` and an unknown id in `sft.ignore_tasks`. Verify with tests in `tests/test_rl.py` for each stop and for the defaults.
- [x] 1.2 Add the replay of design Decision 2: a scripted model of the family, the agent loop on a new copy of the board, the kept messages and tool list, a stop on a grade that is not correct. Add the samples with `conversation_tokens`, the ignored tasks and the options `sft.limit` and `sft.eval_limit`. Verify with tests that use the `scripted` family path and a small fake tokenizer: four model turns for a task with three calls, a stop on a broken solution, no sample for an ignored task.
- [x] 1.3 Add the length check of design Decision 4. It runs before the weights load and names each task that is too long. Add the statistics of the samples to `run.json`. Verify with a test that a sample above `sft.max_sample_tokens` stops the run before the model loads.
- [x] 1.4 Add a test with the real tokenizers of the three families. Skip it when the tokenizers are not in the local Hugging Face cache. For some train tasks of each category, check three facts. The prompt tokens of each turn are a prefix of the full tokens. The mask of each turn ends with the stop token of the family. The mask has no tool result. Verify that the test passes locally with the cached tokenizers.

## 2. Update and validation

- [x] 2.1 Make the small changes of design Decision 10 in `src/rl/train.py`: a parameter for the key name in the error of `memory_check`. Verify that the tests of RL still pass.
- [x] 2.2 Add the SFT step of design Decision 5: the loss on the model tokens, the split over the copies, the sum of the gradients, the loss scale, AdamW, the warmup and the cosine schedule, the sync of the copies (Decision 6). An OOM error skips one sample. Verify with tests on a small `torch` model without a GPU: the loss is the mean over the model tokens, the schedule values at step 1, at the end of the warmup and at the last step, and the same weights after the sync.
- [x] 2.3 Add the validation of design Decision 7: the validation loss every `sft.eval_loss_every` steps and at the end of an epoch, and the task score with `TransformersEngine` and `run_rollouts` at temperature 0. Verify with a test that replaces the model parts: the records have the loss rows and one score row for each epoch, and `sft.eval_score: false` gives no score row.

## 3. Run loop and records

- [x] 3.1 Add the loop over the epochs, the order of the tasks from `sft.seed`, the checkpoints at the end of an epoch and at the deadline, the pending validation, `--resume` with the config check, and the adapters `best/` and `final/` with `epoch.json` (design Decision 8). Verify with tests that replace the model parts and the clock: a stop at the deadline and a continuation at the same position, a stop on a changed `sft.learning_rate`, and the best epoch in `best/`.
- [x] 3.2 Add the entry point `python -m src.rl.sft <config> --output <folder> [--resume <folder>]` with `run.json`, `metrics.jsonl` and `status.json`. The run never ends with an error code. Verify with a test that an error in a step gives the exit code 0 and `status.json` with the status `error`.
- [x] 3.3 Run all tests: `uv run --no-project python -m pytest`. Verify that only the 5 known tests of `claude_cli` fail.

## 4. Kaggle smoke tests

Each job gets the next even job number. `run.py` clones the branch, installs `requirements-kaggle.txt` and removes torchao.

- [x] 4.1 Add the job folder with `run.py` and the YAML configs. Verify that the configs pass the config check and the length check locally.
- [x] 4.2 Gemma 4 E2B on two GPUs: `sft.limit: 32`, `sft.eval_limit: 8`, 2 epochs, `sft.eval_loss_every: 1`. Then a second job continues from the checkpoint of epoch 1. Verify `metrics.jsonl`, the same LoRA weights on both copies, `best/`, `final/` and the start epoch of job 2.
- [x] 4.3 Qwen3.5-2B, Bielik 1.5B and Bielik 4.5B: the same test as 4.2 without the second job, with their `sft.max_sample_tokens` (12288, 8192, 7168). Verify the records and the peak GPU memory of each model.
- [x] 4.4 Gemma 4 E4B and Qwen3.5-4B with `sft.max_sample_tokens: 8192`: the same test as 4.3. For Gemma 4 E4B, record the peak RAM with two copies. If the RAM is not sufficient, use `sft.copies: 1` and record it. Verify the records of each model.
- [x] 4.5 Evaluate the `best/` adapter of 4.2 with `model.adapters` on 4 validation tasks with `src.evaluate`. Verify that `metrics.json` records the adapter folder.
- [x] 4.6 Acceptance: run 4.2 to 4.5 again on the final commit. The code is accepted only if all six models pass. Record each job in `jobs/JOBS.md`.

## 5. Documentation

- [x] 5.1 Add the entries to `docs/WORKLOG.md` and the job rows to `jobs/JOBS.md`. Write a comment in idm-pro-037 with the result of the acceptance and the measured time of one step for each model. Verify the text against the STE rules.
