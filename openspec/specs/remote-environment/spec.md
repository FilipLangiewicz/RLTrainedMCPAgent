# remote-environment Specification

## Purpose

The remote environment puts one board into a real project of a project management system. It gives each task the same start state and reads the real state for the verifier. Thus a model can do the test tasks on the real system.

## Requirements

### Requirement: Credentials from the environment variables
The remote environment SHALL read the site address, the user name and the API token of the agent account only from environment variables. From `.env`, it SHALL read only these three keys. It SHALL never write the token into a file, a log, a result or an error message. If a variable is not set, it SHALL stop before the first request.

#### Scenario: Missing token
- **WHEN** the variable of the API token is not set
- **THEN** the operation stops with an error that names the variable that is not set
- **AND** no request goes to the site

#### Scenario: Error message of a request
- **WHEN** a request fails with an HTTP error
- **THEN** the error message has the method, the path and the status code
- **AND** the error message does not have the token

### Requirement: Only the agent account
Before its first change, each operation SHALL check the account of the token. The account id and the display name SHALL be the values of the agent account. The account SHALL not have the global admin permission. Otherwise the operation SHALL stop before a change.

#### Scenario: Admin token
- **WHEN** the token has the global admin permission
- **THEN** the operation stops with an error
- **AND** the site gets only read requests

#### Scenario: Token of another account
- **WHEN** the token belongs to another account
- **THEN** the operation stops with an error that names the account

### Requirement: Same comparison form for the board and the project
The remote environment SHALL compare a board and a project in one comparison form. The form SHALL not have ids, dates, e-mails or authors. It SHALL have these parts:

- the project key;
- the persons: display name and active flag;
- the sprints: name, state and goal;
- for each issue key: summary, description, type, status, priority, assignee name, reporter name, set of labels, sprint name, comment texts and worklogs (seconds and comment).

#### Scenario: Different ids
- **WHEN** the project has the same content as the board, but other issue ids, sprint ids, account ids and dates
- **THEN** the two comparison forms are equal

#### Scenario: Changed label
- **WHEN** an issue of the project has one more label than the board
- **THEN** the difference names the issue key and the field `labels`

### Requirement: Check before a run
The check SHALL compare the project with the board and stop with a list of all differences. It SHALL check these parts:

- the project key and the agile board;
- the names of all persons, and which persons the project can assign;
- the issue types and the priorities;
- the statuses with their categories, and a transition to each status;
- the name of each transition: it is the name of its target status, and each transition id goes to the status of the simulator;
- the default assignee of a new issue: no assignee, as on the simulator;
- the sprints.

The agent account is not a person of the board.

#### Scenario: Inactive person can be assigned
- **WHEN** the inactive person of the board is in the result of the search for assignable persons
- **THEN** the check fails and names this person

#### Scenario: Missing status
- **WHEN** the workflow of the project has no status `In review`
- **THEN** the check fails and names the status that is not in the workflow

#### Scenario: Wrong name of a transition
- **WHEN** the transition 41 goes to `Cancelled`, but its name is "Done"
- **THEN** the check fails and names the transition

#### Scenario: Default assignee
- **WHEN** a new issue of the project gets the project lead as its assignee
- **THEN** the check fails and names the default assignee of the project

#### Scenario: Project as the board
- **WHEN** the project has the content of the board after the load
- **THEN** the check gives no difference

### Requirement: Same tools as the simulator
The check SHALL start the real tool server with only the 14 selected tools and compare its tool list with `data/mcp_atlassian_tools.json`. The names, the descriptions and the argument schemas SHALL be equal. The only permitted difference is the order of the default value of the argument `fields`.

#### Scenario: Other version of the server
- **WHEN** the real server gives a tool description that is different from the file
- **THEN** the check fails and names the tool

### Requirement: Load of a board
The load SHALL put the content of a board into a project that has no issues and no sprints. The issues SHALL get the same keys as in the board. The load SHALL make the sprints with their names, states and goals. For each issue, it SHALL set the sprint, the status, the assignee, the reporter, the labels, the comments and the worklogs. At the end, the comparison form of the project SHALL be equal to the board.

#### Scenario: Project with issues
- **WHEN** the project already has an issue
- **THEN** the load stops before a change
- **AND** the error tells that the load needs an empty project

#### Scenario: Wrong key
- **WHEN** the site gives a new issue a key that is not the key of the board
- **THEN** the load stops and names the expected key and the real key

#### Scenario: Cancelled issue in the closed sprint
- **WHEN** the board has a `Cancelled` issue in the closed sprint
- **THEN** after the load this issue has the status `Cancelled` and the closed sprint

### Requirement: Reset to the board
The reset SHALL give the project the comparison form of the board again. It SHALL change back each changed field, status and sprint. It SHALL delete only the issues, comments and worklogs that are not in the board. After the reset, it SHALL read the project again and fail if the comparison form is not equal to the board.

#### Scenario: Reset after a task
- **WHEN** a task changed an assignee, moved an issue to the backlog, added a comment, added a worklog and created an issue
- **THEN** after the reset the comparison form of the project is equal to the board
- **AND** the new issue does not exist

#### Scenario: Reset that cannot restore the state
- **WHEN** a difference stays after the reset
- **THEN** the reset fails and lists the difference

### Requirement: Inactive person
The inactive person of the board SHALL have no access to the project during a task. An admin removes this access by hand after the load. If the reset must assign an issue to this person again, it SHALL fail with a message that names the issue and the person. The remote environment SHALL never create, invite or delete a user, and never change the access of a user.

#### Scenario: Issues of a former employee
- **WHEN** a task assigned an issue of the inactive person to another person
- **THEN** the reset fails with a message that names the issue and the inactive person
- **AND** the run stops

### Requirement: Snapshot for the verifier
The snapshot SHALL read the project into a board in the format of the simulator. Issue keys, person names, sprint names, statuses and the other values of the comparison form SHALL be the values of the project. An issue SHALL have the active or future sprint of the project as its sprint. If it has only closed sprints, it SHALL have the last closed sprint.

#### Scenario: Grade from two snapshots
- **WHEN** a reference solution runs on the project between two snapshots
- **THEN** the verifier gives the same grade as on the simulator

### Requirement: Lock of the project
A run SHALL take a lock of the project before the first task and free it at the end. A second run SHALL stop if the lock is held. A person SHALL be able to free a lock with a command.

#### Scenario: Second run
- **WHEN** a run holds the lock and a second run starts on the same project
- **THEN** the second run stops before the first task and names the holder of the lock

### Requirement: Limits of the site
The remote environment SHALL repeat a request after a rate limit or a server error. It SHALL also repeat a request after a broken connection, but not a POST, because a POST can create a second issue. It SHALL wait the time of the `Retry-After` header, or a time that doubles after each try. It SHALL try at most 5 times. Each request SHALL have a time limit.

#### Scenario: Rate limit
- **WHEN** the site answers a request with the status 429 and `Retry-After: 2`
- **THEN** the client waits 2 seconds and sends the request again

#### Scenario: Broken connection during a create
- **WHEN** the connection breaks during a POST request
- **THEN** the client does not send the request again
- **AND** the error has the method and the path
