# Design

## Update of 2026-12-11: the new site

The team got a Jira Cloud Free site with these rules. They replace the parts of the decisions below that do not agree.

- The code, the tests and the Kaggle jobs use only the token of the agent account `CombAIns Assistant`. This account is a normal user without the global admin permission. Each operation checks this before its first change (spec "Only the agent account").
- The agent account is not a person of the board. Thus the comments, worklogs and new issues of a task have the agent as the author. The verifier does not use the author.
- Accounts (9 of 10): the admin, the agent, and 7 accounts of the project mailbox with the names of the 7 persons of `test-data`. The admin of the site renames or invites the persona accounts by hand.
- The admin of the site makes the project, the workflow and the role of the agent one time, by hand or with the admin API from a local machine. The code never uses the admin token.
- The agent cannot change the access of a user. Thus the reset cannot give back an issue of the inactive person (Decision 7), and the test set for real Jira does not have test-149.
- Selection: 20 of the 40 tasks, not 40. A run on real Jira is sequential, and 20 tasks halve its time. The rule: every second task of each category, in the order of the ids, without test-149. For the categories with 5 tasks, the selection takes 2 or 3 tasks, so that the total is 20: query 121, 123, 125; update 127, 129, 131; log 133, 137; create 138, 142; sprint 143, 145, 147; bulk 148, 151; workflow 152, 154; refusal 156, 158, 160. This gives 7 `easy`, 10 `multi_step` and 3 `refusal` tasks, the same mix as the full test set.
- On Kaggle, a private kernel gets the three variables of the agent account. A script outside the repository makes the kernel code with the token at the push and deletes it after the push.
- `metrics.json` does not record the site address, because the repository is public.

## Context

See `proposal.md` for the reasons. The parts that the change can use:

| Part | Where | State |
|---|---|---|
| Board, operations, `diff` | `src/environment.py` | simulator only |
| 14 tools with the names and schemas of `mcp-atlassian` 0.23.1 | `src/tools.py`, `data/mcp_atlassian_tools.json` | simulator only |
| Agent loop | `src/agent.py` | `mcp.Client(server)` accepts a server object or `StdioServerParameters`. Thus it can use the real server without a change. |
| Verifier | `src/verifier.py` | `grade(task, initial, final, answer)` needs two `Board` objects |
| Evaluation | `src/evaluate.py` | a new copy of the board file for each task |
| Behavior of real Jira | `docs/JIRA_TOOLS.md`, `data/jira_recorded_results.json` | recorded on 2026-11-03 |

Constraints:

- Jira Cloud Free: at most 10 users. If a site has more users, Atlassian starts a 7-day trial of the Standard plan. On a site that was always Free, each user with access is a project admin. Thus the API account can set the reporter.
- The 5 test boards have 7 or 8 persons each, and no person is on two boards. All 5 boards together have 36 persons.
- A project key is unique on a site. All test instructions name the keys (`DATA-5`). Thus one board needs one project with its own key.
- The test set is frozen. The instructions cannot change, so the names of the persons cannot change.
- The old site of 2026-11-03 is gone. The team gets a new site later. Until then, all code must run against a fake.

## Goals / Non-Goals

**Goals:**

- The same task gives the same start state on real Jira as on the simulator, in the comparison form of the spec.
- The verifier grades a task on real Jira with the same rules as on the simulator.
- The site stays free: at most 7 users, no paid function, no step that can start a trial.
- All code has tests that run locally without a Jira site and without a model.

**Non-Goals:**

- A copy of the dates, ids and authors of the board. The verifier does not use them, and the API cannot set most of them.
- More than one board on one site.
- An automatic setup of the site (workflow, issue types, users). A person does it one time by hand.

## Decisions

### Decision 1: One site, one project, the board `test-data` with its 40 tasks

```text
+--------------------------- Jira Cloud Free site -------------------------+
|  project DATA (Scrum, team-managed)          7 users (limit 10)          |
|  40 issues DATA-1..DATA-40                   6 with access, 1 without    |
|  4 sprints: closed, active, 2 future                                     |
+--------------------------------------------------------------------------+
        ^ load (one time)        ^ reset + snapshot (each task)
        |                        |
  data/environments/       src/remote.py  <---  src/evaluate.py
  test-data.json                                   |
                                                   v
                         agent loop --stdio--> mcp-atlassian 0.23.1 --> site
```

The 10-user limit permits one board. A board needs all its persons, because the start state has their issues, and searches show them.

| Option | Users | Tasks | Decision |
|---|---|---|---|
| A. One board, all its persons | 7 or 8 | 40 | **selected** |
| B. Two boards on one site | 14 to 15 | 80 | not possible: above the limit |
| C. Two boards, persons of board 2 mapped to accounts of board 1 | 7 to 8 | 80 | not possible: the instructions name the persons ("dajcie Markowi"), and a mapped name gives a different task |
| D. Two boards, persons of board 2 replaced by "Unassigned" | 7 to 8 | some of 40 | rejected: it changes the start state of board 2, so the test is not the same test |
| E. One Free site for each board | 7 or 8 for each site, 36 accounts | 200 | rejected: 5 sites, 36 sign-ups and 36 mailboxes. Each site is one more account and one more risk of payment |

Selection of the board:

- `test-web` has 8 persons. The other four boards have 7. Fewer accounts give less work and a larger margin to the limit.
- `test-data` and `test-ops` have scores on the simulator that are nearest to the scores on all 200 tasks, for all 17 reports of the baselines, SFT and RL. The mean absolute difference is 0.031 for `test-data` and 0.036 for `test-ops`. It is 0.053 to 0.082 for the other boards. This is a check that the subset is typical. It does not use results of real Jira, and it does not tune a model.
- All 40 tasks of each board can run: no JQL with dates, and no answer depends on the author of a worklog or a comment.
- Thus `test-data`. The fallback is `test-ops`.
- The 40 tasks are a complete board: 6 query, 6 update, 5 log, 5 create, 5 sprint, 4 bulk, 4 workflow and 5 refusal tasks. This mix is the same as in the full test set.

### Decision 2: Seven invented accounts and one mailbox for the team

| Person of the board | Account | Access to Jira |
|---|---|---|
| Joanna Kurek (first active person) | site admin; the API token belongs to this account | yes |
| Igor Kwiatkowski, Priya Raman, Marek Sobczak, Monika Grabowska, Łukasz Ostrowski | invited users | yes |
| Edyta Wilk (inactive person) | invited user | no, after the load |

- The team makes one new mailbox for the project. Each account uses an address of this mailbox with a plus part, for example `<mailbox>+priya@<domain>`. No person of the team uses a private account on the site.
- Each invited person accepts the invitation and sets the display name of the board. Only the owner of an account can set its name.
- The account of the API token is Joanna Kurek, the first active person of the board. Then the new comments, worklogs and issues have the same author as on the simulator.
- Real e-mails are different from the `@example.com` e-mails of the board. The comparison form has no e-mails, so the grade does not change. The model sees the real e-mails in some tool results. These are addresses of the project mailbox, not personal data.

Alternative: one account for the admin of a person of the team, plus 7 accounts. This gives 8 users and puts a private name into the results. Rejected.

### Decision 3: Own REST client on `urllib`

`src/remote.py` has a small client: `request(method, path, body=None, params=None) -> dict | list | None`. It sends Basic authentication with the e-mail and the token. A `transport` argument replaces the network in the tests.

- No new package. `requests` and `httpx` are only indirect packages of the lock. A direct use would need a change of `requirements.in`.
- API version 2 for issues, comments and worklogs. Version 2 gives the texts as plain wiki text. Version 3 gives the Atlassian document format, which needs a converter.
- The issue keys come from `GET /rest/api/2/search/jql`. The fields of an issue come from `GET /rest/api/2/issue/{key}` with `fields=summary,description,issuetype,status,priority,assignee,reporter,labels,comment,worklog,<sprint field>`. The sprint field is the field with the schema `com.pyxis.greenhopper.jira:gh-sprint` (`GET /rest/api/2/field`).
- Sprints and the board use the Agile API 1.0: `GET /rest/agile/1.0/board?projectKeyOrId=`, `POST /rest/agile/1.0/sprint`, `POST /rest/agile/1.0/sprint/{id}` (state), `POST /rest/agile/1.0/sprint/{id}/issue`, `POST /rest/agile/1.0/backlog/issue`.
- The client repeats a request after the status 429 or 5xx (spec "Limits of the site"). Each request has a time limit of 30 s.
- An error message has the method, the path, the status and the first 300 characters of the answer. It never has the headers.

Alternative: the tools of `mcp-atlassian` for the load and the reset. Rejected: the 14 tools cannot delete an issue, a comment or a worklog, cannot make a sprint, and cannot set the reporter.

### Decision 4: The comparison form and the snapshot

`snapshot(client, board) -> Board` reads the project into the `Board` model of the simulator:

- Persons: the persons of the board file, with the account ids of the site. The client finds each id with `GET /rest/api/2/user/search?query=<display name>`. A name with no result or with two results is an error of the check.
- Issues: one `Issue` for each key, with the values of the site. The ids of comments and worklogs are the ids of the site.
- Sprint of an issue: the active or future sprint in the sprint field. If the field has only closed sprints, the last closed sprint. Otherwise none.
- `now`: the time of the snapshot.

`compare(a: Board, b: Board) -> list[str]` makes the comparison form of the spec for both boards and lists the differences. The check, the load and the reset use it. The verifier uses the snapshots without a change: `grade(task, snapshot_before, snapshot_after, answer)`. `diff` compares the comments and worklogs by id. Both snapshots have the ids of the site, so `diff` stays correct.

### Decision 5: The load

The load runs one time, from a local machine. It has these steps:

1. Run the check of the setup: types, statuses, priorities, persons and the agile board. Stop if the project has an issue or a sprint.
2. Create the issues in the order of their keys, with summary, description, type, priority, labels, assignee and reporter. Stop if the site gives another key.
3. Create the 4 sprints in the order of the board, with their goals.
4. The closed sprint: add its issues, start the sprint, close the sprint. Jira moves an issue that is not in a `Done` category out of a sprint at the close. Thus the load moves the `Cancelled` issue to `Done` before the close and back to `Cancelled` after the close.
5. Start the active sprint with the dates of the board. Add the issues of the active and future sprints.
6. Do the transitions to the status of each issue. Add the comments and the worklogs (`started` from the board).
7. Remove the inactive person from the access group (Decision 7).
8. Compare the snapshot with the board. Stop on a difference.

### Decision 6: The reset by content, without a stored state

The reset compares the snapshot with the board and repairs each difference:

| Difference | Repair |
|---|---|
| Issue key not in the board | `DELETE /rest/api/2/issue/{key}` |
| Summary, description, type, priority, labels, assignee, reporter | one `PUT /rest/api/2/issue/{key}` with the values of the board |
| Status | the transition to the status of the board |
| Sprint | add to the sprint of the board, or move to the backlog |
| More comments or worklogs than the board | delete the comments and worklogs whose text is not in the board, newest first |

Then it reads the snapshot again and fails on a difference (spec "Reset to the board"). The reset needs no file with ids, so a Kaggle job and a local machine can both reset the project. It deletes only what the board does not have, so a reset never loses data of the board.

Limits that the 14 tools give: the model cannot delete an issue, a comment or a worklog, and cannot change a sprint. Thus the reset never must make one of them again.

Alternative: delete the project and load it again before each task. Rejected: a deleted project stays in the trash of the site for 60 days and keeps its key. Also, a load needs about 300 requests.

### Decision 7: The inactive person without access

The board has a former employee: Edyta Wilk. On the simulator, this person is the assignee of DATA-30 and DATA-40, but the search for assignable persons does not find this person. On Jira, a person without access to Jira has the same behavior (calls recorded on 2026-11-03).

- The load assigns the issues while the person still has the access. Then an admin removes the access by hand.
- Task test-149 moves the issues of Edyta Wilk to another person. Jira assigns an issue only to a person with access, and the agent cannot give the access. Thus the reset fails after this task, and the selection does not have test-149.
- If a model moves DATA-30 or DATA-40 to another person in another task, the reset fails and the run stops. An admin then gives the access for one reset. No selected task expects a change of these two issues: DATA-30 is a task in the backlog, and DATA-40 is a story in a future sprint.

### Decision 8: The real tool server through stdio

The config gives the command of the server. The agent loop gets `StdioServerParameters`:

- `command`, `args`: for example `uvx mcp-atlassian==0.23.1`, or the binary of a separate venv on Kaggle.
- `env`: `JIRA_URL`, `JIRA_USERNAME`, `JIRA_API_TOKEN` from the environment of the process, `TOOLSETS=all`, `ENABLED_TOOLS=<14 tools>`, `READ_ONLY_MODE=false`, `TZ=Europe/Warsaw`. The time zone gives dates such as `CET`, as on the simulator.

The server is a new process for each task. This costs about 2 s for each task, but a crash of the server affects only one task.

The check starts the server one time, calls `list_tools` and compares the result with `data/mcp_atlassian_tools.json` (spec "Same tools as the simulator").

### Decision 9: The evaluation with `environment.kind: remote`

```yaml
environment:
  kind: remote
  board: test-data
  server: [uvx, mcp-atlassian==0.23.1]
tasks:
  split: test
```

Order of a run:

```text
check -> lock -> for each task: reset -> snapshot A -> agent run -> snapshot B -> grade(A, B) -> write lines
      -> reset -> free the lock
```

- The check before the first task compares the setup and the tools, not the content. The reset before each task compares the content. Thus a run with `--resume` can start after a stopped run that changed the project.
- `evaluate_task` gets the environment as a parameter. For the simulator, nothing changes.
- A failed check, lock or reset raises an exception that stops the run (spec "Stop on a broken environment"). `--resume` continues.
- `metrics.json` records the section `environment`. It never records the site address, the user name or the token.
- The result line gets `"environment": "remote"`. The other fields do not change, so `write_report` works without a change.

### Decision 10: The lock in a project property

`PUT /rest/api/2/project/DATA/properties/run-lock` with `{"holder": <codename>, "since": <time>}`. A run reads the property first. If it exists, the run stops and names the holder. `python -m src.remote unlock test-data` deletes the property. A lock that a stopped Kaggle job left needs this command.

### Decision 11: Tests with a fake site

`tests/test_remote.py` has a fake of the REST API. The fake keeps its state in a simulator `Board`. It implements only the endpoints of Decision 3. It gives new ids and keys as Jira does: a deleted key is not used again. It knows the access group, the sprint states and the move of an issue out of a closed sprint.

The main tests:

- The load into an empty fake project gives a snapshot equal to the board.
- For each of the 40 test tasks of `test-data`, the reference calls run with the simulator tools on the board of the fake. The grade of the two snapshots is `correct` or `correct_refusal`, as on the simulator. Then the reset gives the board again.
- The reset after a broken task. The task changed fields, deleted a label, created an issue, a comment and a worklog, moved an issue to the backlog, and reassigned an issue of the inactive person.
- The check finds each kind of difference of the spec.
- The agent loop runs over stdio with `python -m src.tools <board>` in place of the real server and a scripted model. This tests the stdio path without the real server.
- The client: retry after 429 with `Retry-After`, no token in an error message, a stop on a variable that is not set.

### Decision 12: Kaggle jobs

The jobs are research work (idm-pro-063 to idm-pro-069), but the design must permit them:

- `enable_internet: true` and `is_private: true`. The trajectories have the site address and the e-mails of the project mailbox. Thus they stay in a private kernel.
- The credentials come from Kaggle Secrets (`UserSecretsClient`). The owner of the account attaches the secrets to the kernel one time on the web page.
- `run.py` makes a separate venv with `mcp-atlassian==0.23.1` and gives its binary in `environment.server`.
- One job for each model: base, SFT and RL one after the other, with three output folders.
- Only one job at a time can use the site, because of the lock.

## Risks / Trade-offs

| Risk | Effect | Mitigation |
|---|---|---|
| More than 10 users | Atlassian starts a trial of the Standard plan. A trial can lead to a payment. | 7 accounts. The code never makes or invites a user. The check stops if the access group has more members than the active persons of the board. |
| A user without access counts for the limit | No effect with 7 accounts | 7 is below 10 in each case. |
| The site cannot change the access group through the API | The reset cannot give back the issues of the inactive person | Fallback of Decision 7: the run skips test-149 and records the reason. |
| The model assigns an issue of the inactive person in another task | Same as above | The same repair as for test-149. |
| The model moves an issue of the closed sprint to the backlog | The sprint field keeps the closed sprint, so the snapshot does not show the change. The verifier misses one wrong change. | No test task of `test-data` expects a change of these 4 issues. The limit is in the documentation. |
| Jira changes Markdown into wiki text | A text can differ from the board | The board texts of `test-data` have only one special character (`_` in DATA-19). The check after the load shows each difference. The verifier ignores Markdown marks. |
| Different ids, dates and e-mails than on the simulator | The model sees other values | This is a part of the test on a real system. The verifier does not use these values. |
| API changes of Atlassian after 2026-11-03 | A tool or the client fails | The check runs before each run and stops on a difference. |
| Rate limits | Slow runs | Retry with `Retry-After`. A task needs about 50 requests for the reset and the two snapshots. |
| A Free site without use for a long time | Atlassian can deactivate it | The runs happen before 2026-12-21. The demo is on 2027-01-11. |
| The token gives full access to the account | A leak gives access to the site | A separate account with no other data. An expiry of 30 days. The token only in `.env` and Kaggle Secrets. |
| Kaggle accounts `gpla77` and `pandrzej` cannot read the private models | A job fails with 403 | A short check job before the first test run. |
| Runs are sequential | A long wall time | One job for each model. Estimate below. |

Costs:

| Item | Cost |
|---|---|
| Jira Cloud Free, 7 users | 0 USD |
| One mailbox for the project | 0 USD |
| Setup by a person: site, 6 invitations, workflow, issue types, token, Kaggle Secrets | about 1.5 h, one time |
| Load of the board | about 300 requests, some minutes, one time |
| GPU on Kaggle | about 40 tasks × (model time + 15 s for the reset and the snapshots). The simulator runs need 10 to 60 s for each task. Estimate: 15 to 50 min for each variant, about 5 to 14 h for 17 variants. This is less than the 60 h of `gpla77` and `pandrzej` in one week. |

## Migration Plan

1. Merge the code. Simulator runs do not change, because the section `environment` is optional.
2. When the site exists: a person does the setup of `docs/JIRA_MCP.md`.
3. Run `python -m src.remote check test-data` locally, then `load`, then `check` again.
4. Run a Kaggle job with the reference model `scripted`, which replays the reference solutions. All 40 tasks must be correct. Then the jobs of the models start.

Rollback: remove the section `environment` from a config. To clean the site, delete the project.

## Open Questions

- The name of the access group on the new site. The check names the groups of the site.
- The id of the sprint field on the new site. The client finds it at the start.
