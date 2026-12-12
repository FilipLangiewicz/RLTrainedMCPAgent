# Worklog

## 2026-11-01

- Create the repository structure.
- Add the project plan (`docs/project.md`) and the course requirements (`docs/task/`).
- Add the Kaggle rules (`KAGGLE.md`) and the job records (`jobs/`).
- Rewrite `AGENTS.md`: the full rules for all agents, the setup of the environment, the link to `KAGGLE.md`.
- Lock the dependencies. `requirements.in` and `requirements-dev.in` have the direct dependencies. `requirements.txt` is the lock for the local machines.
- Add `requirements-kaggle.txt`: the lock for Kaggle, without PyTorch and without the local tools. Thus the PyTorch GPU build of Kaggle stays.
- Add `.gitkeep` to `src/`, `tests/` and `notebooks/`.
- Add a short description to `README.md`.
- Add OpenSpec 1.14.0: the folder `openspec/` and the commands and skills of OpenSpec.
- Add the rules for OpenSpec to `AGENTS.md`. Use it only for changes to the code of the system. Do the plan and the implementation in two chats.
- Add the context and the rules for the artifacts to `openspec/config.yaml`.
- Add the OpenSpec change `e1-base-system` (plan only, no code). It defines the environment, the MCP tools, the task set, the verifier, the agent loop and the evaluation for E1.

### Implementation of `e1-base-system`

- Add six modules in `src/`:
  - `environment.py`: the board models, the board generator, the operations, the search and the difference of two states.
  - `tools.py`: the MCP server with seven tools. `python -m src.tools <board.json>` starts the stdio server.
  - `verifier.py`: the grade of one task (`correct`, `incorrect`, `correct_refusal`) with a reason.
  - `tasks.py`: the task format, the templates and the generator. `python -m src.tasks --seed 2026` makes all files in `data/`.
  - `agent.py`: the system prompt `v1`, the parser of Qwen3 tool calls, the loop and the backends `transformers`, `openai` and `scripted`.
  - `evaluate.py`: the run from a codename, the shards, the merge and `metrics.json`.
- Add one test file for each module in `tests/`. 227 tests pass. 6 tests skip, because some boards have no target for a rare template.
- Add 25 boards in `data/environments/`: `test-01` to `test-05` and `train-01` to `train-20`.
- Add the test set `data/tasks/test/tasks.jsonl`: 200 tasks (70 `easy`, 100 `multi_step`, 30 `refusal`). The test set is frozen. `tests/test_tasks.py` has its SHA-256.
- Add the train set `data/tasks/train/tasks.jsonl`: 1000 tasks (350 `easy`, 500 `multi_step`, 150 `refusal`).
- Each category gets an equal quota of tasks. The test set has 10 tasks for each `easy` and `refusal` category, and 16 or 17 tasks for each `multi_step` category.
- The train category `close_person_sprint` has only 27 tasks, because the train boards have few targets for it. Other `multi_step` categories have more tasks.
- The checksum ignores the line ends, because git on Windows can change them on checkout.
- Smoke test: `Qwen/Qwen3-0.6B`, `float32`, CPU, 2 test tasks. The command ends and writes the three result files. Each task takes approximately 35 s. The model refuses both tasks, so the score is 0. The smoke test checks only the code path.
- uv was not installed on the local machine. Thus the tests ran with `.venv/Scripts/python.exe -m pytest`, with the same packages.

### Archive of `e1-base-system`

- Archive the OpenSpec change `e1-base-system`. The change is now in `openspec/changes/archive/2026-11-01-e1-base-system/`.
- Add six main specs in `openspec/specs/`: `agent-loop`, `environment`, `environment-tools`, `evaluation`, `task-set` and `task-verifier`. They have the requirements of the delta specs of the change.
- `openspec validate --specs --strict` passes for all six specs.
- 227 tests pass and 6 tests skip (`.venv/Scripts/python.exe -m pytest`).

### Baseline job

- Add the job `2026-11-01_01_baseline-v1` and its row in `jobs/JOBS.md`. It runs `Qwen/Qwen3-1.7B` with the prompt `v1` on the 200 test tasks on Kaggle (2x T4).
- Each GPU runs one half of the tasks. Then the job merges the two halves into one `metrics.json`.
- If one half fails, the job does not stop with an error. Thus Kaggle keeps the results of the other half.
- Add `six` to `requirements-dev.in`. `kaggle` 2.2.5 imports `six`, but it does not declare it. Without it, the Kaggle CLI does not start. The lock for Kaggle does not change.

## 2026-11-02

### Results of `baseline-v1`

- Download the results of the job `2026-11-01_01_baseline-v1` into its `output/` folder. The job is complete (commit `ef60350`, torch 2.11.0+cu128, 2x T4, 399 s).
- Score: 0.205 on 200 test tasks. `correct` is 0.055 and `correct_refusal` is 0.150.
- `easy`: 0.157 (11 of 70). `multi_step`: 0.000 (0 of 100). `refusal`: 1.000 (30 of 30).
- The model refuses 151 of 170 possible tasks (`easy` and `multi_step`) at the first step, without a tool call. It writes that it has no access to the board.
- Thus the score of the `refusal` tasks shows only this behavior, not a correct decision.
- The model uses tools in only 20 tasks. It never calls `list_users`.
- In 5 tasks the model gives a first name as the assignee (for example "Michał"). The tool returns an error, and the model refuses.
- In 1 task the model repeats the same `search_issues` call 15 times, until the step limit.
- The correct tasks are in `create_issue` (6), `add_comment` (4) and `change_priority` (1).
- Mean time: 3.5 s for each task. Mean tokens: 1861 input and 59 output.

### Rules for branches and Kaggle

- Change `AGENTS.md`: `run.py` clones the branch of the task, not `main`. A Kaggle job does not need a merge into `main`.
- Change `AGENTS.md`: each branch goes into `main` through a pull request with "Squash and merge". Do not merge a branch into `main` directly.

### Remove `.claude/` from git

- Add `.claude/` to `.gitignore` and remove the commands and skills of OpenSpec from git. The local files stay.
- Change `AGENTS.md`: each team member makes the commands and skills with `openspec init --tools claude`. This command does not change `openspec/`.

### Research of the real Jira MCP servers

- Add `JIRA_MCP.md`. It describes the two real MCP servers for Jira: the Atlassian Rovo MCP Server (v2, 52 Jira tools) and `mcp-atlassian` 0.23.1 (63 Jira tools).
- It lists all Jira tools of both servers and maps the 7 simulator tools to them.
- The simulator tools are our own design. They cover only a subset of Jira: issues, persons, sprints and comments.
- The check of `mcp-atlassian` used its source code from PyPI. The data of the Rovo server comes from the documentation of Atlassian.
- Add `docs/MODELS.md`. It lists six candidate models from three families: Qwen3.5 (2B, 4B), Bielik v3 (1.5B, 4.5B) and Gemma 4 (E2B, E4B).
- For each model, the file gives the license, the release date, the links to Hugging Face and Kaggle, and an estimate of the VRAM.
- The team removes Qwen3 from the candidates. The decision about SFT and RL for each model is open.

### Decision: mcp-atlassian

- The team selects `mcp-atlassian` 0.23.1 as the reference for real Jira. The simulator must give the same tools as this server.
- The team does not use the results of `baseline-v1`. The new candidate models are in `docs/MODELS.md`.
- Move `JIRA_MCP.md` to `docs/JIRA_MCP.md`. Remove the Rovo MCP Server and the comparison with the old simulator tools.
- Add the pinned version, the sources and an estimate of the schema size of each of the 63 Jira tools.
- Add a proposal: 12 tools, with a maximum of 15. The main limit is the context of 8192 tokens of Bielik-1.5B.

### Contracts of the selected Jira tools

- Select 13 tools of `mcp-atlassian` 0.23.1. They cover search, issue creation, assignment, status, labels, comments, worklogs and sprints.
- Each operation has one way. `docs/JIRA_TOOLS.md` gives the operations, the used arguments and the result formats.
- Add `data/mcp_atlassian_tools.json`: the exact schemas of the 13 tools from `list_tools()` of the real server.
- Measure the size of the schemas: 3820 tokens (Gemma 4 E2B) and 4679 tokens (Qwen3.5-2B). All 63 tools have 12979 and 15708 tokens.
- Add to `docs/JIRA_MCP.md` the procedures for a Jira Cloud site, an API token, the start of the server and a new copy of the schemas.
- Add `jira_get_worklog` to the selected tools. Now 14 tools are selected. The schemas have 3904 tokens (Gemma 4 E2B) and 4806 tokens (Qwen3.5-2B).

### Next steps

1. Make a Jira Cloud site (Free plan) and an API token (see `docs/JIRA_MCP.md`).
2. Run the 14 tools on the site. Record their real results and error messages.
3. Start a new OpenSpec change: the simulator with the contracts of `docs/JIRA_TOOLS.md`.
4. Make the task set again for the new tools, and a contract test with the recorded results.
5. Run a new baseline with the models of `docs/MODELS.md`.

## 2026-11-03

### Kaggle account for each project

- Add `jobs/kaggle.sh`. It runs the Kaggle CLI of `.venv`. If `.kaggle/access_token` of the project is not empty, the CLI uses this token. Otherwise the CLI uses `~/.kaggle/access_token`.
- `jobs/wait.sh` calls `jobs/kaggle.sh`. Thus it uses the same account as the push.
- `KAGGLE.md`: add the selection of the account. All Kaggle commands use `bash jobs/kaggle.sh`. The user in the kernel id must be the selected account.
- `.gitignore`: add `.kaggle/`.

### Test of the MCP server on Jira Cloud

- The Jira Cloud site `combains.atlassian.net` exists. It has one team-managed Scrum project `SCRUM` with board 1 and two sprints.
- The account of the API token is a Jira administrator and an administrator of the project `SCRUM`. It can delete issues.
- Run all 14 selected tools of `mcp-atlassian` 0.23.1 on the site. All tools operate. The schemas of the live server agree with `data/mcp_atlassian_tools.json`.
- Add `data/jira_recorded_results.json`: 42 calls with their real results and errors. The e-mail addresses are replaced with `user@example.com`.
- Add the section "Behavior of real Jira" to `docs/JIRA_TOOLS.md`. Correct the results of `jira_search`, `jira_get_transitions` and `jira_add_comment`.
- Important fact: the results show translated names (`W toku`, `Zadanie`), but JQL accepts only the original names (`In Progress`, `Task`). A translated name in JQL returns an empty list without an error.
- Two tools hide an error: `jira_create_issue` with an unknown assignee, and `jira_add_worklog` with an incorrect time.
- Invite 6 persons with aliases of the e-mail address of the team. Their accounts are not active until a person accepts each invitation and sets the name.
- Delete the test issues `SCRUM-5` to `SCRUM-7`.

### Language of Jira

- The team selects English as the Jira language of the API account. The issues, the comments and the tasks can be in Polish or in English.
- Set the Jira language with `PUT /rest/api/3/mypreferences/locale`. Now the results and JQL use the same names (`In Progress`, `Task`, `Done`).
- Record the results of the 14 tools again. `data/jira_recorded_results.json` now has 43 calls in English.
- The 6 invited persons now have access to Jira. Their display names are still the e-mail aliases.
- Delete the test issues `SCRUM-8` to `SCRUM-12`.

## 2026-11-04

### New test set (not frozen yet)

- The team decides: the data comes before the code. The OpenSpec change of the new simulator does not make the task set. It only reads the task files.
- Add 5 test boards in `data/environments/`: `test-web`, `test-app`, `test-api`, `test-data`, `test-ops`. They are the Jira projects of one invented company: JayWalk, a brand of sport shoes with an online shop.
- Each board has 40 issues, 7 or 8 persons and 4 sprints. Each board has a person who is not active and two persons with the same first name.
- Add the test set in `data/tasks/test/`: `queries.json` (instructions), `solutions.json` (correct tool calls and answers), `expected.json` (expected results) and `personas.json` (authors).
- The test set has 200 tasks in 8 categories: 72 `easy`, 103 `multi_step` and 25 `refusal`.
- Each instruction has one of 16 authors. All instructions of one author have the same style.
- A temporary script outside the repository made the files and checked them: each key exists, each search gives the expected issues, each change category has a change, and the counts agree.
- Add `docs/TASKS.md`: the flow, the categories, the counts, the authors, the file formats and the review procedure.
- Check two facts on the Jira Cloud site: `openSprints()` finds only the active sprint, and `~` finds only whole words. Add them to `docs/JIRA_TOOLS.md`.
- The old files (`data/tasks/*/tasks.jsonl`, the old boards) stay until the new simulator replaces the old one. The old tests pass.

### Not complete

- The team must review the test set. Then the test set is frozen.
- The train set does not exist yet.

### Plan of the OpenSpec change `e1-jira-tasks`

- Rewrite the proposal and the delta specs. The change does not generate tasks. It reads the task files and checks them.
- Add `design.md`: the modules, the low-level MCP server with the exact schemas, the result formats, the errors, the JQL subset, the verifier and the contract test. It has Mermaid diagrams and tables.
- Add `tasks.md`: 8 groups of tasks. The implementation starts in a new chat with `/opsx:apply e1-jira-tasks`.
- `openspec validate e1-jira-tasks --strict` passes.
- Check on the Jira Cloud site how the server finds a person. `assignee` needs the full name or the e-mail. Case and Polish letters do not matter. A first name only gives an error. Add this to `docs/JIRA_TOOLS.md`.
- The team set the display names of the 6 invited accounts: Rudolf Igor, Katarzyna Wisniewska, John Pork, Robert Małysz, Daria Wasilewska and Barbara Liskov.

## 2026-11-05

### Removal of the old data

- Remove the old boards (`data/environments/test-0*.json`, `train-*.json`) and the old task files (`data/tasks/*/tasks.jsonl`).
- Remove `tests/test_tasks.py` and `tests/test_evaluate.py`. They read the old files. The OpenSpec change `e1-jira-tasks` writes new tests for the loader and the evaluation.
- The old code in `src/` stays until the implementation of `e1-jira-tasks`. 81 tests pass.

### Decisions about the models and the baseline

- The team does not use the old baseline `baseline-v1`.
- The candidate models are the six models of `docs/MODELS.md`.
- The weights of all six models go into private Kaggle Models of the project account, one time. This also applies to Gemma 4, because the official Kaggle copy can go away.
- Each model gets its own Kaggle notebook. A failure then affects only one model, and the output stays under the disk limit of Kaggle.
- The jobs record the Hugging Face commit and the Kaggle Model version. Later jobs attach the frozen weights and need no internet.
- The download of the weights and the new baseline are research work. They are not part of an OpenSpec change. `jobs/JOBS.md` records them.
- The thinking mode comes from the config of a run (`model.thinking`), not from `.env`. Thus `metrics.json` records it.

### Next steps

1. Complete the OpenSpec change `e1-jira-tasks` (plan, then implementation in a new chat).
2. After the change: make the Kaggle jobs for the weights of the six models.
3. Then: run the new baseline with the frozen weights.

### Revision of the OpenSpec change `e1-jira-tasks`

- Add the capability `model-layer`: one interface for all models, the families `qwen3.5`, `gemma4` and `bielik`, the backends `transformers`, `openai` and `scripted`, and the thinking switch from the config of a run.
- Bielik has no native tool calls. Its family puts the tool list and the tool-call format into the system prompt.
- Move the system prompts into versioned files in `prompts/` (`system-v2.md`, `tools-bielik-v1.md`). The run records the version and the SHA-256 of the prompt file.
- The download of the weights and the runs of real models are out of scope of the change.
- Add the design decisions D14 (model layer) and D15 (thinking in the config). Add the task groups "Model layer and prompts" and "Agent and evaluation".
- `openspec validate e1-jira-tasks --strict` passes.

### Implementation of the OpenSpec change `e1-jira-tasks`

- `src/environment.py`: the board file in the Jira format, the fixed values of the Jira Cloud site, the operations with the fixed clock, the person rules and `diff()` in the format of `expected.json`.
- `src/jql.py` (new): the JQL subset of design D8 with the semantics of the site.
- `src/tools.py`: a low-level MCP server with the 14 tools of `data/mcp_atlassian_tools.json`. It has the result formats and the error messages of the real server. A failed call does not change the board.
- `src/verifier.py`: the comparison with the expected changes as multisets, the grade of `query` tasks and the answer types. A person name in a Polish case form is correct ("Ewy Mazur").
- `src/tasks.py`: the loader of the three task files and its checks. The old task generator is removed.
- `src/models.py` (new): the model layer with the families `qwen3.5`, `gemma4` and `bielik`, and the backends `transformers`, `openai` and `scripted`. The parsers of Qwen3.5 and Gemma 4 agree with the chat templates of the models.
- `prompts/system-v2.md` and `prompts/tools-bielik-v1.md` (new). The run records the version and the SHA-256 of the prompt.
- `src/agent.py`: only the loop and the trajectory. The default step limit is 25. The thinking text goes into the trajectory.
- `src/evaluate.py`: the new loader, the model layer and the prompt file. `metrics.json` records the model data and the prompt. Each line of `results.jsonl` has the author and the board.
- All 200 reference solutions get `correct` or `correct_refusal` on the simulator. No data file changed.
- The contract test runs the 43 recorded calls. It has three exceptions with reasons: the site issues have no priority, the site project has no type `Bug`, and the site has custom fields.
- The recording showed two rules that are new in `docs/JIRA_TOOLS.md`: the user search accepts one word of the query, and the results show the labels in alphabetical order.
- Decision: in a `missing_entity` refusal task, a read call of the reference solution can give an error (`test-078` reads `APP-140`). The spec of the change has this exception now.
- `docs/MODELS.md` has the keys of the run config.
- Tests: 197 pass, 1 is skipped (the checksum test, until the freeze of the test set).

### Archive of the OpenSpec change `e1-jira-tasks`

- Merge the delta specs into `openspec/specs/`. The new main spec `model-layer` has 6 requirements.
- Move the change to `openspec/changes/archive/`.
- The team did not review or freeze the test set yet. The checksum test stays skipped until the freeze.

## 2026-11-05

### Review of the test set

- The team wrote 31 corrections of instructions as comments on the commit `bb7bd91` (`data/tasks/test/queries.json`).
- Apply 30 corrections to `queries.json`. The corrections make the requests clearer ("Zmień APP-24 na Highest.") or remove the strange remarks of the author Rudolf Igor. The expected result of each task does not change.
- Do not apply the correction of `test-115`. The new text "Stwórz issue - ..." asks for a new issue, but the task changes the existing issue `API-24`. The team kept the old text.
- `solutions.json` and `expected.json` do not change.
- Check: the evaluation with the reference calls gives the score 1.0 on all 200 tasks. The only tool error is the intended read of `APP-140` in `test-078`.
- The test set is not frozen yet.

### Freeze of the test set

- Freeze the test set: `tests/test_tasks.py` has the SHA-256 checksums of `queries.json`, `solutions.json`, `expected.json` and the 5 test boards. The checksums ignore the line ends.
- From now on, a change of these files needs a new run of all variants (see `AGENTS.md`).

## 2026-11-05

### Branch names, health indicators and report

- Branch `06-e1-baselines` starts the work on the weights and the baselines of the six models.
- `AGENTS.md`: name each branch `NN-<topic>`. NN is the next number of a branch. Old branches keep their names.
- `src/evaluate.py`: each result line has the fields `tool_calls`, `empty_answer` and `garbled`. A model output is garbled if it has the character U+FFFD or fewer than 30% letters. NaN logits give a row of `!`.
- `metrics.json` has the new group `health`: empty answers, garbled tasks, tasks without a tool call, tasks with an invalid call and tasks that stop at the step limit.
- `src/evaluate.py` writes `report-<codename>.md` in the output folder: a table with one row for each task (instruction, calls, answer of the model, reason, points).
- 199 tests pass and 2 are skipped.
- Rename the report to `report-<codename>.md`, so the file name shows the model.
- `AGENTS.md`: a job keeps its small output files in its own folder. Only `report-<codename>.md` of a baseline goes to `data/results/baseline/`. `trajectories.jsonl` stays on Kaggle.
- Move `prompts/` to `src/prompts/`. A prompt is a part of the code. Old entries of this worklog keep the old path.

### Smoke test of the six models

- Add the job `smoke-baselines`: four test tasks for each model, prompt `v2`, `float16`. The weights of all six models are in private Kaggle Models (`idm-pro-<model>`, variation `base`).
- Result: all six models make tool calls, the parsers work, and no output is garbled. Gemma 4 E4B runs on two GPUs with `device: auto`.
- Bielik 1.5B and 4.5B run out of GPU memory for a long prompt. Qwen3.5-2B loops and makes up to 83 calls in one task.
- Gemma 4 and Qwen3.5-4B often refuse a possible task ("no issue key"), also when the key is in the instruction.
- Fix `src/agent.py`: tool arguments that are not an object are an invalid call. Before, they stopped the task with a TypeError.

### Freeze of the system prompt

- Add `src/prompts/system-v3.md`. It is the prompt of the baseline and of all later variants. The project measures only the effect of LoRA and RL, so the prompt does not change.
- The prompt is in English. The answer to the user is in Polish. All six models get the same text.
- Bielik has no native tool calls. Its tool list goes into the same system message after the text of the prompt (`src/prompts/tools-bielik-v2.md`). The list is compact, because the full JSON schemas need more than 7000 tokens with the Bielik tokenizer. The context of Bielik does not change.
- `DEFAULT_PROMPT` is `v3`. `tests/test_models.py` has the SHA-256 of `system-v3.md` and `tools-bielik-v2.md`.
- A change of these files needs a new version and a new run of all variants.
- The prompt was not tuned on the test set. A validation set does not exist yet.

### Fast kernels of Qwen3.5

- Qwen3.5 used the slow reference code of PyTorch for its linear attention. The log of Kaggle said that `flash-linear-attention` is not installed.
- Add `flash-linear-attention` to `requirements.in`. The locks get 3 new packages: `einops`, `fla-core` and `flash-linear-attention`. They are pure Python and use the Triton of PyTorch.
- Add `--no-warn-conflicts` to the `pip install` of the jobs. Thus the log has no warnings about the packages of Kaggle that the project does not use.
- The package `causal_conv1d` needs a CUDA build. The project does not install it.

### Result of the smoke test with all six models

- Prompt `v3`, four tasks for each model. No model has a garbled output. All models call the tools.
- `flash-linear-attention` did not make Qwen3.5 faster. Qwen3.5-4B ran out of GPU memory in all four tasks (it had no error before). Remove the package from `requirements.in` and from both locks.
- The check for garbled output marked a stray Gemma token (`<|"|>`) as garbled. Now it checks only outputs of 8 or more characters.
- Small models make the same failed call again and again (`jira_get_issue` with a made-up key, a JQL with `=` on `summary`). This is the behavior that SFT and RL must improve.
- The run with `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` and the two Qwen models checks the removal of the package.

### Correction about flash-linear-attention

- Version 6 of the smoke test ran the two Qwen models without `flash-linear-attention`. Qwen3.5-4B still ran out of GPU memory in 2 of 4 tasks. One request was 8.86 GiB, the same as with the package. Thus the package was not the cause.
- The size of the request fits the logits of the whole prompt in `float32`: about 9600 tokens, a vocabulary of about 248000 and 4 bytes for each value. The check of this cause is open.

### Cause of the out-of-memory errors on the T4

- The real cause is the attention of the full layers, not the logits and not `flash-linear-attention`. On a T4, PyTorch has no flash kernel for grouped-query attention. It uses the math kernel, which builds a full attention matrix in `float32`.
- Measured for Qwen3.5-4B with a prompt of 10000 tokens: a request of 5.96 GiB, which is 16 heads × 10000² × 4 bytes. The measurement is in `jobs/runs/2026-11-05_10_bench-sdpa/`.
- Fix: `avoid_gqa_in_sdpa()` in `src/models.py`. On a GPU older than Ampere, `transformers` repeats the key and value heads, and PyTorch uses the memory-efficient kernel. The peak memory of Qwen3.5-2B at 10000 tokens falls from 12.1 GB to 5.1 GB.
- Run the models that ran out of memory again: Qwen3.5 2B and 4B, and Bielik 4.5B. The other models work, and the baseline run covers them.
- `flash-linear-attention` works on the T4 but does not make the model faster (Triton compiles again for each new length). Do not install it. `causal_conv1d` has no wheel for this version of PyTorch and gives a very small gain.
- Result of the run with the fix: Qwen3.5 2B and 4B and Bielik 4.5B have no memory errors. Qwen3.5-4B makes 2 of 4 tasks correct, among them a task with 38 tool calls. One task of Bielik 4.5B stops at the step limit after 50 failed calls (872 s).

### Rule that ends a loop

- Loops use most of the time of a run. In the smoke test of Bielik 4.5B, one task took 872 s of 958 s.
- Add `agent.loop_limit` (default 3). The same tool call, with the same name and arguments, 3 times in a row ends the task with the stop reason `loop`. The grade comes from the state of the board, as for the step limit.
- The value is in the config of a run and not in `.env`, so `metrics.json` records it. `metrics.json` has the new count `loop_tasks`.
- The rule is part of the protocol. The baseline, SFT and RL use the same value.
- Version 8 of the smoke test runs all six models. The fix of the attention kernel and the loop rule change the code path of all models.
- Result of the smoke test with the rule: all six models run on the final code. The rule ends 3 tasks of Qwen3.5-2B and 1 task of Qwen3.5-4B, but it saves little time. The calls of a loop often differ (Bielik 4.5B: 50 failed calls in one task, 891 s).

### Rule of tool errors in a row

- Add `agent.error_limit` (default 5). Five tool errors in a row end the task with the stop reason `loop`. A call that works resets the count.
- The cause: Bielik 4.5B made 50 different calls and each one failed. The rule of equal calls did not stop it.
- The value is in the config of a run. The baseline, SFT and RL use the same value. A trained model must make fewer errors in a row than the limit.
- Version 9 of the smoke test runs only the two models that this rule changes: Qwen3.5-2B and Bielik 4.5B.
- Result with the rule of 5 errors: Bielik 4.5B needs 159 s for the 4 tasks (before 980 s). The task `test-010` ends after 6 failed calls in 67 s (before 50 calls in 891 s). Qwen3.5-2B needs 335 s (before 496 s). The grades did not change.
- `load_weights` disables the progress bar "Loading weights". The bar wrote hundreds of lines into the log.

### Baseline jobs

- Add six jobs `baseline-<model>` (folders 11 to 16), one for each model. Each job runs the 200 test tasks with the prompt `v3`, `float16`, `max_steps` 25, `loop_limit` 3 and `error_limit` 5. The config has `model.thinking: false`.
- A model that fits on one GPU runs as two processes (one half of the tasks on each GPU). The job merges the halves. Gemma 4 E4B runs as one process on both GPUs.
- Order of the queue, from the shortest job to the longest: Gemma E2B, Gemma E4B, Bielik 1.5B, Bielik 4.5B, Qwen3.5-2B, Qwen3.5-4B. Kaggle allows 2 sessions at the same time.
- The tasks and the boards come from the clone of the branch. They are not in a Kaggle dataset.

### Baseline of Gemma 4 E2B

- Job `baseline-gemma-4-e2b`: score 0.305 on 200 test tasks (correct 0.195, correct refusal 0.110). `easy` 0.458, `multi_step` 0.058, `refusal` 0.880.
- The model calls no tool in 75 of 200 tasks. No output is garbled, one task ends with the stop reason `loop`. The job needs 870 s.
- The report is in `data/results/baseline/report-baseline-gemma-4-e2b.md`.

### Error analysis of Gemma 4 E2B

- Add the job `calls-digest`. This CPU job reads `trajectories.jsonl` on Kaggle and writes a small file with the tool calls. Thus `trajectories.jsonl` stays on Kaggle.
- Add the column `Why` and the section "Error analysis" to `data/results/baseline/report-baseline-gemma-4-e2b.md`. All grades stay as they are.
- The model does not need an issue key: in 44 incorrect tasks, the search of the reference solution finds exactly one issue. Task `test-159` has 3 matches.
- The team treats the project search as a skill that the model does not have. The instruction and the prompt `v3` do not name the project, but the model can find it with a tool. The prompt does not change.
- The reference solutions do not show the step that finds the project. The training examples must have this step.
- In 6 of 22 correct refusals, the reason of the model is wrong. The verifier checks only the prefix `ODMOWA:`.

### Baseline and error analysis of Gemma 4 E4B

- Job `baseline-gemma-4-e4b`: score 0.325 on 200 test tasks (correct 0.25, correct refusal 0.075). `easy` 0.556, `multi_step` 0.097, `refusal` 0.600. 73 tasks have no tool call. The job needs 2992 s.
- In 7 of 10 incorrect refusal tasks, the meaning is a correct refusal, but the answer does not start with `ODMOWA:`.
- The report is in `data/results/baseline/report-baseline-gemma-4-e4b.md`, with the column `Why` and the section "Error analysis".

### Baseline of Bielik 1.5B

- Bielik 1.5B: score 0.050 (all correct, no correct refusal). `easy` 0.139, `multi_step` 0.000, `refusal` 0.000. 53 tasks have an invalid call, 32 tasks end by the loop rules and 7 by the step limit. The job needs 2541 s.
- The report is in `data/results/baseline/report-baseline-bielik-1-5b-v3.md`.

### Error analysis of Bielik 1.5B

- Add the column `Why` and the section "Error analysis" to `data/results/baseline/report-baseline-bielik-1-5b-v3.md`. All grades stay as they are.
- The parser is correct. The broken calls are real output of the model.
- The generation of Bielik does not stop at `</tool_call>`. In 160 of 200 tasks, the model writes more than one call in one output. Gemma 4 E2B does this in 4 tasks and E4B in 6 tasks. The effect on the score is not known.
- The team does not add a stop rule. The training must teach the model to stop after a call.
- The model copies examples from the tool descriptions, for example `PROJ-123`.

### Baselines and error analysis of Bielik 4.5B, Qwen3.5-2B and Qwen3.5-4B

- Bielik 4.5B: score 0.120 (all correct, no correct refusal). `easy` 0.319, `multi_step` 0.010, `refusal` 0.000. The job needs 14252 s.
- Qwen3.5-2B: score 0.120 (correct 0.105, correct refusal 0.015). `easy` 0.264, `multi_step` 0.019, `refusal` 0.120. The job needs 10886 s.
- Qwen3.5-4B: score 0.155 (correct 0.120, correct refusal 0.035). `easy` 0.222, `multi_step` 0.078, `refusal` 0.280. The job needs 9666 s.
- Copy the three reports to `data/results/baseline/`. Add the column `Why` and the section "Error analysis" to each report. All grades stay as they are.
- Version 4 of `calls-digest` gives the tool calls of these three baselines. `trajectories.jsonl` stays on Kaggle.
- The projects `PROJ`, `ACV2`, `DEV` and `DT` that the models use are examples in the tool descriptions.

### Open problem: the score of Qwen3.5-4B is too low

- `test-031` stops with a GPU memory error. After it, the first process cannot get GPU memory. The 84 odd tasks from `test-033` to `test-199` fail with no call.
- `test-148` stops with the same error, and `test-150` of the second process fails with no call. Then the second process continues normally.
- These 85 tasks have 0 points, but the model did not run on them. On the 115 tasks that ran, the score is 0.270 (31 of 115). These tasks are not a random sample.
- The exact cause is not confirmed. The code does not free the GPU memory after this error.
- Bielik 4.5B has this error in 2 tasks, and its next tasks run normally. The other four baselines have no such error.
- The team must decide about a fix and a new run. A new run changes the Why cells of the 85 tasks.

### Cause and fix of the lost tasks of Qwen3.5-4B

- The cause: the traceback of the memory error keeps the frames of `generate`, so the cache of the model stays in reference cycles. Only the garbage collector can free it.
- A long generation moves these objects to the oldest generation. A full collection is rare, so the tensors stay alive. A local test with a simulated error shows this: the tensors stay alive through 84 next failures, with 0 full collections.
- `torch.cuda.empty_cache()` alone does not help, because these tensors are live. This agrees with the 14.1 GiB "allocated" in the errors of job 16.
- Add `Model.free_memory`. After a failed task, `evaluate_task` calls it. `LocalModel` runs `gc.collect()` and `empty_cache()`, and writes the memory values into the log.
- The fix does not change a task without an error. Thus the other baselines do not need a new run.
- Add the job `baseline-qwen3-5-4b-v2` (folder 18). Job 16 and its kernel stay as they are.

### Result of the job for Qwen3.5-4B after the fix

- `baseline-qwen3-5-4b-v2`: score 0.270 (correct 0.230, correct refusal 0.040). `easy` 0.472, `multi_step` 0.117, `refusal` 0.320. The job needs 10380 s.
- The log confirms the fix. After each memory error, the allocated memory falls from about 14.8 GB to 8.4 GB, and the next tasks run normally.
- Four tasks have a real memory error after long outputs: `test-031`, `test-065`, `test-148`, `test-159`.
- The 115 tasks of job 16 that ran have the same calls and grades in this job. Thus the fix changes only the 85 lost tasks.
- Version 5 of `calls-digest` gives the tool calls of this job.

### The same form for all baseline reports

- All six reports now have the same sections and the same table of 13 error types. The earlier reports had different sections and different types, and some counts came from a search for patterns.
- Each incorrect task has one main type, from a reading of its calls. The grades and the old rows of the tasks stay as they are.
- Correct some `Why` cells of Bielik 4.5B after a reading of the full call sequences.
- Add `report-baseline-qwen3-5-4b-v2.md` with a `Why` cell for each task. Remove `report-baseline-qwen3-5-4b.md` from `data/results/baseline/`, because its score is not valid. Job 16 keeps its output.

### Hard limits in the agent loop

- The cause: `max_steps` counted the outputs of the model, not the tool calls. One output can have up to 34 calls, and the agent ran all of them.
- The rules for loops ran only at the end of an output. A different last call, often a truncated call, reset the counts. In Qwen3.5-2B and Qwen3.5-4B, 21 and 26 tasks continued after a limit.
- `max_steps` is now a hard limit of tool calls in one task. Each call counts, also a broken call and a call to an unknown tool.
- The agent checks all limits after each call. The next call does not start.
- The stop reason `loop` becomes `loop_same` (3 equal calls in a row) or `loop_errors` (5 errors in a row). The metrics have `loop_same_tasks` and `loop_errors_tasks`.
- Add tests with a mock model for each limit, each family and random outputs. A test run with each limit broken on purpose gives failed tests in all 11 cases.
- The results of the earlier baselines used the old rules. No baseline has run with these limits yet.

### New baseline runs with the hard limits

- Run all six baselines again (jobs 20 to 25). The team does not use the results of the earlier baseline runs.
- Remove the six reports from `data/results/baseline/`. The new reports do not use the earlier reports.
- Job 19 tested the limits on the GPU with three tasks for each model. All models completed, with no memory error.

### One short form for all reports of a run

- `AGENTS.md`: add the section "Reports of a run". The reports of the baseline, SFT and RL have the same short form.

### Results of the new baseline runs

All six models completed 200 tasks with the hard limits. No task has more than 25 calls.

| Model | Score | `easy` | `multi_step` | `refusal` | Time (s) |
|---|---|---|---|---|---|
| Gemma 4 E4B | 0.325 | 0.556 | 0.097 | 0.600 | 2999 |
| Gemma 4 E2B | 0.305 | 0.458 | 0.058 | 0.880 | 936 |
| Qwen3.5-4B | 0.265 | 0.472 | 0.107 | 0.320 | 5439 |
| Bielik 4.5B | 0.120 | 0.319 | 0.010 | 0.000 | 6647 |
| Qwen3.5-2B | 0.120 | 0.264 | 0.019 | 0.120 | 6320 |
| Bielik 1.5B | 0.050 | 0.139 | 0.000 | 0.000 | 1882 |

- Add the reports of the six runs to `data/results/baseline/`. Each `Why` cell comes from a reading of the calls of the task.
- In Bielik 4.5B, `test-028` stopped with a GPU memory error after 14 calls. The other tasks of this run completed.

### The report form in the code

- `write_report` now writes the short form of `AGENTS.md`. It leaves the comment and the `Why` cells for a person.
- A test run on the results of all six baselines gives the same tables and task rows as the reports in `data/results/baseline/`.
- This change does not affect the baseline results. The six reports stay as they are.
- Add `fill_report` and the option `--fill` to `src/evaluate.py`. This step checks the hand-written comment and `Why` cells and puts them into the report.
- The new code gives the same six baseline reports, byte for byte, from their results and hand-written parts.
- Job 26 tests the report form on the GPU.
- Job 26 is complete with no error. The report has the new form, and `--fill` works on it.

### Summary of the baselines

- Add `data/results/baseline/summary-baseline.md` with the comparison of the six models. The report of each model stays about this model only.

### Preparation of the reference models behind a command

- Close the issues `idm-pro-019` to `idm-pro-024`. Each issue has a comment with the path of its report.
- Add the backend `claude_cli` to `src/models.py`. Each step starts a new process with no tools. The agent loop runs the tools and applies the same limits.
- The backend uses the system prompt `v3` and the tool text of Bielik (`tools-bielik-v2.md`). It adds no new prompt.
- If the command fails, the run stops. Thus a reached limit does not give false grades to the next tasks.
- Add the option `--resume` to `src/evaluate.py`. It keeps the complete tasks and does the other tasks.
- Add the configs of jobs 27 and 29. No job has started.
- Git ignores `trajectories.jsonl` of new jobs. A local run makes this file.
- A test of the real command used a local stand-in for the API. It used no plan limits. It showed these differences from the local models:
  - The command adds a short identity line and a short block with environment data.
  - The command does not set the temperature to 0. It uses adaptive thinking.
  - The model writes a tool call as text, not with native tool use.
- A test with the status 429 from the stand-in stopped the run, and `--resume` completed the tasks.

### First runs of the reference models

- Record the cached tokens and the cost in each result and in `metrics.json`.
- `ApiModel` waits at a short limit. It stops the run at a long limit.
- `claude_cli` starts a step again if the command gives no answer in 120 s. The stream of an answer sometimes stops.
- Haiku 5.5, 20 test tasks: score 0.700, 243236 input tokens, 14368 output tokens, API price 0.0208 USD.
- gpt-oss-120b, 5 test tasks: score 0.800, 60460 input tokens, 2333 output tokens.
- In some Haiku tasks, the model wrote a tool call in a format that the parser does not read. These tasks are incorrect.
- Kaggle has a quota of 10 USD each day and 100 USD each month for models. A script job has no access to the proxy.

### Reference models on Kaggle

- Add `jobs/runs/2026-11-07_35_kaggle-reference/task.py`. A benchmark task of Kaggle has access to the model proxy.
- The account `gpla77` runs these tasks, because the account `combainsidm` needs an identity verification.
- Add the option `--reference-report` to `src/evaluate.py`. A reference report has no `Why` column and no section for SFT and RL. It gives the effort, the temperature, the tokens and the cost.
- The results use packages without a lock and Python 3.12.

### Stop of the Argon run

- The daily quota stopped the Argon run after 182 of 200 tasks. The partial results are in `jobs/runs/2026-11-07_35_kaggle-reference/output/baseline-gemini-4-argon/results.jsonl`.
- The service gave a response without a message in `test-073`. `ApiModel` now tries this call again, so that this failure gives no false grade.
- The partial results do not have the failed attempt of `test-073`. The next run does this task again. The failed attempt used 16504 input tokens, 554 output tokens and 0.027 USD.
- `task.py` now continues a run from the partial results in the repository.

### Reports of the external models from small files

- The reports of the external models have the name `report-out-<codename>.md`.
- A reference report reads `answers.jsonl` if the folder has no `trajectories.jsonl`. A CPU job on Kaggle writes this small file, so the trajectories stay on Kaggle.
- Do not use `kaggle benchmarks tasks download`. It downloads all files of a run, also the trajectories. Use `kernels output --file-pattern` on the kernel of the run.
- The account `nataliachoszczyk` ran the other 19 Argon tasks and Opus 5.5 (job 35).
- `jobs/JOBS.md` now has a table of the status values. Jobs 27, 29 and 31 have the status `cancelled`.
- The report of Argon uses the answers of two runs. Job 37 gives the answers of the first run. The table of the Kaggle report of the second run gives the answers of its 19 tasks.
- `metrics.json` of Argon has the time of both runs and a note about the two commits.

### Comparison of all baselines

- Add `data/results/baseline/results_baseline.csv`. It has one row for each of the ten models. It is the one source for all later numbers.
- Add `src/results_table.py`. It reads `results.jsonl` of each run and writes the CSV. It stops if a number differs from `metrics.json` or from the report of the run.
- The columns have the score for all tasks, for each type and for each category. They also have the times, the failure counts, the tokens and the cost.
- The local models have the counts of tokens from `results.jsonl`. They have no cost and no cached tokens.
- Add `data/results/baseline/report-all-baseline-comparison.md`. It compares the six local models and the four external models. It has a short explanation of the score, the types and the categories.
- Remove `summary-baseline.md`. The new report replaces it.
- Add `src/plot_baselines.py`. It reads the CSV and writes six figures to `data/results/baseline/figures/`.
- Add `matplotlib` to `requirements-dev.in`. The lock `requirements.txt` has three new packages. `requirements-kaggle.txt` does not change.
- Tell the team to do step 3 of "Make the local environment" again after the next `git pull`.

### Selection of the models to train

- The team selects all six models for SFT and RL. If the time is too short, the team reduces the number of models later.
- Add this decision to `docs/MODELS.md`.

## 2026-11-12

### Research of the RL methods (issue idm-pro-047)

- Branch `07-rl-method`. The research covers about 120 sources about these topics:
  - RLHF, DPO, RLVR and the GRPO family;
  - agent RL with tools and the design of the reward;
  - LoRA in RL and the dynamics of an RL run.
- An interactive page for the team explains the methods and gives the proposal. `docs/RL_methods_research.md` gets the summary after the decision.
- `LocalModel` gets the setting `temperature`. The default 0 keeps the greedy output of the baselines. A temperature above 0 samples from the full distribution (no top-k and no top-p).

### RL probe on Kaggle

- Add `src/rl_probe.py`. It measures the cost and the signal of RL for one model. It does not train the model.
- The probe uses 16 test tasks only for the measure. No test task goes into the train set, the validation set or a choice of settings.
- Jobs 41 to 49 ran the probe for all six models. The results are in `jobs/JOBS.md`.
- Before SFT, 0 to 38% of the groups of 8 rollouts have mixed rewards. Most groups have only zeros. Thus RL needs SFT first and a filter of the tasks by difficulty.
- The partial reward gives a signal in only 0 to 12.5% of the groups. The binary reward stays the main reward.
- In fp16 on a T4, the log-probabilities of the generation and of the forward pass differ by at most 0.037. No NaN occurred.
- Gemma 4: the per-layer lookup table (PLE) can stay in CPU memory. The weights on the GPU then fall from 9.5 GB to 5.1 GB (E2B), and E4B fits on one GPU.
- Gemma 4 gives the same log-probabilities with and without the KV cache, and in train mode.
- The Kaggle image has torchao 0.10. PEFT 0.21 stops with an ImportError for it. A job that uses PEFT must remove torchao first.
- The estimate is for 200 GRPO steps of 64 rollouts on two T4. The times are:

  | Model | Hours |
  |---|---|
  | Bielik 1.5B | 27 |
  | Gemma 4 E2B | 31 |
  | Gemma 4 E4B | 65 |
  | Qwen3.5-2B | 81 |
  | Bielik 4.5B | 136 |
  | Qwen3.5-4B | 207 |

- Decision: after SFT, the probe runs again on train or validation tasks. The team selects the models for RL from this second probe. An RL job saves a checkpoint and continues in the next job, because a Kaggle session stops after 12 h.

## 2026-11-13

- Branch `07-rl-method`. Jobs 51 to 61 measured the generation engine and the GPU layout of an RL step on two T4 GPUs. The results are in `jobs/JOBS.md` and `docs/RL_METHODS.md`.
- vLLM 0.33 runs on the T4 in fp16 for all six models. It needs its own environment. Gemma 4 needs a patch of the tile size, because the T4 has 64 KB of shared memory.
- vLLM writes 64 rollouts 2 to 9 times faster than `transformers` on one GPU. The success rates are the same.
- The log-probabilities of vLLM and of `transformers` differ by 0.0008 to 0.0027 on average, also with a LoRA adapter. The save and the load of an adapter take less than 1 s.
- Add to `src/rl_probe.py` the engines `vllm`, `pipeline` and `sleep`.
- Job 59 measured full RL steps (64 rollouts, vLLM on GPU 0 and the trainer on GPU 1) without an optimizer step. Job 61 tested a layout in which vLLM sleeps and two trainer copies use both GPUs. This layout failed three times, so the team does not use it.
- The backward pass takes most of each step. The estimate of 2026-11-12 is not correct. These times for 200 steps replace it:

  | Model | Layout | Hours |
  |---|---|---|
  | Bielik 1.5B | vLLM and trainer | 19 |
  | Gemma 4 E2B | `transformers` on two GPUs | 39 |
  | Gemma 4 E4B | `transformers` on two GPUs | 67 |
  | Bielik 4.5B | vLLM and trainer (estimate) | 53 |
  | Qwen3.5-2B | vLLM and trainer | 95 |
  | Qwen3.5-4B | vLLM and trainer (estimate) | 210 |

- Update the interactive page with these results.

## 2026-11-14

### Generator of the train boards and the company Curify

- Branch `40-e2-train-data` starts the work on the train boards and the validation boards (`idm-pro-028`, `idm-pro-030`).
- The train boards and the validation boards use six invented companies. Each company has its own domain.
- Add `src/boards.py`. It makes the boards from the hand-written content of a company. Run: `python -m src.boards`.
- The generator adds the ids, the account ids, the e-mail addresses, the dates, the sprints and the assignees. The same seed gives the same boards.
- The generator stops if a board breaks a rule of `docs/TASKS.md`. Each board must have these traps:
  - one person who is not active
  - two active persons with the same first name
  - exactly one `Cancelled` issue
  - summaries in Polish and in English
- The generator also stops if a project key, a summary or a person occurs on two boards, also on a test board.
- Add `data/companies/curify.json`: a telemedicine platform with 5 boards (`VID`, `RX`, `PAT`, `DOC`, `PAY`), 200 issues and 15 authors.
- The boards have 38 to 42 issues, so that the size is not always the same. The status mix is similar to the test boards.
- Add the boards `data/environments/train-{vid,rx,pat,doc,pay}.json`.
- 596 tests pass. 6 tests fail also on `main` without this change: 5 tests of `claude_cli` and `test_checksum_finds_a_change`.

### Train boards of Medix

- Add `data/companies/medix.json`: a network of medical centres with 5 boards (`REJ`, `LAB`, `RTG`, `IT`, `NFZ`), 200 issues and 15 authors.
- Add the boards `data/environments/train-{rej,lab,rtg,it,nfz}.json`.
- Medix has its own date of the board (`now`), so the sprint dates differ from the dates of Curify.
- The boards of Curify do not change when the generator runs again.

### Train boards of fizyka.online

- Add `data/companies/fizyka-online.json`: a research project with an AI app for physics in primary schools. It has 5 boards (`FIZ`, `NAU`, `ML`, `SZK`, `BAD`), 194 issues and 15 authors.
- Add the boards `data/environments/train-{fiz,nau,ml,szk,bad}.json`.
- Each company file now has `first_board_id`. Before, the board ids came from the order of the files, so a new file changed the ids of other companies.
- The generator stops if two boards have the same board id.
- The boards of Curify and Medix keep the ids of their last commit.

### Train boards of WiseAI

- Add `data/companies/wiseai.json`: a company with AI agents for customer service and sales. It has 5 boards (`BOT`, `DEMO`, `GRT`, `RAP`, `PLT`), 191 issues and 15 authors.
- Add the boards `data/environments/train-{bot,demo,grt,rap,plt}.json`.
- Most persons of WiseAI have Ukrainian names in the Latin form of their Jira profiles.

### Train boards of SolarDom

- Add `data/companies/solardom.json`: a telemarketing company that sells photovoltaic installations. It has 5 boards (`DIAL`, `LEAD`, `SKR`, `UMW`, `RODO`), 191 issues and 15 authors.
- Add the boards `data/environments/train-{dial,lead,skr,umw,rodo}.json`.
- The train split now has 25 boards of 5 companies, 976 issues and 75 authors.

### Validation boards of Housi

- Add `data/companies/housi.json`: one system for the property manager, the service companies and the residents. It has 3 boards (`USR`, `SRW`, `ZRZ`), 117 issues and 9 authors.
- Add the boards `data/environments/validation-{usr,srw,zrz}.json`. They are for the selection of the SFT settings, not for the training.
- No project key, summary or person of a validation board occurs on a train board or a test board.

### Train tasks of Curify

- Add the first 200 train tasks (`train-0001` to `train-0200`) in `data/tasks/train/`: `queries.json`, `solutions.json`, `expected.json` and `personas.json`.
- `personas.json` has the 75 authors of all train companies.
- Each board has 40 tasks with the mix of the test set: 15 `easy`, 20 `multi_step` and 5 `refusal`. The refusal kinds have the same counts as on the test set.
- The reference solutions show the skills that the baselines do not have:
  - A task without a key finds the project with `jira_get_agile_boards` first (117 tasks).
  - A search after an empty result uses another word or the correct Polish form (19 tasks).
  - Each sprint id, transition id and person comes from a tool result.
- A temporary script outside the repository made the files. It checked each task on the simulator:
  - No reference call gives an error, except the intended read in a `missing_entity` task.
  - The verifier gives `correct` or `correct_refusal`.
  - Each key, sprint id, transition id and person in a call occurs in the instruction or in an earlier result.
  - The expected answer of a `query` task agrees with the last tool result.
- The checks found 4 wrong expected values before the files were written. The issues had the priority `Highest`, not `High`.
- The instructions obey the rules of the review of the test set: an explicit action verb, a clear request for a new issue, full questions.

### Train tasks of Medix

- Add 200 train tasks of Medix (`train-0201` to `train-0400`). The tasks of Curify do not change.
- Each board has the same mix of types and categories as on Curify. The refusal kinds have the counts of the test set.
- 117 tasks find the project with `jira_get_agile_boards` first. 21 tasks search again after an empty result.
- One task searches again with a label and a status after an empty text search.
- The checks found one wrong expected number before the files were written.

### Train tasks of fizyka.online

- Add 200 train tasks of fizyka.online (`train-0401` to `train-0600`). The earlier tasks do not change.
- Each board has the same mix of types and categories as the other companies.
- 117 tasks find the project with `jira_get_agile_boards` first. 18 tasks search again after an empty result.
- All tasks passed the checks at the first build.

### Train tasks of WiseAI

- Add 200 train tasks of WiseAI (`train-0601` to `train-0800`). The earlier tasks do not change.
- Each board has the same mix of types and categories as the other companies.
- 117 tasks find the project with `jira_get_agile_boards` first. 20 tasks search again after an empty result.
- Two tasks search again with a label after an empty text search.
- All tasks passed the checks at the first build.

### Train tasks of SolarDom and the full train set

- Add 200 train tasks of SolarDom (`train-0801` to `train-1000`). The earlier tasks do not change.
- The train set now has 1000 tasks on 25 boards:
  - 375 `easy`, 500 `multi_step` and 125 `refusal` tasks
  - the refusal kinds have the same proportions as on the test set
  - 585 tasks find the project with `jira_get_agile_boards` first
  - 100 tasks search again after an empty result
- An extra check compared the keys in the answers of the 5 `ambiguous` refusals that use a search. All keys agree with the search results.

### Validation tasks of Housi

- Add 120 validation tasks (`validation-001` to `validation-120`) in `data/tasks/validation/`: `queries.json`, `solutions.json`, `expected.json` and `personas.json`.
- Each of the 3 validation boards has 40 tasks with the same mix as the train boards: 15 `easy`, 20 `multi_step` and 5 `refusal`.
- 71 tasks find the project with `jira_get_agile_boards` first. 14 tasks search again after an empty result.
- No validation instruction occurs in the train set.
- The same temporary script checked each task. All tasks passed at the first build.
- The team reviews the train set and the validation set later (`idm-pro-033` to `idm-pro-036`).

### Automatic checks of the train data

- `tests/test_tasks.py` now checks the test, train and validation splits (`idm-pro-032`). The checks of the temporary script are now in the tests.
- All splits: the reference solutions, the mix of difficulties, the categories, the refusal kinds, the authors and the rules of the instruction text.
- All pairs of splits: no board, instruction, issue summary or person occurs in two splits.
- The boards of the train and validation splits must be the output of `src/boards.py` for `data/companies/`.
- The train and validation splits have two more checks:
  - Each key, sprint id, transition id, project and person in a call comes from the instruction or from an earlier tool result.
  - The expected answer of a `query` task agrees with the last tool result. The answer of an `ambiguous` refusal names the issues of the last search.
- A test run with broken copies of tasks and boards found each of 9 errors.
- Fix `test_checksum_finds_a_change`. With `core.autocrlf`, the checkout has CRLF line ends, and the test added a second CR.
- `docs/TASKS.md` describes the new checks.
- 621 tests pass. 5 tests of `claude_cli` in `tests/test_models.py` fail also on `main`.

## 2026-11-15

- The team accepted the decisions of idm-pro-047. The list is in a comment of the issue and in `docs/RL_METHODS.md`:
  - GRPO in TRL with the DAPO and Dr. GRPO changes, and LoRA with rank 16;
  - a binary reward (a partial reward is a possible later variant);
  - no RFT round before GRPO;
  - vLLM and the trainer on separate GPUs for Bielik and Qwen, `transformers` on both GPUs for Gemma 4.
- The models for RL are open. The team selects them after the second probe on the SFT models.
- A comment in idm-pro-048 tells that the RL code must use these results.

## 2026-11-16

### Plan of the RL code (idm-pro-048)

- Add the OpenSpec change `e3-rl-training` on the branch `41-e3-rl-code`. The implementation follows in a separate session.
- The trainer is our own code, not the GRPO trainer of TRL. The loss must use the exact tokens of each turn, and TRL accepts one sequence for each rollout.
- The agent loop does not change. Thus the RL rollouts and the evaluation use the same loop, prompt and parsers.
- A rollout that stops at the context limit does not go to the loss. The system prompt with the tools alone has 4000 to 5200 tokens.
- The plan protects the runs against OOM: a sample length limit, a memory check before step 1 and a recovery in a step.
- A comment in idm-pro-048 tells the SFT task about `src/rl/tokens.py`.

### RL code (idm-pro-048)

- Add the package `src/rl/` from the OpenSpec change `e3-rl-training`:
  - `config.py`: the defaults of idm-pro-047, a stop on an unknown key, no test split in train mode;
  - `tokens.py`: samples from the exact tokens of each turn, and `conversation_tokens` for SFT;
  - `rollouts.py`: the reward and the group statistics, with the agent loop of the evaluation;
  - `grpo.py`: the Dr. GRPO advantage and the DAPO loss with log-probabilities in chunks;
  - `policy.py` and `engines.py`: the `vllm` engine and the `transformers` engine with two model copies;
  - `checkpoint.py` and `train.py`: checkpoints, `--resume`, the deadline, the memory check, the measure mode.
- The `transformers` backend of the model layer merges the LoRA adapters of `model.adapters`.
- Remove `src/rl_probe.py`.
- 32 new tests in `tests/test_rl.py`.
- Smoke jobs 63 to 75: all six models complete. Job 69 found a fault: chunks of 1024 positions need several GB for the logits of Gemma 4. The fix uses chunks of 256 positions. Now Gemma 4 E4B fits 8192 tokens in the backward pass.
- Acceptance jobs 77, 79, 81 and 83: all six models pass on the final code (see `jobs/JOBS.md`).
- The summary of the RL results comes after the real RL runs (idm-pro-049 and later).

## 2026-11-18

### Report of E1

- Branch `62-e1-report` adds `docs/E1_REPORT.md`. It is the document of the milestone E1.
- The report describes the project, the system, the test set and the models.
- It has the full content of `data/results/baseline/report-all-baseline-comparison.md`, with the figures.
- It adds a short list of the main errors of the local models.
- A second version makes the report shorter. It has only general statistics of the data.
- A third version adds the train set and the validation set to the statistics. The diagram now agrees with the code of the evaluation.

## 2026-12-02

### Review of the train set and the validation set (idm-pro-033 to idm-pro-036)

- FilipLangiewicz did the review of `train-0001` to `train-0500` and `validation-001` to `validation-060`.
- MikolajRowicki did the review of `train-0501` to `train-1000` and `validation-061` to `validation-120`.
- The team wrote the notes as comments on commit `096d341`. This change applies 11 instruction corrections. The solutions and the expected results do not change.
- Remove remarks that are not plausible or that add noise: `train-0510`, `train-0645`, `train-0650`, `train-0679`, `train-0886`.
- Replace the text of two `out_of_domain` refusals with other requests outside the domain: `train-0520`, `train-0640`. Thus each board keeps 40 tasks.
- Add the action verb "podaj" to `validation-005`.
- Write the action part in Polish in `validation-081`, `validation-086` and `validation-089`, as the rules of the test review tell.
- `train-0518` does not change. The ambiguous name "Lena" is the subject of this refusal task.

## 2026-12-03

### Short update results in the train set and the validation set (idm-pro-037)

- Branch `66-e2-sft-code` starts the work on the SFT code.
- Each `jira_update_issue` call of the train and validation solutions now has `return_fields` with the changed fields. Before, each update returned the full issue (about 1250 characters). Now it returns about 350 characters.
- The change affects 425 train calls and 49 validation calls. The instructions, the expected results and the grades do not change. The test split does not change, because it is frozen.
- `return_fields` is a parameter of `mcp-atlassian`. Thus the model can use it also on real Jira.
- A new test checks that each update call of the train and validation splits has `return_fields`.
- The token lengths of the full SFT samples (system prompt, tools, instruction and all turns) on the train split:

  | Model | Limit of a sample | Too long before | Too long after |
  |---|---|---|---|
  | Qwen3.5-2B | 12288 | 0 | 0 |
  | Qwen3.5-4B | 8192 | 41 | 19 |
  | Gemma 4 E2B | 12288 | 0 | 0 |
  | Gemma 4 E4B | 8192 | 25 | 2 |
  | Bielik 1.5B | 8192 | 39 | 12 |
  | Bielik 4.5B | 7168 | 75 | 38 |

- Most samples that are still too long are `bulk` tasks with many updates.
- 653 tests pass. 5 tests of `claude_cli` fail also on `main`.

### Plan of the SFT code (idm-pro-037)

- Add the OpenSpec change `e2-sft-training` on the branch `66-e2-sft-code`. The implementation follows in a separate session.
- The SFT run is our own loop in `src/rl/sft.py`. It uses the parts of `src/rl`: `Policy`, `conversation_tokens`, the two model copies, the checkpoints and the records.
- The samples come from a replay of the reference solutions with the agent loop and the simulator. Each reference call is one model turn.
- A check with the tokenizers of the three families showed that the masks of `conversation_tokens` are correct. The prompt of each turn is a prefix of the full conversation, and the mask includes the stop token of each turn.
- All models ignore the same 38 train tasks and 4 validation tasks. Their samples are too long for at least one model.
- The run checks the length of all samples before the first step. After the first step, no length rule can stop the run.
- The validation loss runs during each epoch. The score on the 120 validation tasks runs after each epoch. The best epoch gives the adapter.
- A comment in idm-pro-049 tells the RL work about `return_fields` and the ignored tasks.

### SFT code (idm-pro-037)

- Add `src/rl/sft.py` from the OpenSpec change `e2-sft-training`:
  - the config with the sections `model`, `agent` and `sft`, and the fixed list of 38 train tasks and 4 validation tasks that all models ignore;
  - the samples from a replay of the reference solutions with the agent loop and the simulator, one call in each model turn;
  - the length check before the weights load;
  - the update on two model copies, with the loss scale and the sync of the RL code;
  - the validation loss during an epoch and the score on the validation tasks after each epoch;
  - the checkpoints, `--resume`, the deadline and the adapters `best/` and `final/`.
- The replay of all 1120 train and validation tasks gives the grade `correct` for the three families. The parsed calls are the same as the reference calls.
- A validation that does not fit before the deadline goes to the next job. The time of the last validation gives the estimate.
- On equal validation scores, the lower validation loss gives the best epoch. Job 84 showed this case.
- `memory_check` in `src/rl/train.py` names the length key of the run.
- 19 new test functions (28 test cases) in `tests/test_rl.py`. A test with the real tokenizers checks the masks of the three families.
- 683 tests pass. 5 tests of `claude_cli` fail also on `main`.
- Smoke jobs 84, 86 and 88 and acceptance jobs 90, 92 and 94: all six models pass. The time of one step with 16 conversations:

  | Model | One step | Peak GPU memory | Peak RSS |
  |---|---|---|---|
  | Bielik 1.5B | 35 to 42 s | 5.2 GB | 7.2 GB |
  | Gemma 4 E2B | 91 to 107 s | 10.5 GB | 26.6 GB |
  | Bielik 4.5B | 95 to 111 s | 12.6 GB | 18.8 GB |
  | Qwen3.5-2B | 100 to 117 s | 8.5 GB | 8.6 GB |
  | Gemma 4 E4B | 133 to 154 s | 14.2 GB | 29.0 GB |
  | Qwen3.5-4B | 252 to 292 s | 13.5 GB | 17.7 GB |

- The score on the validation tasks is slow for models that repeat calls. Qwen3.5-2B needed up to 633 s for 8 tasks. The selection of the settings (idm-pro-038) must take this time into account.


## 2026-12-05

### Stop of the generation of Qwen3.5 at the end of a turn

- The validation score of Qwen after SFT was low (0.23 to 0.34), although the validation loss was low. Jobs 126, 130 and 132 found the cause.
- Job 126: with the reference prefix, the model predicts 99 to 100% of the model tokens, and the greedy generation gives the reference turn. The KV cache gives the same logits as a full pass.
- Job 130: in the agent loop, the conversation of the model leaves the reference at the first token of the first turn, from the same prompt.
- Job 132: the generation does not stop at `<|im_end|>`. After its tool call, the model writes a turn of the user and an answer. The parser of Qwen takes all text before `</think>` as thinking text. Thus the tool call is lost, and the false answer stays.
- Cause: the weights of Qwen3.5 have no `generation_config.json`, and `config.json` gives only `<|endoftext|>` as the end token. The other families have a generation config with the end of a turn.
- The error also affects the baselines of Qwen in E1: Qwen3.5-2B wrote 553 output tokens in each model turn, Gemma 4 E2B 38.
- Fix: `Family.stop_ids` gives the end tokens of the model config, the tokenizer and the end markers of the family. `LocalModel` and `Policy.sample` stop at these tokens. For Gemma 4 and Bielik, the set of end tokens does not change in practice.
- The SFT training of Qwen does not change: it does not generate. The validation scores of the Qwen runs and the test results of Qwen are not valid. The baselines of Qwen and the evaluations of the Qwen adapters run again.
- New tests: `test_stop_ids_add_the_end_of_a_turn` and a test with the real tokenizer of Qwen3.5.- Results with the fix: the baseline of Qwen3.5-2B is 0.135 (0.120 before). After SFT, the validation score of Qwen3.5-2B is 0.917, 0.892 and 0.908 for epochs 1 to 3 (0.31 to 0.34 before). The test score with the adapter of epoch 1 is 0.580 (0.280 before).
- The fix changes a result of E1: the baseline of Qwen3.5-4B is 0.440, not 0.265. Thus Qwen3.5-4B is the best local model before SFT, not Gemma 4 E4B (0.325). The E1 report and the comparison of the baselines must show the new values.
- The vLLM engine of RL also gets the end tokens of the family (`stop_token_ids`).

### Analysis of the errors after SFT (idm-pro-038)

- A control job (110) gave the same validation score for Bielik 1.5B with `src.evaluate` (0.825) as the SFT run (0.817). Thus the validation of the SFT run is correct.
- The test score is lower than the validation score for all models (for example 0.540 against 0.817). No test task, board, person or instruction occurs in the train data. The cause is the difference of the task sets:
  - The train and validation solutions find the project with `jira_get_agile_boards` first (585 of 1000 train tasks). The models learn this habit and use it also when the instruction gives the issue key.
  - In 91% of the train text searches, the search word is in the instruction in the same form. In the test, this is true for 74%. The models copy a word of the instruction, and in Polish this word often has another form than the summary.
  - After a search without a result, the models seldom search with another word. They stop with a refusal, or they repeat the same call.
- The errors on the test (200 tasks):

  | Model | Score | Tasks with an issue key (77) | Tasks without a key (123) | All searches empty | Issue found, wrong change | Stop by a loop rule |
  |---|---|---|---|---|---|---|
  | Bielik 1.5B | 0.540 | 62 | 46 | 24 | 40 | 27 |
  | Gemma 4 E2B | 0.560 | 68 | 44 | 27 | 34 | 11 |
  | Qwen3.5-2B | 0.580 | 64 | 52 | 25 | 30 | 30 |
  | Bielik 4.5B | 0.670 | 69 | 65 | 25 | 20 | 23 |
  | Gemma 4 E4B | 0.690 | 74 | 64 | 20 | 25 | 6 |

- The category `bulk` stays weak for all models (0.10 to 0.25). The search for a group of issues is too wide or too narrow.
- The test of the answers of `query` tasks found no answer with a list of candidates. Thus the soft check of the verifier does not raise the scores.
- Gemma 4 E4B needs `model.device: auto` in the evaluation, as in its baseline. Without it, the load runs out of GPU memory (job 116, version 1).- Qwen3.5-4B after epoch 1 of SFT, with the fix (job 146): validation score 0.917, test score 0.705. The corrected baseline has 0.440. Job 124 trains epochs 2 and 3.- Job 148 compared the end tokens before and after the fix on the real weights. Gemma 4 and Bielik have the same end tokens, so their results before the fix stay valid. Only the two Qwen models get `<|im_end|>`.- A paired test (McNemar, exact, two-sided) on the same 200 test tasks compares each baseline with its SFT adapter:

  | Model | Before | After | Correct only after | Correct only before | p |
  |---|---|---|---|---|---|
  | Bielik 1.5B | 0.050 | 0.540 | 98 | 0 | 6.3e-30 |
  | Gemma 4 E2B | 0.305 | 0.560 | 55 | 4 | 1.7e-12 |
  | Qwen3.5-2B | 0.135 | 0.580 | 90 | 1 | 7.4e-26 |
  | Bielik 4.5B | 0.120 | 0.670 | 110 | 0 | 1.5e-33 |
  | Gemma 4 E4B | 0.325 | 0.690 | 76 | 3 | 2.7e-19 |
  | Qwen3.5-4B (epoch 1) | 0.440 | 0.705 | 61 | 8 | 3.2e-11 |

- Each improvement is far above the noise. SFT breaks few tasks that the baseline solved (0 to 8 of 200).- Job 150 measured epochs 2 and 3 of Qwen3.5-4B with the fix: validation score 0.892 and 0.900. Epoch 1 (0.917) stays the best epoch. Thus the test result of Qwen3.5-4B after SFT is 0.705.
- The best epoch by the validation score: epoch 1 for Gemma 4 E2B, Gemma 4 E4B, Qwen3.5-2B and Qwen3.5-4B; epoch 3 for Bielik 1.5B and Bielik 4.5B. After epoch 1, the scores of the first four models change by at most 3 tasks of 120.

### Comparison before and after SFT (idm-pro-046)

- Add `src/sft_comparison.py`. It reads the `results.jsonl` files of the baseline and of the SFT test run of each model, checks that both have the same 200 tasks, and computes a paired test (McNemar).
- The script writes `data/results/sft/results_sft.csv` and four figures in `data/results/sft/figures/`.
- Add `data/results/sft/report-all-sft-comparison.md`: the scores before and after SFT, the task types, the categories, the validation against the test, and the errors after SFT.
- The baselines of Qwen in this comparison are the runs with the fix of the end tokens (jobs 134 and 136).
- Job 152 adds the digest of the test run of Qwen3.5-4B.


## 2026-12-05: Merge of the SFT code and decisions for E2

- PR #88 (SFT code, idm-pro-037) is in `main` (squash merge `1604255`). The tests gave 683 passes. The 5 tests of `claude_cli` fail also on `main`.
- Branch `68-e2-sft-settings` got `main` with a merge commit, not with a rebase. Thus the commit hashes in `jobs/JOBS.md` stay correct.
- Decision: the materials of E1 keep the old baselines of Qwen. The documents of E2 tell the corrected values and the reason.
- Decision: Mikolaj writes the reports of the six SFT test runs, with the `Why` cells.

## 2026-12-05: Reports of the SFT test runs

- Add `data/results/sft/report-sft-bielik-1-5b-v1-test.md` (idm-pro-042): the report of job 100 with the hand-written `Why` cells and the section "What SFT and RL must teach". The cells come from the digest of job 112.
- Add `data/results/sft/report-sft-bielik-4-5b-v1-test.md` (idm-pro-043): the report of job 114. The cells come from the digest of job 140.
- Add `data/results/sft/report-sft-qwen3-5-2b-v1-fix-test.md` (idm-pro-044): the report of the test run of job 138, with the fix of the end tokens. The cells come from the digest of job 144.
- Add `data/results/sft/report-sft-qwen3-5-4b-v1-e1-test.md` (idm-pro-045): the report of the test run of job 146 (epoch 1, with the fix of the end tokens). The cells come from the digest of job 152.
- Add `data/results/sft/report-sft-gemma-4-e2b-v1-test.md` (idm-pro-040): the report of the test run of job 110. The cells come from the digest of job 140.
- Add `data/results/sft/report-sft-gemma-4-e4b-v1-test.md` (idm-pro-041): the report of job 116. The cells come from the digest of job 142. All six SFT test runs now have a report.
- PR #89 opens the merge of branch `68-e2-sft-settings` into `main` (idm-pro-038 to idm-pro-046). The tests gave 685 passes, and the 5 tests of `claude_cli` fail also on `main`.

## 2026-12-06: Tests of the `claude` command on Windows

- The 5 tests of `claude_cli` failed on Windows with `WinError 193`. The tests start a fake `claude` command, which is a Python script with a `#!` line. Windows cannot start a script by this line.
- A fixture in `tests/test_models.py` starts such a script with `sys.executable` on Windows. On Linux and macOS, nothing changes. The code in `src/models.py` does not change.
- PR #89 (SFT results) is in `main`. After the merge of `main` into this branch, all 690 tests pass on Windows.

## 2026-12-06: Report of E2 goes back to review

- Revert the merge of PR #91. `docs/E2_REPORT.md` goes back to review on branch `72-e2-report` before the merge into `main`.

## 2026-12-06: README at the end of E2

- Update `README.md`: the status of the milestones, the results before and after SFT, the folders of the repository and the main commands.

## 2026-12-06: Report of the milestone E2

- Add `docs/E2_REPORT.md`: the SFT method and settings, the correction of the Qwen baseline, the score before and after SFT, the comparison with the external models, the gap between validation and test, and the main errors after SFT.

## 2026-12-06: Titles of the SFT figures

- The figures of the score by task type and by category did not tell the set of the tasks.
- `src/sft_comparison.py` adds "on the 200 test tasks" to the titles of `2-types-before-after.png` and `3-categories-after.png`. The script made the two figures again. The values do not change.

## 2026-12-06: Qwen baselines with the fix of the end tokens in E1

- Decision: the materials of E1 now use the baselines of Qwen with the fix of the end tokens (jobs 134 and 136). This decision replaces the decision of 2026-12-05. The report of E2 does not describe the correction any more.
- `src/results_table.py` reads jobs 134 and 136 for the two Qwen models. The script made `results_baseline.csv` and the six figures of the baselines again. Only the rows of Qwen change.
- `src/results_table.py` now uses the group of the model to find an external model. The new evaluation writes `total_cost_usd` also for a local model.
- `docs/E1_REPORT.md` and `report-all-baseline-comparison.md` show the new values. Qwen3.5-4B (0.440) is now the best local baseline. The gap to Haiku 5.5 is 0.345.
- Job 154 wrote the digest of the calls of jobs 134 and 136.
- `report-baseline-qwen3-5-2b-v3.md` and `report-baseline-qwen3-5-4b-v4.md` replace the old reports of Qwen. They have the hand-written `Why` cells and the section "What SFT and RL must teach".

## 2026-12-07: Two versions of the E1 report

- Decision: keep the original E1 report and the corrected E1 report.
- `docs/E1_REPORT.md` and `data/results/baseline/figures/` are again the original version of E1, as in `main`.
- Add `docs/E1_REPORT_CORRECTED.md`: the E1 report with the corrected Qwen baselines. Its figures are in `data/results/baseline/figures-corrected/`.
- `src/plot_baselines.py` writes to `figures-corrected/`. `report-all-baseline-comparison.md` and `results_baseline.csv` show the corrected values.
- The old reports of the Qwen baselines (`report-baseline-qwen3-5-2b-v2.md`, `report-baseline-qwen3-5-4b-v3.md`) are back next to the new reports.

## 2026-12-07: Method of the E2 report and the LoRA cover of Qwen3.5

- The E2 report now tells these facts: the test set is separate from the training data, the decoding is greedy, the settings were not tuned, the team reviewed all train and validation tasks, the size and the cover of the adapter, and no quantization.
- A check of the LoRA cover with the model configs at the pinned commits (meta device, no weights). The computed sizes are equal to `trainable_params` of the SFT runs:

  | Model | Adapter parameters | Part of the model | Linear weights with LoRA |
  |---|---|---|---|
  | Bielik 1.5B | 21.1 M | 1.32% | 100% |
  | Bielik 4.5B | 49.9 M | 1.05% | 100% |
  | Gemma 4 E2B | 24.2 M | 0.47% | 98% (no LoRA on the small per-layer input gates) |
  | Qwen3.5-2B | 10.9 M | 0.49% | 72% |
  | Qwen3.5-4B | 21.2 M | 0.47% | 72% |

- Cause for Qwen3.5: three of four layers use linear attention. Their projections (`in_proj_qkv`, `in_proj_z`, `in_proj_a`, `in_proj_b`, `out_proj`) are not in `LORA_TARGETS`. In these layers, only the MLP block gets LoRA. A full cover would give 16.8 M (2B) and 32.5 M (4B) parameters.
- The RL code uses the same `LORA_TARGETS`. Idm-pro-049 must decide if Qwen3.5 gets these projections. vLLM must support a LoRA on them.

## 2026-12-07: README and the two versions of E1

- The README names the original E1 report and `docs/E1_REPORT_CORRECTED.md`. The note on the Qwen baselines now points to the corrected E1 report.

## 2026-12-08: Frozen SFT adapters

- The six LoRA adapters of SFT v1 are now in the private Kaggle Models of `combainsidm`, variation `transformers/sft-v1`, version 1. Before, they were only in the outputs of the training kernels on four accounts. A new version of such a kernel would delete them.
- The sources are the adapters of the test runs: `best/` for Bielik and Gemma 4, `checkpoints/step-61/adapter` (epoch 1) for Qwen3.5.
- Each variation has a `manifest.json` with the source kernel, the epoch, the scores and the SHA-256 of each file. A download from another account gave the same SHA-256 for Qwen3.5-2B.
- The three other accounts can read the new variations, because the models were already shared with them.
- `docs/MODELS.md` has the table of the adapters and the config of a job that uses them.

## 2026-12-11: Plan of the adapter to real Jira (idm-pro-058) and selection of the tasks (idm-pro-062)

- Add the OpenSpec change `e3-remote-environment` on the branch `83-e3-real-jira`. The code follows after the review of the plan.
- The old Jira site does not exist any more. The plan uses a new Jira Cloud Free site with at most 10 users.
- Each test board has 7 or 8 persons, and no person is on two boards. Thus one site can hold only one board.
- Selection for real Jira: all 40 test tasks of the board `test-data`. The board has 7 persons, and its tasks have the same mix of categories as the full test set.
- On the simulator, the scores of `test-data` are nearest to the scores on all 200 tasks. The mean absolute difference over 17 reports is 0.031. The other boards have 0.036 to 0.082.
- No task of `test-data` uses a JQL with dates, and no answer depends on the author of a worklog or a comment.
- Task test-149 assigns the issues of the inactive person to another person. Jira cannot assign an issue to a person without access. Thus the reset adds this person to the access group for a short time.

## 2026-12-11: Adapter to real Jira (idm-pro-059 to idm-pro-061)

- Add `src/remote.py` from the OpenSpec change `e3-remote-environment`:
  - a REST client on `urllib`, with a retry after the status 429 and 5xx, and no token in an error message;
  - the comparison form of a board and a project, and the snapshot of a project as a `Board`;
  - the load of a board into an empty project, the reset to the board and the check of the setup and the tools;
  - the lock of a project and the command line `python -m src.remote {check,load,reset,snapshot,unlock}`.
- The evaluation gets the config section `environment` with `kind: remote`. It resets the project before each task and grades the task from two snapshots. A failed reset stops the run.
- Add `tests/test_remote.py` with a fake of the REST API. No test needs a Jira site or a model.
- On the fake site, the 40 reference solutions of `test-data` get the grade of the simulator from two snapshots. After each task, the reset gives the board again.
- `docs/JIRA_MCP.md` has the selection of the tasks, the setup of the site, the commands, and the costs and risks.
- The test on real Jira waits for a new Jira site.

## 2026-12-11: Demo video of a task on real Jira (idm-pro-075)

- Decision: the demo video is a replay of a recorded run on real Jira, not a live run. A live run on Kaggle needs a login to the Jira web page in the job.
- Add `src/demo_video.py`. It replays the calls of a trajectory through the real tool server and records the browser with Playwright.
- The subtitles tell what the agent says and does: the instruction, the text of the model, each call, each result or error, and the answer. A template gives the Polish text of a call, in italics.
- Playwright runs in a temporary environment of `uv` (`--with playwright==1.65.3`), so the lock and `.venv` do not change.
- Add `tests/test_demo_video.py`. The test of the video uses the simulator and a local page. Without Playwright, it is skipped.

## 2026-12-11: Rules of the new Jira site

- The team has a new Jira Cloud Free site. The code, the tests and the jobs use only the token of the agent account, a normal user without the global admin permission.
- Each operation of `src/remote.py` checks the account of the token before its first change. A wrong account or the admin permission stops the operation.
- The code reads only the three variables of the agent account from `.env`. The other secrets of the file never enter the process.
- The reset does not change the access of users any more. The agent cannot do it. A task that moves the issues of the inactive person makes the reset fail with a clear message.
- `metrics.json` does not record the site address, because the repository is public.
- Selection for real Jira: 20 of the 40 tasks of `test-data`, every second task of each category, without test-149. The mix of the categories and the difficulties is the same as in the full test set.
- Setup of the site with the admin API from a local machine: the project `DATA` (team-managed Scrum), the statuses and the transition ids 11 to 51 of the simulator, and the agent in the role `Administrator` of the project. One old account was removed. The site has 9 accounts.
- The default assignee of the new project was the project lead. Thus a new issue got an assignee, but on the simulator it has none. The admin set it to `Unassigned`, and the check of `src/remote.py` now stops on another value.
- The persona accounts: two accounts got the new names, four accounts are new, and the admin account is the persona Łukasz Ostrowski. The site has 8 accounts. The search for users shows a new name only some time after the change.
- A result line of a remote run now has `env_time_s`: the time of the reset and of the two snapshots. `time_s` stays the time of the agent run. `metrics.json` has the sum `total_env_time_s`.

## 2026-12-12: Names of the transitions on real Jira

- The transitions of the project `DATA` had the names of the workflow template: 11 "To Do" and 41 "Done", but 41 goes to `Cancelled`. A property `jira.i18n.title` replaced the names that the setup gave.
- Thus a model that wants `Done` can select 41 and get `Cancelled`. Gemma 4 E2B did this in test-131.
- The admin removed the property. Now the names are Backlog (11), In Progress (21), In review (31), Cancelled (41) and Done (51), as on the simulator.
- The check of `src/remote.py` now stops if the name of a transition is not the name of its status, or if an id goes to another status than on the simulator.
- Jobs 311 and 323 ran with the wrong names. Jobs 327 and 329 repeat the first two models. Job 325 started its tasks after the fix, so its result is valid.
- The client of `src/remote.py` now tries a request again after a broken connection (job 315), except a POST. The job scripts try a stopped variant two more times with `--resume`.

## 2026-12-12: Results on real Jira

- Five models ran on real Jira: Gemma 4 E2B (job 327), Bielik 1.5B (329), Qwen3.5-2B (325), Qwen3.5-4B (319) and Bielik 4.5B (321). Each job ran the base model, `sft-v1` and `rl-v1` on the same 20 test tasks.
- After RL, the scores on real Jira are 0.50 to 0.85. The mean score of the five models after SFT and after RL is the same as on the simulator.
- 17 of 300 grades are different on the two systems. McNemar gives p ≥ 0.5 for all pairs of runs.
- `status` in `fields` of `jira_update_issue` fails on the real server. The simulator accepts it. Bielik 4.5B after RL used the transition after the error.
- New file `docs/E3_REPORT_REAL_JIRA.md`: the goal, the method, the differences of the two systems, the results, the time and the errors.
- New file `data/results/real_jira/report-all-real-jira-comparison.md`: the comparison of all models. The reports of all runs are in the same folder. Only the RL reports have the `Why` cells.
- Gemma 4 E4B gets its run when its RL adapter is ready.

## 2026-12-12: Archive of the change e3-remote-environment

- The change `e3-remote-environment` is in `openspec/changes/archive/2026-12-12-e3-remote-environment/`. All 14 tasks are complete, and the test on real Jira passed.
- Before the archive, the spec got three rules from the work on the site: the names of the transitions, the default assignee and no second POST after a broken connection.
- New main spec `openspec/specs/remote-environment/spec.md`. The main spec `evaluation` has the remote environment.

## 2026-12-12: Demo videos on real Jira

- The browser of a video shows Jira as the author of the task sees it. The changes still come from the agent account. The first subtitle names the author.
- `src/demo_video.py login` can fill the login form. The password comes from the variable `JIRA_DEMO_PASSWORD`, and a code from the mailbox comes from a file. The login state stays in `.auth/`, which git ignores.
- The browser uses the identity of a normal Chrome browser and waits between the steps of a login. A headless browser tells the site its type, and this can cause a captcha.
- Fixes of the replay: the subtitle stays on the page after Jira changes the page, and a new issue key of the replay goes into the subtitles and the addresses of the pages.
- Four videos in `demo/` (5.4 MB), with their recorded runs in `demo/trajectories/`: test-148 and test-152 of Qwen3.5-4B after RL, test-142 of Qwen3.5-2B after RL (incorrect) and test-131 of Bielik 4.5B after RL.
- The E3 report tells that the agent works with its own account, and that a real deployment must work for the person who gives the task.

## 2026-12-12: Reference models on real Jira (job 333)

- Add `jobs/runs/2026-12-12_333_jira-reference/task.py`, a private benchmark task of Kaggle on `gpla77`. Only a benchmark task has the model proxy. The models and the settings are the same as in job 35.
- The task starts the real tool server and checks the account of the token, as the Jira jobs of the local models do. One model runs at a time.
- A reference report on a remote environment also gives the time of the resets and snapshots. Thus the time of the local models and of the reference models can be compared.
- Result on real Jira, 20 tasks: Haiku 5.5 0.75, Sonnet 5.5 0.95, Opus 5.5 0.95, Gemini 4 Argon 0.95. A test of Haiku 5.5 on 3 tasks gave the same grades as on the simulator.
- The cost was 3.72 USD of the free quota of the model proxy (10 USD for each day). The cost of the Claude models on real Jira is 2.9 to 4.5 times the cost on the simulator, because the service uses its cache much less.
- `src/jira_comparison.py` also writes `results_real_jira_reference.csv` and the figure `3-local-and-reference.png`. The reports of the reference models are `report-out-jira-<model>.md` in `data/results/real_jira/`.
- Kaggle keeps only the output of the last run of a benchmark task. Thus the task now writes small files `demo/<task>.json`. Job 335 got two tasks of the Argon run. A separate run of Haiku 5.5 on 3 tasks gave the files for its video.
- Three new videos in `demo/`: test-142 and test-151 of Gemini 4 Argon, test-137 of Haiku 5.5 (incorrect, but Bielik 4.5B after RL solves it).
- A video of Bielik 4.5B after RL on test-137, for a comparison with the video of Haiku 5.5 on the same task.
## 2026-12-08: RL settings of idm-pro-049 and the first RL jobs

Branch `79-rl-settings`. The plan is the comment of 2026-12-08 under issue #49.

- `src/verifier.py`: `strict_answer_check` checks a `query` answer strictly. Only the RL reward uses it:
  - `number`: exactly one distinct number. A number in an issue key or in a word (`p1`) does not count.
  - `time`: exactly one distinct time.
  - `person`: no other person of the board. The author of the task does not count.
  - `value`: the expected value is a complete word group, and no other status or priority occurs.
  - `keys`: no change.
- The strict check accepts all reference answers of the train and the validation tasks. A test checks this.
- `src/rl/config.py`: new keys `rl.strict_answers`, `rl.ignore_tasks` (default: the 38 long train tasks of SFT), `rl.eval_max_context_tokens` and `rl.eval_at_start`. `rl.eval_tasks: null` gives all validation tasks.
- The validation records `score` (the answer check of the evaluation, it selects `best/`), `score_strict`, `strict_rejects` and the score of each category. It runs at step 0, every 25 steps and after the last step.
- The vLLM server gets the higher limit of the train rollouts and the validation as `--max-model-len`. Each rollout has its own limit.
- A start check writes the stop ids and the LoRA cover into `run.json`. It stops the run in two cases:
  - the end of a turn is not a stop id;
  - the cover is below the value of the family (Bielik 0.99, Gemma 4 0.97, Qwen3.5 0.70).
- The RL deadline counts from the start of the process, as in SFT. A resumed run copies `best/` of the earlier job.
- Jobs 155 to 165: one job for each model, two models on each account (`combainsidm`: Qwen3.5, `gpla77`: Gemma 4, `jankombajn`: Bielik). Each job runs a smoke test of 2 steps first, then one hour of RL (Qwen3.5-4B: 1.5 hours).
- Job 167 (`pandrzej`): Gemma 4 E2B with the engine vLLM. The transformers engine samples one rollout at a time in each copy, so a step of Gemma 4 takes a long time.

## 2026-12-09: First RL jobs, fixes and the Gemma 4 E2B engine

- Fix: the merged weights for vLLM got the weight index of the base folder. The index names files that the folder does not have, so vLLM stopped (Qwen3.5, Bielik 4.5B). Commit `6008dab`.
- Fix: a group without a reward (a failure of the engine) stopped the run with a TypeError in the group statistics (job 165, step 3). Commit `484dee6`.
- New: `rl.skip_solved` and the task order of the epoch in the checkpoint (commit `a6ad0de`). `rl.epochs` and `rl.skip_solved` can change between the jobs of a run. The continuations use `rl.epochs: 3` and `rl.skip_solved: true`. Epoch 1 stays the same.
- The validation at step 0 gives the SFT validation score for all models. This shows a correct start:

  | Model | Step 0 | SFT | Minutes for a step | Groups with mixed rewards |
  |---|---|---|---|---|
  | Bielik 1.5B | 0.808 | 0.817 | 3 to 5 | 13% (2 steps) |
  | Bielik 4.5B | 0.858 | 0.858 | 6 to 7 | 20% |
  | Gemma 4 E2B (transformers) | 0.783 | 0.783 | 18 | 50% |
  | Gemma 4 E2B (vLLM) | 0.833 | 0.783 | 7 to 9 | 42% |
  | Gemma 4 E4B | 0.900 | 0.900 | 22 | 38% (1 step) |
  | Qwen3.5-2B | 0.917 | 0.917 | 15 | 53% |

- The start check passed for all models. LoRA cover: Bielik 1.0, Gemma 4 0.978 and 0.979, Qwen3.5 0.724 (2B) and 0.717 (4B).
- Gemma 4 E2B with the transformers engine has a problem. The log-probabilities of the sampler (`generate`) and of the trainer differ by 0.04 to 0.09 on average and by up to 22.
- With vLLM as the sampler and the same trainer, the difference is 0.0004 to 0.0018. Thus `generate` of transformers gives wrong log-probabilities for Gemma 4 E2B, and the trainer is correct. Gemma 4 E4B gives 0.0003 with `generate`.
- Decision: Gemma 4 E2B continues with the engine vLLM (variant `rl-gemma-4-e2b-v1b`). A step is also 2 times faster.
- Open question: the greedy validation of Gemma 4 E2B with vLLM gives 0.833, but the SFT validation with transformers gives 0.783. The evaluation uses `generate`. Job 177 checks the cause.

## 2026-12-09: Checkpoint after each step

- Job 171 (Gemma 4 E4B, part 2) stopped at step 17 with a CUDA error (illegal memory access) in the backward pass. The save after the error also failed. The last checkpoint was step 1, so 15 steps (about 8 h of GPU time) were lost.
- Fix (commit `f9875c7`):
  - An RL job saves a checkpoint after each step (`rl.save_every: 1`). A save takes some seconds, and a step takes 3 to 25 minutes.
  - An old checkpoint keeps its adapter only at a validation step. The other old checkpoints are removed, so the output stays small.
  - The save comes before the validation.
  - `rl.save_every` and `rl.keep_checkpoints` are run-length keys, so a resumed run can change them.
  - After an error, `run.py` starts the run again from its own last checkpoint, up to 4 attempts. The deadline counts from the start of the job (`RL_JOB_START`), so a new attempt does not move it.
- Job 189 continues Gemma 4 E4B from step 1 with these changes.
- Weekly GPU quota at 09:15 UTC: `combainsidm` 23.8 h, `gpla77` 19.2 h, `jankombajn` 20.5 h, `pandrzej` 20.3 h of 30 h. The refresh is on 2026-12-12 at 00:00 UTC. The deadline of each new job must end before the quota, because a stop by the quota can lose the output.

## 2026-12-09: Selection of `learning_rate` and the results of part 2

- Two variants with `learning_rate` 3e-5 (all other settings the same) ran next to the main runs with 1e-5:

  | Model | Variant | Step 25 | Step 50 | Step 75 | Step 100 | Step 125 | Step 150 |
  |---|---|---|---|---|---|---|---|
  | Qwen3.5-2B | 1e-5 (job 175) | 0.900 | 0.900 | 0.892 | | | |
  | Qwen3.5-2B | 3e-5 (job 185) | 0.850 | 0.850 | 0.867 | | | |
  | Bielik 1.5B | 1e-5 (job 181) | 0.825 | 0.825 | 0.842 | 0.842 | 0.833 | 0.850 |
  | Bielik 1.5B | 3e-5 (job 183) | 0.825 | 0.825 | 0.850 | 0.842 | 0.817 | 0.833 |

- Decision: all runs keep `learning_rate` 1e-5. The higher value makes Qwen3.5-2B worse by 3 to 8 tasks of 120. For Bielik 1.5B it gives the same best score with more change.
- Results of part 2 (validation, 120 tasks; step 0 is the start model):

  | Model | Last step | Step 0 | Best (step) |
  |---|---|---|---|
  | Bielik 1.5B | 161 | 0.808 | 0.850 (150) |
  | Bielik 4.5B | 100 | 0.858 | 0.858 (0) |
  | Gemma 4 E2B (vLLM) | 100 | 0.833 | 0.867 (100) |
  | Qwen3.5-2B | 83 | 0.917 | 0.917 (0) |

- In epoch 2, `rl.skip_solved` raises the share of groups with mixed rewards of Bielik 1.5B from about 0.3 to 0.5 to 0.75.

## 2026-12-09: Results of RL for Bielik 1.5B

- The RL run of Bielik 1.5B is complete: 188 steps in 3 epochs (121, 39 and 28 steps), jobs 181, 195 and 211. The last validation score is 0.833. The best score is 0.850 at step 150.
- Job 213 measured the adapter `best/` (step 150) with the same procedures as SFT:

  | Measurement | SFT (`sft-v1`) | After RL | Change |
  |---|---|---|---|
  | Validation (120 tasks, SFT procedure) | 0.817 | 0.858 | +5 tasks |
  | Test (200 tasks, `src.evaluate`) | 0.540 | 0.545 | +1 task |

- On the test, RL gave 9 new correct tasks and lost 8 other tasks. Thus the change on the test is in the range of noise.
- By category on the test: `update` +4, `log` +1, `bulk` +1, `sprint` -3, `workflow` -2. The share of `loop_same` stops went from 25 to 28 tasks.
- The validation selected the step of `best/`, so the gain on the validation is partly a selection effect. The test result is the correct measure.
- Job 207 (Bielik 4.5B, part 3) waited in the Kaggle queue for more than 2.5 h. Job 215 does the same part on `mikoajrowicki`. The config of job 207 has a new name, so job 207 stops after the setup if it starts.

## 2026-12-10: End of three RL runs

- Three RL runs are complete after 3 epochs:

  | Model | Steps | Step 0 | Best (step) | Last step | Solved tasks |
  |---|---|---|---|---|---|
  | Gemma 4 E2B (vLLM) | 196 | 0.833 | 0.900 (196) | 0.900 | 787 of 962 |
  | Qwen3.5-2B | 190 | 0.917 | 0.942 (175) | 0.908 | 824 of 962 |
  | Bielik 4.5B | 161 | 0.858 | 0.858 (0) | 0.842 | 865 of 962 |

- RL did not raise the validation score of Bielik 4.5B. Its `best/` is the start model. Thus job 243 measures `final/` (step 161), and the SFT test (job 114) is the result of `best/`.
- Jobs 241, 243 and 245 measure the three models with the procedures of SFT (validation and test).
- Open runs: Qwen3.5-4B is at step 105 (best 0.958 at step 25), Gemma 4 E4B is at step 27 (0.908 at step 25, step 0 had 0.900).
- The account `nataliachoszczyk` now runs RL jobs (jobs 237 and 239).
- No job ran from 01:00 to 09:00 on 2026-12-10, because the control session stopped.

## 2026-12-10: Results of RL for Gemma 4 E2B

- Job 241 measured the adapter `best/` of Gemma 4 E2B (step 196) with the same procedures as SFT:

  | Measurement | SFT (`sft-v1`) | After RL | Change |
  |---|---|---|---|
  | Validation (120 tasks, SFT procedure) | 0.783 | 0.825 | +5 tasks |
  | Test (200 tasks, `src.evaluate`) | 0.560 | 0.605 | +9 tasks |
  | Test, `easy` (72 tasks) | 0.819 | 0.861 | +3 tasks |
  | Test, `multi_step` (103 tasks) | 0.282 | 0.379 | +10 tasks |
  | Test, `refusal` (25 tasks) | 0.960 | 0.800 | -4 tasks |

- On the test, RL gave 18 new correct tasks and lost 9 other tasks. The sign test gives p = 0.12. Thus the gain is probable, but not certain.
- The gain is in `update` (+5), `query` (+4), `create` (+3) and `workflow` (+3). The loss is mostly in `refusal` (-4).
- A possible cause of the loss: with `rl.skip_solved`, epochs 2 and 3 use only the tasks that the model did not solve. The model solves most refusal tasks in epoch 1, so the later epochs train almost only on tasks that need tool calls.
- The mean number of steps went from 3.5 to 4.1. The time of the test went from 2970 s to 3701 s.
- Job 237 (Gemma 4 E4B, part 6) stayed in the Kaggle queue of `nataliachoszczyk` for more than one hour. Job 247 runs the same part on `nchoszczyk`. The config of job 237 has a new name, so job 237 stops after the setup if it starts.

## 2026-12-10: Results of RL for Qwen3.5-2B and Bielik 4.5B

- Job 245 measured the adapter `best/` of Qwen3.5-2B (step 175). Job 243 measured the adapter `final/` of Bielik 4.5B (step 161), because its `best/` is the start model. Both jobs used the procedures of SFT:

  | Measurement | Qwen3.5-2B SFT | Qwen3.5-2B RL | Bielik 4.5B SFT | Bielik 4.5B RL |
  |---|---|---|---|---|
  | Validation (120 tasks) | 0.917 | 0.933 | 0.858 | 0.842 |
  | Test (200 tasks) | 0.580 | 0.660 | 0.670 | 0.705 |
  | Test, `easy` (72) | 0.861 | 0.889 | 0.889 | 0.917 |
  | Test, `multi_step` (103) | 0.330 | 0.456 | 0.476 | 0.524 |
  | Test, `refusal` (25) | 0.800 | 0.840 | 0.840 | 0.840 |
  | New correct tasks / lost tasks | | 18 / 2 | | 9 / 2 |
  | Sign test | | p < 0.001 | | p = 0.065 |

- Qwen3.5-2B has the largest gain of RL up to now: +16 tasks on the test. Most of the gain is in `multi_step` (+13 tasks).
- Bielik 4.5B: the validation score went down by 2 tasks, but the test score went up by 7 tasks. Thus the validation set of 120 tasks is too small to select the step of a model with this precision.
- RL also decreased the `loop_same` stops: Qwen3.5-2B from 29 to 21 tasks, Bielik 4.5B from 23 to 16 tasks.
- The mean number of steps in a task went up by about 0.6 for the two models. The time of the test went up by 20% to 30%.
- Summary of the test after RL up to now (SFT in brackets):
  - Bielik 1.5B: 0.545 (0.540)
  - Gemma 4 E2B: 0.605 (0.560)
  - Qwen3.5-2B: 0.660 (0.580)
  - Bielik 4.5B: 0.705 (0.670)
- Job 239 (Qwen3.5-4B, part 5) stayed in the Kaggle queue of `nataliachoszczyk` for more than 3 h. Job 249 runs the same part on `nchoszczyk`.

## 2026-12-10: Reports of the RL test runs

- Job 251 (CPU) wrote a digest of the tool calls of the four RL test runs (jobs 213, 241, 243 and 245). `trajectories.jsonl` stayed on Kaggle.
- Add four reports to `data/results/rl/`, with the hand-written `Why` cells and the section "What SFT and RL must teach":
  - `report-rl-bielik-1-5b-v1-test.md` (idm-pro-053)
  - `report-rl-gemma-4-e2b-v1b-test.md` (idm-pro-051)
  - `report-rl-bielik-4-5b-v1-test.md` (idm-pro-054)
  - `report-rl-qwen3-5-2b-v1a-test.md` (idm-pro-055)
- The errors that stay after RL are similar in all four models:
  - a JQL without the label of the request, so a list, a count or a bulk change takes wrong issues;
  - the same empty search of an inflected Polish word until the loop rule;
  - a label update that removes the old labels;
  - a comment text in the worklog, or a comment with extra words.
- Gemma 4 E2B: of the 5 incorrect refusal tasks, 2 ambiguous requests moved the first search result to Done. The other 3 tasks failed for different causes, for example a text before the word ODMOWA.

## 2026-12-11: Results of RL for Qwen3.5-4B

- The RL run of Qwen3.5-4B is complete after 3 epochs (167 steps). The run had 7 parts: jobs 155, 187, 201, 231, 249, 257 and 263. Each part continued from the last checkpoint of the part before it.
- The best validation score is 0.967 at step 150. The score at step 167 is the same, thus `best/` stays the adapter of step 150.
- Job 265 measured the adapter `best/` with the procedures of SFT. The SFT values come from job 146:

  | Measurement | SFT | RL |
  |---|---|---|
  | Validation (120 tasks) | 0.917 | 0.958 |
  | Test (200 tasks) | 0.705 | 0.770 |
  | Test, `easy` (72) | 0.931 | 0.931 |
  | Test, `multi_step` (103) | 0.495 | 0.631 |
  | Test, `refusal` (25) | 0.920 | 0.880 |
  | New correct tasks / lost tasks | | 16 / 3 |
  | Sign test | | p = 0.004 |

- Most of the gain is in `multi_step` (+14 tasks). The categories with the largest gain are `bulk` (0.30 to 0.45) and `workflow` (0.40 to 0.55).
- RL lost 2 `refusal` tasks and gained 1 `refusal` task.
- The `loop_same` stops went down from 13 to 11 tasks, and the `max_steps` stops from 3 to 1 task.
- The mean number of steps in a task went up from 4.23 to 4.53. The time of the test went up by 13%.
- For Qwen3.5-4B, Qwen3.5-2B and Gemma 4 E2B, the best validation score came from epoch 2 or epoch 3. Thus Gemma 4 E4B also trains for 3 epochs (decision in idm-pro-052).
- Gemma 4 E4B is at step 87 of 121 in epoch 1. CUDA errors in the backward pass stop one or two attempts in each part. The next attempt continues from the last checkpoint.
- Add the report `data/results/rl/report-rl-qwen3-5-4b-v1a-test.md` (idm-pro-056), with the hand-written `Why` cells and the section "What SFT and RL must teach". The digest of job 269 gave the tool calls. Of the 46 incorrect tasks, most use a JQL without the label of the request, repeat an empty search, or add extra words to a comment.

## 2026-12-11: Comparison before and after RL (draft)

- Add `src/rl_comparison.py` (idm-pro-057). It makes `data/results/rl/results_rl.csv` and five figures in `data/results/rl/figures/`. The baseline runs and the SFT runs come from `src/sft_comparison.py`, so both comparisons use the same runs.
- The script checks that the three runs of each model have the same 200 test tasks, that the last RL job is complete, and that the evaluation uses the adapter of the last RL job.
- Add `data/results/rl/report-all-rl-comparison.md` in the form of `report-all-sft-comparison.md`. The rows of Gemma 4 E4B show "in progress". When the RL run of Gemma 4 E4B is complete, add its jobs to `RL_RUNS`, run the script again and update the text.
- The figures use the colors of the SFT figures for "Before SFT" and "After SFT", and a third color for "After RL".
- A check against `results_sft.csv`, the `metrics.json` files and the tables of the RL reports found no difference.
- The RL comparison now has the same sections as the SFT comparison, with the section "Errors after RL". The script counts these errors for the SFT runs and the RL runs with one rule. Four of five columns give the same SFT values as `report-all-sft-comparison.md`. The column "Issue found, wrong change" differs by 1 to 3 tasks, because the SFT report used another rule.

## 2026-12-11: Report of the milestone E3 (draft)

- Add `docs/E3_REPORT.md` in the form of `docs/E2_REPORT.md`: the goal, the RL method, the results before SFT, after SFT and after RL, the comparison with the external models, the validation and the main errors after RL.
- The report uses the figures and the numbers of `data/results/rl/` (branch `79-rl-settings`). The rows of Gemma 4 E4B show "in progress".
- The test on real Jira will have its own report.
## 2026-12-11: Frozen RL adapters

- The five LoRA adapters of RL v1 are now in the private Kaggle Models of `combainsidm`, variation `transformers/rl-v1`, version 1. Before, they were only in the outputs of the RL jobs on five accounts.
- The sources are the adapters of the test runs: `best/` for Bielik 1.5B, Gemma 4 E2B, Qwen3.5-2B and Qwen3.5-4B, `final/` for Bielik 4.5B.
- Each variation has a `manifest.json` with the source kernel, the step, the scores and the SHA-256 of each file. Job 273 on `jeronimoo` read all five variations and found the same SHA-256 for all 15 files.
- The upload went one adapter at a time. The local copy of each adapter was deleted after its upload.
- `docs/MODELS.md` has the table of the RL adapters and the config of a job that uses them.

## 2026-12-12: RL of Gemma 4 E4B stopped after epoch 1

- The RL run of Gemma 4 E4B had 125 steps in 11 parts: jobs 159, 171, 189, 223, 233, 247, 255, 261, 267, 271 and 277. Epoch 1 ended at step 121. Job 277 used `rl.steps: 125`, so it stopped after the validation of step 125.
- The validation score during RL did not go up in epoch 1:

  | Step | 0 | 25 | 50 | 75 | 100 | 125 |
  |---|---|---|---|---|---|---|
  | Validation (120 tasks) | 0.900 | 0.908 | 0.900 | 0.900 | 0.900 | 0.908 |

- The best validation score is 0.908 at step 25. Step 125 has the same score, thus `best/` stays the adapter of step 25. In 5 of 8 categories, the validation score did not change for one task in all 125 steps.
- Job 275 measured the adapter `best/` with the procedures of SFT. The SFT values come from job 116:

  | Measurement | SFT | RL |
  |---|---|---|
  | Validation (120 tasks) | 0.900 | 0.908 |
  | Test (200 tasks) | 0.690 | 0.675 |
  | Test, `easy` (72) | 0.972 | 0.958 |
  | Test, `multi_step` (103) | 0.427 | 0.427 |
  | Test, `refusal` (25) | 0.960 | 0.880 |
  | New correct tasks / lost tasks | | 3 / 6 |
  | Sign test | | p = 0.51 |

- The change of the test score is noise. RL lost 2 `refusal` tasks. The `loop_same` stops went up from 6 to 13 tasks.
- The 125 steps took 72 GPU hours on 2 T4 GPUs, without the evaluation. Nine CUDA errors (illegal memory access) stopped an attempt. After eight of them, the next attempt continued from the last checkpoint. The error in job 171 lost steps 2 to 16.
- The team stopped the run after epoch 1 for three reasons: the validation score did not go up, the training was very slow on the limited compute resources, and the CUDA errors stopped the jobs. The estimate for all 3 epochs is 113 GPU hours (about 169 steps). The estimate uses the mean time of the 4 steps of epoch 2: 0.90 hours, against 0.48 hours in epoch 1. Epoch 2 has only the tasks that were not solved in epoch 1.
- Job 279 made the digest of the tool calls of the test run of job 275.
- Add the report `data/results/rl/report-rl-gemma-4-e4b-v1a-test.md` (idm-pro-052), with the hand-written `Why` cells and the section "What SFT and RL must teach". Of the 65 incorrect tasks, most search the topic in the summary and not in the labels, repeat an empty search, or put the comment into the worklog.
- `src/rl_comparison.py` now has the jobs of Gemma 4 E4B, the evaluation of job 275 and the estimate for all epochs. The evaluation can take `best/` from an earlier job of the run, if the best step is not after the end of that job. The figures and `report-all-rl-comparison.md` now show all six models, with the note \*\* for Gemma 4 E4B.
- The adapter `best/` of step 25 is now in the Kaggle Model `combainsidm/idm-pro-gemma-4-e4b`, variation `transformers/rl-v1`, version 1. `docs/MODELS.md` has its row. Job 281 on `jankombajn` read the variation and found the same SHA-256 for all 3 files. The local copy of the adapter was deleted after the upload.

## 2026-12-12: E3 report with Gemma 4 E4B

- `docs/E3_REPORT.md` now has the RL result of Gemma 4 E4B: test 0.675 (SFT: 0.690), step 25, 72 GPU hours, with the note \*\* for the stop after epoch 1. The figures come from `src/rl_comparison.py` on branch `79-rl-settings`.

## 2026-12-12: Gemma 4 E4B on real Jira (job 337)

- Job 337 tested Gemma 4 E4B on the 20 tasks of `test-data` on real Jira: the base model, `sft-v1` and `rl-v1`, with `device: auto` as on the simulator. Each variant finished in one try, without errors.
- Result on real Jira: base 0.30, `sft-v1` 0.75, `rl-v1` 0.75. On the simulator, the same 20 tasks give 0.35, 0.75 and 0.75. On real Jira, `rl-v1` gives the same grade as `sft-v1` in all 20 tasks.
- The job ran on `combainsidm`. A copy on `gpla77` waited 40 minutes in the queue. The team deleted it, and Kaggle cancelled its session. `run.py` writes a claim into the project, so a second copy stops before it changes the project.
- Add the reports `data/results/real_jira/report-jira-gemma-4-e4b-{base,sft,rl}.md`. The RL report has the hand-written `Why` cells.
- `src/jira_comparison.py` now has Gemma 4 E4B. The figures are wider, because 6 models need more space for the labels.
- The comparison and `docs/E3_REPORT_REAL_JIRA.md` now have all six models. The mean of 6 models after RL is 0.71 on the simulator and 0.72 on real Jira. 20 of 360 grades are different on the two systems, and McNemar gives p ≥ 0.5 for all 18 pairs.
- Merge `main` into the branch `83-e3-real-jira` after the job, so the six Jira runs use the same code.
- `results_real_jira.csv` now has all ten models, as `results_baseline.csv`: the column `group` is `local` or `external`. The reference models have no SFT and no RL, so their values are in the `base_` columns. The file `results_real_jira_reference.csv` is removed. All columns now also have the cost and the tokens.
- The time figure and the time tables of the two reports of real Jira no longer show the reset and the snapshots. These steps belong to the test, not to the work for the user. The CSV file keeps their values.

## 2026-12-13: Final report (idm-pro-071)

- Add `docs/FINAL_REPORT.md`: the report of the full project. It has the problem, the system, the data, the method, the results of all phases, the error analysis, the answers to the questions of the project and the limits.
- Add `src/final_comparison.py`. It reads the four result tables of the baseline, SFT, RL and real Jira, and it does not read the reports. It stops if two tables have different values for the same model and stage. It writes `data/results/final/results_final.csv` (one row for each model and stage) and six figures in `data/results/final/figures/`. It prints all tables of the report.
- No result table has the hours of SFT. The script reads them from `status.json` of the SFT runs of the frozen adapters. A run that continued in a second job gets the sum of both jobs. SFT took 3.9 to 21.0 hours, and SFT and RL together took 280.4 hours for the six models.
- The issue now names `docs/FINAL_REPORT.md` and not `data/results/report-final.md`. The other milestone reports are also in `docs/`.
- Rewrite `README.md` for the end of the project. It now starts with the question and the results of all phases, then shows the system, the demo videos and the documents. The parts about the code and the commands are short and at the end.
