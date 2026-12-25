# Spec Delta

## ADDED Requirements

### Requirement: Modelling goes to the modelling agent
Tasks that need modelling judgment SHALL be done by the `modeller` subagent, whose definition sets a higher effort than that of `apply`. `tasks.md` SHALL name the owner of each group that is not for `apply`. The `apply` subagent SHALL stop at such a group and report, and the parent SHALL hand it over.

#### Scenario: A group for the modeller
- **WHEN** `apply` reaches a group whose heading names `modeller`
- **THEN** it commits, reports and leaves the group's boxes unticked

#### Scenario: The definition is not available
- **WHEN** the parent session does not offer `modeller` as a type of agent
- **THEN** the parent makes it available or asks the user, and does not give the tasks to an agent at another effort
