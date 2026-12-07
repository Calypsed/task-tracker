# Task deadlines

## Goal

Allow tasks to have an optional deadline so users can track when a task is due.

## Behavior

- A task can be created with or without a deadline.
- A task's deadline can be changed.
- A task's deadline can be removed.

## Deadline rules

- A deadline is a timezone-aware date and time representing a specific instant in time.
- Different timezone-aware date and time values representing the same instant are equivalent.
- The original timezone offset does not need to be preserved.
- When a deadline is set, it must be strictly later than the current time.
- If an invalid deadline is supplied, the operation is rejected and no changes are made.
- An existing deadline may be removed or replaced with a new valid deadline even if it is already overdue.

## Examples

These deadlines represent the same instant and are considered equivalent:

- `2030-01-01T18:00:00+03:00`
- `2030-01-01T15:00:00+00:00`

If the current time is `2030-01-01T15:00:00+00:00`:

- `2030-01-01T15:00:01+00:00` is a valid new deadline.
- `2030-01-01T15:00:00+00:00` is invalid.
- `2030-01-01T14:59:59+00:00` is invalid.

## Vertical Slices

### Create a task with a deadline
- A task can be created with a specified deadline.
- Attempting to create a task with an invalid deadline does not create a task.

### Update a taskdeadline

#### User-visible behaviour
- Add deadline to a task with no deadline
    - 'due_at' changes from 'None' to the new valid deadline
    - 'updated_at' changes
    - Other task fields remain unchanged
    - If the new deadline is invalid, the update is rejected and the task remains unchanged
    - If the task does not exist, the operation fails with "task not found".
- Change deadline for a task with a deadline
- Remove deadline for a task with a deadline

#### Validation and edge cases

#### API

#### CLI

#### Persistence

## API contract

- The deadline field in HTTP requests and responses is named `dueAt`.

## CLI implementation details
- Deadline can be written without time and or without timezone
- Deadline without time is until the next day
--due 24.09.2026
→ 24.09.2026 23:59:59 local timezone
- Deadline without timezone is assumed to be in a local timezone
--due "24.09.2026 18:30"
→ 24.09.2026 18:30 local timezone
- Deadline can still be written as a tz aware datetime
--due "2026-09-24T18:30:00+03:00"