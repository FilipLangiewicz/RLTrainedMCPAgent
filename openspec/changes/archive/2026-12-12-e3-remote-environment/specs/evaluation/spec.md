# Spec Delta

## MODIFIED Requirements

### Requirement: Fresh board for each task
The evaluation SHALL load a new copy of the initial board for each task. It SHALL grade each task with the verifier. With the remote environment, the evaluation SHALL reset the project to the board before each task. It SHALL grade the task from a snapshot before the agent run and a snapshot after the agent run.

#### Scenario: Independent tasks
- **WHEN** the agent changes the board in task 1
- **THEN** task 2 starts from its own unchanged initial board

#### Scenario: Independent tasks on the remote environment
- **WHEN** the agent changes the project in task 1
- **THEN** the reset before task 2 gives the project the state of the board again
- **AND** the verifier grades task 2 only from the changes of task 2

## ADDED Requirements

### Requirement: Selection of the environment
The config SHALL have an optional section `environment`. Without this section, the evaluation SHALL use the simulator as before. With `kind: remote`, the section SHALL name the board and the command of the real tool server. Then the evaluation SHALL run only the tasks of this board, and `metrics.json` SHALL record the section without the site address and without credentials.

#### Scenario: Old config
- **WHEN** a config has no section `environment`
- **THEN** the evaluation gives the same results as before this change

#### Scenario: Tasks of one board
- **WHEN** the config has `kind: remote` with the board `test-data` and the split `test`
- **THEN** the evaluation runs only test tasks of the board `test-data`

### Requirement: Stop on a broken environment
With the remote environment, the evaluation SHALL do the check before the first task. If the check, the lock or a reset fails, the evaluation SHALL stop and keep the results of the complete tasks. A later run with `--resume` SHALL continue with the other tasks.

#### Scenario: Reset fails
- **WHEN** the reset before task 5 fails
- **THEN** the run stops without a grade for task 5
- **AND** `results.jsonl` has the results of tasks 1 to 4
