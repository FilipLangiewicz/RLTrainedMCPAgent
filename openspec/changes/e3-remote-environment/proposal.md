# Proposal

## Why

Milestone E3 needs a test of the trained models on real Jira (issues idm-pro-058 to idm-pro-064). The repository can run the agent only on the simulator. It has no code that puts a board into a real project and gives each task the same start state. It also cannot grade a task from the real state.

## What Changes

- Add a remote environment: one real Jira Cloud project that holds the content of one test board. The model uses the 14 tools of the real server `mcp-atlassian` 0.23.1. The simulator does not take part.
- Add a client for the REST API of Jira Cloud. It uses only the standard library of Python. All tests use a fake of this API, so they need no Jira site.
- Add these operations of the remote environment, with a command line `python -m src.remote <operation> <board>`:
  - `check`: compare the project with the board before a run (tools, persons, types, statuses, transitions, sprints) and stop on a difference.
  - `load`: put the board into an empty project one time (issues with the same keys, sprints, comments, worklogs, the inactive person).
  - `reset`: give the project the state of the board again. It deletes only the issues, comments and worklogs that are not in the board.
  - `snapshot`: read the project into a `Board` object, so that the verifier can grade a task without a change.
- The evaluation gets the config section `environment`. With `kind: remote`, each task does these steps: reset, snapshot, agent run with the real server, snapshot, grade. The evaluation uses only the tasks of the board of the environment.
- A lock in a project property stops a second run on the same project.
- Each operation first checks that the token is the token of the agent account, a normal user without the admin permission. Otherwise it stops before a change.
- The selection of the tasks for real Jira (idm-pro-062): 20 of the 40 test tasks of the board `test-data`, with the mix of categories of the full test set. `docs/JIRA_MCP.md` gets the reasons, the setup of the site and the costs and risks.

Out of scope:

- The setup of the Jira site and of the accounts. A person does it by hand with the procedure of the documentation. The code never makes, invites or removes a user, and never changes the plan of the site.
- The Kaggle jobs of the test runs (idm-pro-063 to idm-pro-069) and their reports. `jobs/JOBS.md` and `docs/WORKLOG.md` record this research work.
- A change of the test set. The instructions, the solutions and the expected results stay frozen.
- A change of the 14 tools, of the agent loop or of the verifier rules.
- Parallel runs on one site. Two projects cannot have the same key, so the runs on one site are sequential.
- Tools of the real server that the simulator does not have.

## Capabilities

### New Capabilities

- `remote-environment`: a board in a real project of a project management system. It covers the check, the load, the reset, the snapshot, the lock and the start of the real tool server.

### Modified Capabilities

- `evaluation`: the config can select the remote environment. Then the evaluation resets the real project before each task, grades from two snapshots and uses only the tasks of one board.

## Impact

- New code: `src/remote.py`. New tests: `tests/test_remote.py` with a fake of the REST API.
- Changed code: `src/evaluate.py` (the section `environment`, the reset and the snapshots for each task).
- No new package. The client uses `urllib` of the standard library. The real server runs in a separate environment (`uvx` or a separate venv), as `docs/JIRA_MCP.md` tells.
- Secrets: the URL, the user name and the API token of the agent account come only from environment variables. Locally, the code reads only these three keys from `.env`. On Kaggle, a private kernel gets them. No file of the repository has them.
- Documentation: `docs/JIRA_MCP.md` (setup, selection of tasks, costs and risks), `docs/WORKLOG.md`.
