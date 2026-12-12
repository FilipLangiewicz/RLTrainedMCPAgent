# Candidate models

This file lists the models that the team selected for research. All models have a license that permits commercial use. The team trains all six models. If the time is too short to train all of them, the team reduces the number of models later.

## Selection

| Model | Family | Size | Release | License | Hugging Face | Kaggle |
|---|---|---|---|---|---|---|
| `Qwen/Qwen3.5-2B` | Qwen3.5 | 2B | 2026-03-02 | Apache 2.0 | [link](https://huggingface.co/Qwen/Qwen3.5-2B) | no official `transformers` variation |
| `Qwen/Qwen3.5-4B` | Qwen3.5 | 4B (5B with the vision encoder) | 2026-03-02 | Apache 2.0 | [link](https://huggingface.co/Qwen/Qwen3.5-4B) | no official `transformers` variation |
| `speakleash/Bielik-1.5B-v3.0-Instruct` | Bielik v3 | 1.6B | 2025-05 | Apache 2.0 | [link](https://huggingface.co/speakleash/Bielik-1.5B-v3.0-Instruct) | none |
| `speakleash/Bielik-4.5B-v3.0-Instruct` | Bielik v3 | 4.6B | 2025-05 | Apache 2.0 | [link](https://huggingface.co/speakleash/Bielik-4.5B-v3.0-Instruct) | none |
| `google/gemma-4-E2B-it` | Gemma 4 | 2.3B effective (5.1B with embeddings) | 2026-04-02 | Apache 2.0 | [link](https://huggingface.co/google/gemma-4-E2B-it) | [gemma-4-e2b-it](https://www.kaggle.com/models/google/gemma-4/transformers/gemma-4-e2b-it) |
| `google/gemma-4-E4B-it` | Gemma 4 | 4.5B effective (8B with embeddings) | 2026-04-02 | Apache 2.0 | [link](https://huggingface.co/google/gemma-4-E4B-it) | [gemma-4-e4b-it](https://www.kaggle.com/models/google/gemma-4/transformers/gemma-4-e4b-it) |


## VRAM

The estimate is for local use with a Q4 quantization, a context of 32k tokens, and 0.7 GB for the runtime. The column "BF16 weights" gives the size of the weights for the training on Kaggle.

| Model | Q4 weights | KV cache, 32k | Total | Graphics card | BF16 weights |
|---|---|---|---|---|---|
| Qwen3.5-2B | 1.3 GB | 0.4 GB | 2.4 GB | 4 GB | 4 GB |
| Qwen3.5-4B | 2.6 GB | 1.0 GB | 4.3 GB | 6 GB | 8 GB |
| Bielik-1.5B | 1.0 GB | 0.27 GB (maximum context 8k) | 2.0 GB | 4 GB | 3.2 GB |
| Bielik-4.5B | 2.8 GB | 2.0 GB | 5.5 GB | 6 GB (small margin) | 9.2 GB |
| Gemma 4 E2B | 1.5 GB | 0.2 GB | 2.4 GB | 4 GB | 10.2 GB |
| Gemma 4 E4B | 2.8 GB | 0.5 GB | 4.0 GB | 6 GB | 16 GB |


## Comments

| Model | Comment |
|---|---|
| Qwen3.5-2B | Native tool calls. BFCL-V4 43.6, TAU2 48.8. The thinking mode can enter loops. |
| Qwen3.5-4B | Native tool calls. BFCL-V4 50.3, TAU2 79.9. The thinking mode is on by default. |
| Bielik-1.5B | Polish model. The model card does not mention tool calls. SFT must teach the format of the tool calls. The maximum context is 8192 tokens. |
| Bielik-4.5B | Polish model. The model card does not mention tool calls. It has the largest KV cache of the selection (60 layers with full attention). The maximum context is 32768 tokens. |
| Gemma 4 E2B | Native tool calls. Tau2 24.5. It also accepts images and audio. |
| Gemma 4 E4B | Native tool calls. Tau2 42.2. Official `transformers` and GGUF variations exist on Kaggle. |

The benchmark values come from the model cards. Each family uses a different benchmark setup. Thus compare the values only in one family.

## SFT adapters

The LoRA adapters of SFT v1 are frozen in the private Kaggle Models of the account `combainsidm`. Each model has the variation `transformers/sft-v1`, version 1, next to the variation `transformers/base`. The three other accounts can read them.

| Model | Kaggle Model variation | Source in the training output | Epoch | Validation | Test |
|---|---|---|---|---|---|
| Bielik 1.5B | `combainsidm/idm-pro-bielik-1-5b-v3/transformers/sft-v1/1` | `sft-bielik-1-5b-v1/best` (job 98) | 3 | 0.817 | 0.540 |
| Bielik 4.5B | `combainsidm/idm-pro-bielik-4-5b-v3/transformers/sft-v1/1` | `sft-bielik-4-5b-v1/best` (job 102) | 3 | 0.858 | 0.670 |
| Gemma 4 E2B | `combainsidm/idm-pro-gemma-4-e2b/transformers/sft-v1/1` | `sft-gemma-4-e2b-v1/best` (job 96) | 1 | 0.783 | 0.560 |
| Gemma 4 E4B | `combainsidm/idm-pro-gemma-4-e4b/transformers/sft-v1/1` | `sft-gemma-4-e4b-v1/best` (job 106) | 1 | 0.900 | 0.690 |
| Qwen3.5-2B | `combainsidm/idm-pro-qwen3-5-2b/transformers/sft-v1/1` | `sft-qwen3-5-2b-v1/checkpoints/step-61/adapter` (job 104) | 1 | 0.917 | 0.580 |
| Qwen3.5-4B | `combainsidm/idm-pro-qwen3-5-4b/transformers/sft-v1/1` | `sft-qwen3-5-4b-v1/checkpoints/step-61/adapter` (job 108) | 1 | 0.917 | 0.705 |

- Each variation has `adapter_config.json`, `adapter_model.safetensors`, `base_model.json` and `manifest.json`. The manifest has the source kernel, the epoch, the scores and the SHA-256 of each file.
- For Qwen3.5, do not use `best/` of the training output. The run selected it with the validation score before the fix of the end tokens.
- A job attaches the base weights and the adapter with `model_sources` and needs no internet:

```yaml
model:
  path: /kaggle/input/idm-pro-qwen3-5-4b/transformers/base/1
  adapters:
    - /kaggle/input/idm-pro-qwen3-5-4b/transformers/sft-v1/1
```

## RL adapters

The LoRA adapters of RL v1 are frozen in the same private Kaggle Models of `combainsidm`. Each model has the variation `transformers/rl-v1`, version 1. An RL adapter changes the weights after SFT, so a job must merge `sft-v1` first and `rl-v1` second.

| Model | Kaggle Model variation | Source in the RL output | Step | Validation | Test |
|---|---|---|---|---|---|
| Bielik 1.5B | `combainsidm/idm-pro-bielik-1-5b-v3/transformers/rl-v1/1` | `rl-bielik-1-5b-v1a-r3/best` (job 211) | 150 | 0.858 | 0.545 |
| Bielik 4.5B | `combainsidm/idm-pro-bielik-4-5b-v3/transformers/rl-v1/1` | `rl-bielik-4-5b-v1a-r3/final` (job 235) | 161 | 0.842 | 0.705 |
| Gemma 4 E2B | `combainsidm/idm-pro-gemma-4-e2b/transformers/rl-v1/1` | `rl-gemma-4-e2b-v1b-r3/best` (job 219) | 196 | 0.825 | 0.605 |
| Gemma 4 E4B | `combainsidm/idm-pro-gemma-4-e4b/transformers/rl-v1/1` | `rl-gemma-4-e4b-v1a-r8/best` (job 267) | 25 | 0.908 | 0.675 |
| Qwen3.5-2B | `combainsidm/idm-pro-qwen3-5-2b/transformers/rl-v1/1` | `rl-qwen3-5-2b-v1a-r3/best` (job 229) | 175 | 0.933 | 0.660 |
| Qwen3.5-4B | `combainsidm/idm-pro-qwen3-5-4b/transformers/rl-v1/1` | `rl-qwen3-5-4b-v1a-r6/best` (job 263) | 150 | 0.958 | 0.770 |

- Each variation has `adapter_config.json`, `adapter_model.safetensors`, `base_model.json` and `manifest.json`. The manifest has the source kernel, the step, the scores and the SHA-256 of each file.
- The validation and test columns are the scores of the evaluation jobs 213, 243, 241, 275, 245 and 265.
- For Bielik 4.5B, the adapter is `final/`, not `best/`. The best validation score was at step 0, so `best/` is the SFT model.
- The team stopped the RL run of Gemma 4 E4B after epoch 1 (125 steps). The validation score did not go up, the training was very slow on the limited compute resources, and nine CUDA errors stopped the jobs. Its adapter is `best/` of step 25 from job 233. The later jobs, up to job 277, keep the same `best/`.
- A job attaches the base weights and both adapters with `model_sources`:

```yaml
model:
  path: /kaggle/input/idm-pro-qwen3-5-4b/transformers/base/1
  adapters:
    - /kaggle/input/idm-pro-qwen3-5-4b/transformers/sft-v1/1
    - /kaggle/input/idm-pro-qwen3-5-4b/transformers/rl-v1/1
```

## Config of a run

The config of a run is the file `jobs/runs/<folder>/<codename>.yaml`. `metrics.json` records the full config, the model data (`backend`, `family`, `path`, `revision`, `thinking`) and the version and the SHA-256 of the system prompt.

```yaml
model:
  backend: transformers   # transformers | openai | scripted
  family: qwen3.5         # qwen3.5 | gemma4 | bielik
  path: /kaggle/input/... # folder with the weights, or a Hugging Face id
  revision: <commit>      # recorded; used with a Hugging Face id
  thinking: false
  dtype: bfloat16
  max_new_tokens: 1024
agent:
  prompt: v3              # src/prompts/system-v3.md
  max_steps: 25           # the hard limit of tool calls in one task
  loop_limit: 3           # the same call 3 times in a row ends the task
  error_limit: 5          # 5 tool errors in a row end the task
tasks:
  split: test
  limit: null
```

| Key | Default | Meaning |
|---|---|---|
| `model.backend` | (required) | `transformers` runs the weights. `openai` sends the messages to an OpenAI-compatible API. `scripted` gives fixed outputs for the tests. |
| `model.family` | (required, except for `openai`) | The chat format and the tool-call parser. |
| `model.path` | (required) | A folder loads with `local_files_only=True`, so a Kaggle job with attached weights needs no internet. For `openai`, the model name. |
| `model.revision` | none | The commit of the weights on Hugging Face. |
| `model.thinking` | `false` | The thinking mode. `bielik` has no thinking mode, so `true` stops the run. |
| `model.dtype`, `model.max_new_tokens`, `model.device` | `bfloat16`, `1024`, auto | Settings of `transformers`. |
| `model.base_url`, `model.api_key_env` | none, `OPENAI_API_KEY` | Settings of `openai`. The key comes only from the environment or `.env`. |
| `agent.prompt` | `v3` | The version of `src/prompts/system-<version>.md`. |
| `agent.max_steps` | `25` | The hard limit of tool calls in one task. Each call counts, also a broken call and each call in one output. The next call does not start. The stop reason is `max_steps`. |
| `agent.loop_limit` | `3` | The same tool call (name and arguments) this many times in a row ends the task at once with the stop reason `loop_same`, also inside one output. `null` turns the rule off. |
| `agent.error_limit` | `5` | This many tool errors in a row end the task with the stop reason `loop_errors`. A call that works resets the count. The task ends at once, also inside one output. `null` turns the rule off. |

An unknown backend, an unknown family, thinking for `bielik` or a missing prompt file stops the run before the first task.

| Family | Tool-call format | Thinking |
|---|---|---|
| `qwen3.5` | `<tool_call><function=name><parameter=arg>value</parameter></function></tool_call>` (chat template) | `enable_thinking`; the text before `</think>` goes into the trajectory |
| `gemma4` | `<\|tool_call>call:name{arg:value}<tool_call\|>` (chat template) | `enable_thinking`; the text in `<\|channel>thought ... <channel\|>` goes into the trajectory |
| `bielik` | `<tool_call>{"name": ..., "arguments": {...}}</tool_call>`; `src/prompts/tools-bielik-v2.md` adds a compact list of the tools to the system prompt | none |
