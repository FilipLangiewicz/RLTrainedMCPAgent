# Tasks

No task of this list needs a Jira site or a model. All tests use the fake site of design Decision 11.

## 1. Client and fake site (idm-pro-059)

- [ ] 1.1 Add `src/remote.py` with the REST client of design Decision 3. Add `tests/test_remote.py`. Verify with these tests:
  - a variable that is not set stops the client before a request;
  - a 429 answer with `Retry-After` gives a wait and a second request;
  - the client stops after 5 tries;
  - an error message has no token.
- [ ] 1.2 Add the fake site to `tests/test_remote.py`. It keeps its state in a simulator `Board` and gives the endpoints of design Decision 3. Verify with these tests of the fake:
  - a new issue after a delete gets a new key;
  - the close of a sprint moves an issue that is not done out of the sprint;
  - an assignment to a person without access fails.

## 2. Snapshot and grade (idm-pro-061)

- [ ] 2.1 Add `compare(a, b)` with the comparison form of the spec. Verify with tests: other ids, dates and e-mails give equal forms, and each value of the form gives one difference.
- [ ] 2.2 Add `snapshot(client, board)` of design Decision 4, with the rule for the sprint of an issue. Verify with a test: the snapshot of a fake project with the content of `test-data` is equal to the board.
- [ ] 2.3 Add a test of the grade from two snapshots. For each of the 40 test tasks of `test-data`, the reference calls run with the simulator tools on the board of the fake site. Verify that the verifier gives the grade of the simulator for each task.

## 3. Load, reset, check and lock (idm-pro-060)

- [ ] 3.1 Add the load of design Decision 5, with a stop on a project that is not empty and a stop on a wrong key. Verify with tests on the fake site: the snapshot after the load is equal to the board, and the `Cancelled` issue keeps the closed sprint.
- [ ] 3.2 Add the reset of design Decisions 6 and 7, with the final comparison. Verify with these tests:
  - the reset after each of the 40 reference solutions of 2.3 gives the board again;
  - the reset after the broken task of design Decision 11 gives the board again;
  - the issues of the inactive person get this person again, and at the end the person is not in the access group;
  - a difference that stays makes the reset fail.
- [ ] 3.3 Add the check of the spec "Check before a run" and the lock of design Decision 10. Verify with tests on the fake site:
  - one test for each kind of difference: status, category, type, person, assignable inactive person, sprint, account of the token;
  - a stop when the access group has too many members;
  - a stop of a second run on a held lock.
- [ ] 3.4 Add the command line `python -m src.remote {check,load,reset,snapshot,unlock} <board>`. Verify with a test that each operation runs on the fake site through the entry point.

## 4. Real server and evaluation (idm-pro-059)

- [ ] 4.1 Add the parameters of the real server of design Decision 8 and the comparison of its tool list with `data/mcp_atlassian_tools.json`. Verify with these tests:
  - the environment of the server has the 14 tools, `TOOLSETS=all` and the credentials;
  - the comparison accepts another order of the default of `fields`;
  - the comparison fails on another description;
  - the agent loop runs over stdio with `python -m src.tools <board>` as the server and a scripted model.
- [ ] 4.2 Add the section `environment` to `src/evaluate.py` (design Decision 9). It gives the filter by board, the check, the lock, the reset and the two snapshots for each task. It also gives the stop on a broken environment and the record in `metrics.json` without credentials. Verify with these tests:
  - a config without the section gives the same results as before;
  - a remote run on the fake site with a scripted model and an in-process server grades 3 tasks correctly;
  - a failed reset stops the run and keeps the complete results;
  - `--resume` continues after the stop.
- [ ] 4.3 Add the section "Test on real Jira" to `docs/JIRA_MCP.md`. It has these parts:
  - the selection of the 40 tasks and the reasons;
  - the setup of the site and the accounts as a numbered procedure;
  - the costs and the risks;
  - the commands.

  Add an entry to `docs/WORKLOG.md`. Verify that the commands of the procedure are the commands of 3.4.

## 5. Integration

- [ ] 5.1 Run all tests: `uv run --no-project python -m pytest`. Verify that all tests pass and that no simulator test changed.
- [ ] 5.2 Run `openspec validate e3-remote-environment` and verify that it gives no error.
