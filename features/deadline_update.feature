Feature: Deadline update
Guidelines:
Default now moment when current datetime is not specified is year 2025
Use year > 2025, for future deadline when the scenario is NOT ABOUT valid datetime
Specify current moment when writing validation tests as efore 2025, e.g. 2020
Use year < 2025 for future deadline when the scenario is ABOUT datetime validation

____________________|current year|existing deadline|new deadline|past deadline
deadline validation |    2020    |       2021      |   2022     |     2019
other scenarios     |    2025    |       2026      |   2027     |     2024

Rule: A successful update applies user specified deadline change

    Scenario: User sets a deadline for a task with no deadline 
    Given there is a task with no deadline
    When user sets a deadline "01.02.2026 18:30" in UTC for the task
    Then the task now has the deadline "01.02.2026 18:30" in UTC

    Scenario: User sets a deadline for a task with an existing deadline 
    Given there is a task with an existing deadline "01.02.2025 18:30" in UTC
    When user sets a deadline "01.02.2026 18:30" in UTC for the task
    Then the task now has the deadline "01.02.2026 18:30" in UTC

    Scenario: User removes a deadline from a task 
    Given there is a task with an existing deadline "01.02.2025 18:30" in UTC
    When user removes the deadline from the task
    Then the task now has no deadline

Rule: valid deadline must be strictly in the future for the update to succeed

    Scenario: User sets a deadline which is in the future
    Given there is a task with an existing deadline "01.02.2021 18:30" in UTC
    And current datetime is "01.02.2020 18:30" in UTC
    When user sets a deadline "01.02.2022 18:30" in UTC for the task
    Then the task now has the deadline "01.02.2022 18:30" in UTC

    Scenario: User sets a deadline which is in the present
    Given there is a task with an existing deadline "01.02.2021 18:30" in UTC
    And current datetime is "01.02.2020 18:30" in UTC
    When user sets a deadline "01.02.2020 18:30" in UTC for the task
    Then task update is rejected because deadline is invalid

    Scenario: User sets a deadline which is in the past
    Given there is a task with an existing deadline "01.02.2021 18:30" in UTC
    And current datetime is "01.02.2020 18:30" in UTC
    When user sets a deadline "01.02.2019 18:30" in UTC for the task
    Then task update is rejected because deadline is invalid

Rule: when attempting to update a task that does not exist the update is rejected

    Scenario: user updates deadline for a task that does not exist
    Given there is no task with id "1"
    When user sets a deadline "01.02.2027 18:30" in UTC for the task with id "1"
    Then task update is rejected because there is no task with such id

Rule: when an update for an existing task is rejected the task's deadline remains unchanged

    Scenario: user attempts to update the task with an invalid deadline and no changes are made
    Given there is a task with an existing deadline "01.02.2026 18:30" in UTC
    When user sets a deadline "01.02.2024 18:30" in UTC for the task
    Then task update is rejected because deadline is invalid
    And the task now has the deadline "01.02.2026 18:30" in UTC

Rule: after a successful update the time at which that task was updated is set to the time of the update
updated_at property represents the time of last update of the task

    Scenario: user updated a deadline and the task now has updated updated_at property
    Given current datetime is "01.02.2025 18:30" in UTC
    And there is a task with an existing deadline "01.02.2026 18:30" in UTC
    When user sets a deadline "01.02.2027 18:30" in UTC for the task
    Then the task now has updated_at at "01.02.2025 18:30" in UTC

Rule: after a rejected update the time at which the task was updated does not change

    Scenario: user tried to update a deadline, update got rejected, deadline is unchanged
    Given current datetime is "01.02.2025 18:30" in UTC
    And there is a task with an existing deadline "01.02.2026 18:30" in UTC
    When user sets a deadline "01.02.2024 18:30" in UTC for the task
    Then task update is rejected because deadline is invalid
    And the task now has updated_at at "01.02.2025 18:30" in UTC