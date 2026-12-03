# Spec Delta

## ADDED Requirements

### Requirement: Short update results in the taught splits
In the train and validation splits, each reference call of `jira_update_issue` SHALL have the argument `return_fields` with the names of the changed fields. A test SHALL check this rule. The test split SHALL not have this rule, because it is frozen.

#### Scenario: Change of the assignee
- **WHEN** a train solution changes the assignee of an issue with `jira_update_issue`
- **THEN** the call has `return_fields: "assignee"`, and the result has only the key and the assignee of the issue

#### Scenario: Full result
- **WHEN** a validation solution has a `jira_update_issue` call without `return_fields`
- **THEN** the test fails and names the task
