# E3: Test on real Jira

## Goal

All models learned only on the simulator. In E3, we run them on a real Jira Cloud site with the real tool server `mcp-atlassian` 0.23.1. The test shows if the gain of SFT and RL stays on a real system. The models did not see this system before the test.

Each model runs in three variants: before SFT (base), after SFT (`sft-v1`) and after RL (`rl-v1`). All variants do the same 20 test tasks. We compare each result with the result of the same model on the same 20 tasks on the simulator.

## Method

```mermaid
flowchart LR
    B["Board test-data<br/>(40 issues, 4 sprints, 7 persons)"] --> L["Load into the<br/>Jira project DATA"]
    L --> R["Reset and snapshot<br/>before each task"]
    R --> A["Agent loop + model<br/>(Kaggle GPU)"]
    A --> S["mcp-atlassian 0.23.1<br/>(14 tools)"]
    S --> J["Jira Cloud Free"]
    J --> F["Snapshot after the task"]
    F --> V["Verifier<br/>(same rules)"]
```

- **Site:** one Jira Cloud site with the Free plan. The plan permits at most 10 users. The test costs no money.
- **Project:** `DATA`, a team-managed Scrum project with the content of the test board `test-data`. The issue keys, the statuses, the transition ids (11 to 51), the priorities, the sprints and the persons are the same as on the simulator.
- **Accounts:** the code uses only the token of an agent account, a normal user without the admin permission. Each operation checks this before its first change. The 7 persons of the board are separate accounts. The former employee of the board has no access to Jira.
- **Tasks:** 20 of the 40 test tasks of `test-data`, every second task of each category. The selection has 7 `easy`, 10 `multi_step` and 3 `refusal` tasks, the same mix as the full test set. It does not have test-149, because only an admin can give back the issues of the former employee.
- **Reset:** before each task, the code gives the project the state of the board and compares the full project with the board. A difference stops the run.
- **Grade:** the verifier compares two snapshots of the project, before and after the task, with the rules of the simulator.
- **Settings:** the prompt `v3`, `float16`, greedy generation, at most 25 tool calls, the same adapters as in the SFT and RL reports. The tool list comes from the real server as it is.
- **Runs:** one Kaggle job for each model, with the three variants one after the other. Only one run at a time can use the project.

The setup, the commands and the risks are in `docs/JIRA_MCP.md`, section "Test on real Jira". The code is in `src/remote.py`, `src/evaluate.py` and `src/jira_comparison.py`.

## Differences between the simulator and real Jira

The tasks and the start state are the same. The system is different:

| Item | Simulator | Real Jira |
|---|---|---|
| Ids | board 14, sprints 71 to 74 | board 34, sprints 35 to 38, other ids of issues and accounts |
| New issues | always DATA-41 | the next free number (Jira does not use a deleted number again) |
| Tool list | the order of `data/mcp_atlassian_tools.json` | another order; the default of the argument `fields` has a new order at each start of the server |
| `assignee` in `additional_fields` of `jira_create_issue` | ignored | error "got multiple values for keyword argument 'assignee'" |
| `jira_search_assignable_users` without `project_key` | works | error "Exactly one of project_key or issue_key must be provided" |
| Issue key that is not a key (for example "Wykres") | error of the issue search | error of the argument check of the server |
| `status` in `fields` of `jira_update_issue` | changes the status | error "Could not find transition to status 'Done'", also when `Done` is in the list |
| Board type | `scrum` | `simple` (a team-managed board) |
| Users | only the persons of the board | also the agent account |
| Time | no network | a request to Jira for each tool call |

## Results

![Score on the simulator and on real Jira](../data/results/real_jira/figures/1-sim-and-jira.png)

| Model | Base: simulator | Base: Jira | SFT: simulator | SFT: Jira | RL: simulator | RL: Jira |
|---|---|---|---|---|---|---|
| Gemma 4 E2B | 0.30 | 0.25 | 0.50 | 0.50 | 0.55 | 0.50 |
| Bielik 1.5B | 0.10 | 0.05 | 0.70 | 0.75 | 0.75 | 0.75 |
| Qwen3.5-2B | 0.25 | 0.15 | 0.55 | 0.60 | 0.65 | 0.65 |
| Qwen3.5-4B | 0.55 | 0.45 | 0.80 | 0.75 | 0.80 | 0.85 |
| Bielik 4.5B | 0.10 | 0.10 | 0.70 | 0.65 | 0.75 | 0.80 |
| Gemma 4 E4B | 0.35 | 0.30 | 0.75 | 0.75 | 0.75 | 0.75 |
| Mean of 6 models | 0.28 | 0.22 | 0.67 | 0.67 | 0.71 | 0.72 |

- The models keep the full gain of SFT and of RL on real Jira. After SFT and after RL, the mean score is the same as on the simulator.
- The best model on real Jira is Qwen3.5-4B after RL (0.85).
- Gemma 4 E4B gets 0.75 after SFT and after RL on the two systems. On real Jira, its RL adapter (step 25, the run stopped after epoch 1) gives the same grade as `sft-v1` in all 20 tasks.
- Before SFT, the score on Jira is 0.06 lower. The base models react more to small changes of the input, for example other ids and another order of the tools.
- 20 of 360 grades are different on the two systems: 9 of 120 before SFT and 11 of 240 after SFT or RL. No difference is above the noise: McNemar gives p ≥ 0.5 for all 18 pairs of runs.
- One task is 0.05 of the score. Thus a difference of 1 to 3 tasks is noise.

The comparison of all models, with the counts of tasks and the score by task type, is in `data/results/real_jira/report-all-real-jira-comparison.md`. The reports of each run are in `data/results/real_jira/`.

## Reference models

The reference models of the baseline did the same 20 tasks on real Jira (job 333), with the settings of job 35. They run in a private benchmark task of Kaggle, because only this kind of job has the model proxy of Kaggle.

![Local models after RL and reference models on real Jira](../data/results/real_jira/figures/3-local-and-reference.png)

| Model | Simulator | Real Jira | Time of a task on Jira (s) | Cost on Jira (USD) |
|---|---|---|---|---|
| Haiku 5.5 | 0.70 | 0.75 | 9.3 | 0.05 |
| Sonnet 5.5 | 0.95 | 0.95 | 10.3 | 0.88 |
| Opus 5.5 | 0.95 | 0.95 | 11.6 | 1.81 |
| Gemini 4 Argon | 1.00 | 0.95 | 25.0 | 0.97 |
| Qwen3.5-4B after RL (local) | 0.80 | 0.85 | 39.6 | 0 |

- The reference models also keep their score on real Jira.
- The best local model (0.85) is between Haiku 5.5 (0.75) and Sonnet 5.5 (0.95). The local models cost no money, but a task takes 17 to 40 s on a T4 GPU.
- On real Jira, the Claude models use the cache of the service much less than on the simulator. Thus their cost is 2.9 to 4.5 times higher. The details are in `data/results/real_jira/report-all-real-jira-comparison.md`.
- The reports of the reference models are `data/results/real_jira/report-out-jira-<model>.md`. They have no `Why` cells, as the reports of the baseline.

## Time

![Time of a task after RL](../data/results/real_jira/figures/2-time-after-rl.png)

| Model | RL: simulator (s) | RL: Jira, agent (s) | RL: Jira, reset and snapshots (s) |
|---|---|---|---|
| Gemma 4 E2B | 15.8 | 30.0 | 7.1 |
| Bielik 1.5B | 11.7 | 17.3 | 8.8 |
| Qwen3.5-2B | 13.5 | 29.8 | 8.1 |
| Qwen3.5-4B | 29.8 | 39.6 | 6.6 |
| Bielik 4.5B | 27.0 | 36.2 | 9.0 |
| Gemma 4 E4B | 37.7 | 38.8 | 9.0 |

- The values are the mean time of a task after RL. The agent time is the generation of the model and the tool calls.
- On real Jira, a task takes 1 to 16 s more. Each tool call is a request to Jira through the server process.
- The reset and the two snapshots take 6 to 11 s more for each task. The 3 variants of one model take 26 to 65 minutes on 20 tasks, without the installation.
- The test costs no money: the Free plan of Jira and the free GPU hours of Kaggle.

## Main errors on real Jira

Most errors on real Jira are the same as on the simulator:

- The model copies the polite words of the request into a comment, for example "? Thank you!".
- The search uses a form of a Polish word that is not in the summary, for example "walutą" for "walucie". The better models try a second form.
- A bulk change uses a filter that is too narrow or too wide, for example "dashboard" only in the summary.
- The model moves an issue to the next sprint when the sprint of the request does not exist. It must refuse.
- The model uses the wrong priority, for example High for "highest".

The real server adds two errors that the simulator does not give:

- `status` in `fields` of `jira_update_issue` fails on real Jira. The models react in three ways:
  - Bielik 4.5B after RL read the transitions after the error and used the id (test-131).
  - Bielik 4.5B after SFT refused the task after the error (test-131).
  - Gemma 4 E2B before SFT did not see the error and wrote that the status is `Done` (test-152).
- `assignee` in `additional_fields` of `jira_create_issue` stops the call with an error. On the simulator, the issue gets no assignee. This error came in the runs of Qwen3.5-2B and Gemma 4 E2B.

## Demo videos

The folder `demo/` has eight replays of real runs on the Jira project. The browser shows Jira as the author of the task sees it. The subtitles tell what the agent does, and the last subtitle gives the grade of the verifier.

| Video | Model | Task | Grade |
|---|---|---|---|
| `test-148-qwen3-5-4b-rl.mp4` | Qwen3.5-4B after RL | Three bugs for "Marek". The search for "Mark" fails, and the agent tries "Marek". | correct |
| `test-152-qwen3-5-4b-rl.mp4` | Qwen3.5-4B after RL | Status `Done`, a worklog and a comment on one issue. | correct |
| `test-131-bielik-4-5b-rl.mp4` | Bielik 4.5B after RL | The server refuses the status field. The agent reads the transitions and uses the id. | correct |
| `test-142-qwen3-5-2b-rl.mp4` | Qwen3.5-2B after RL | Two errors of the server. The bug gets no priority Highest, but the answer tells that it has it. | incorrect |
| `test-142-gemini-4-argon.mp4` | Gemini 4 Argon | The same task. The real server refuses a search without a condition. The agent adds a date condition and creates the bug in one call. | correct |
| `test-151-gemini-4-argon.mp4` | Gemini 4 Argon | The agent reads all bugs and selects the three bugs of dashboards. It changes them with three calls at the same time. | correct |
| `test-137-claude-haiku-5-5.mp4` | Haiku 5.5 | Seven searches, then the worklog and the comment. The comment gets "? Thanks!" from the request. Bielik 4.5B after RL solves this task. | incorrect |
| `test-137-bielik-4-5b-rl.mp4` | Bielik 4.5B after RL | The same task. The second search finds the issue. The comment has the exact text. | correct |

## Problems of the setup

- The transitions of the first project had the names of the workflow template: 41 "Done" went to `Cancelled`. A model that wanted `Done` got `Cancelled`. We fixed the names, added a check, and ran the first two models again. Only the runs with the correct names are in this report.
- A broken connection to Jira stopped one run. The client now tries a request again, except a request that creates an issue.
- Jira shows a new name of a user in its user search only some minutes after the change.
- The agent works with its own account. Thus Jira records the agent as the author of each change, also of a worklog for the work of a person. In a real deployment, the agent must work for the person who gives the task, with the permissions of this person (for example with OAuth). This has no effect on the grade, because the verifier does not compare authors.
