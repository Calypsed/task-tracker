from pytest_bdd import scenarios, given, when, then, parsers
from tests.fakes import FakeTaskRepository
from task_tracker.models import ValidStatuses
import pytest
from datetime import datetime, timezone
from task_tracker.services import TaskService
from task_tracker.exceptions import InvalidTaskDueAtError, TaskNotFoundError

scenarios("../../features/deadline_update.feature")

FIXED_NOW = datetime(2025, 2, 1, 18, 30, tzinfo=timezone.utc)
FUTURE_DUE_AT = datetime(2030, 2, 1, 18, 30, tzinfo=timezone.utc)


@pytest.fixture
def repository(clock):
    return FakeTaskRepository(now_provider=clock())

@pytest.fixture
def service(
    repository,
    clock
):  
    return TaskService(repository, now_provider=clock())


@given(
    parsers.parse('there is no task with id "{task_id}"')
)
def given_there_is_no_task_with_id(task_id, repository):
    task_with_specified_id = repository.get_by_id(task_id)
    assert task_with_specified_id is None


@given(
    "there is a task with no deadline",
    target_fixture="created_task",
)
def given_there_is_a_task_with_no_deadline(repository):
    created_task = repository.create(
        description="Task description",
        status=ValidStatuses.TODO,
        due_at=None
    )

    return created_task

@given(
    parsers.parse(
        'there is a task with an existing deadline "{raw_existing_deadline}" in UTC'
    ),
    target_fixture="created_task",
)
def given_there_is_a_task_with_an_existing_deadline(raw_existing_deadline, repository):
    existing_deadline = datetime.strptime(raw_existing_deadline, "%d.%m.%Y %H:%M")
    existing_deadline = existing_deadline.replace(tzinfo=timezone.utc)

    created_task = repository.create(
        description="Task description",
        status=ValidStatuses.TODO,
        due_at=existing_deadline
    )

    return created_task

@given(
    parsers.parse(
        'current datetime is "{raw_current_datetime}" in UTC'
    )
)
def given_current_datetime_is(raw_current_datetime, clock):
    current_datetime = datetime.strptime(raw_current_datetime, "%d.%m.%Y %H:%M")
    current_datetime = current_datetime.replace(tzinfo=timezone.utc)

    clock.now = current_datetime

@when(
    parsers.parse(
        'user sets a deadline "{raw_deadline}" in UTC for the task'
    ),
    target_fixture="update_result"
)
def when_user_sets_a_deadline_for_the_task(raw_deadline, service, created_task):
    deadline = datetime.strptime(raw_deadline, "%d.%m.%Y %H:%M")
    deadline = deadline.replace(tzinfo=timezone.utc)

    updated_task = None
    exception = None

    try:
        updated_task = service.update_task(
            task_id=created_task.id,
            due_at=deadline
        )
    except Exception as e:
        exception = e

    return {
        "updated_task": updated_task,
        "exception": exception
    }

@when(
    parsers.parse(
        'user sets a deadline "{raw_deadline}" in UTC for the task with id "{task_id}"'
    ),
    target_fixture="update_result"
)
def when_user_sets_a_deadline_for_the_task_with_id(
    raw_deadline,
    task_id,
    service
):
    deadline = datetime.strptime(raw_deadline, "%d.%m.%Y %H:%M")
    deadline = deadline.replace(tzinfo=timezone.utc)

    updated_task = None
    exception = None

    try:
        updated_task = service.update_task(
            task_id=task_id,
            due_at=deadline
        )
    except Exception as e:
        exception = e

    return {
        "updated_task": updated_task,
        "exception": exception
    }
   

@when(
    "user removes the deadline from the task",
    target_fixture="update_result"
)
def when_user_removes_the_deadline_from_the_task(service, created_task):
    updated_task = None
    exception = None

    try:
        updated_task = service.update_task(
            task_id=created_task.id,
            due_at=None
        )
    except Exception as e:
        exception = e

    return {
        "updated_task": updated_task,
        "exception": exception
    }


@then(
    parsers.parse(
        'the task now has the deadline "{raw_expected_deadline}" in UTC'
    ),
)
def then_the_task_now_has_the_deadline(
    created_task,
    raw_expected_deadline,
    repository
):
    expected_deadline = datetime.strptime(raw_expected_deadline, "%d.%m.%Y %H:%M")
    expected_deadline = expected_deadline.replace(tzinfo=timezone.utc)

    loaded_task = repository.get_by_id(created_task.id)
    assert loaded_task.due_at == expected_deadline

@then("the task now has no deadline")
def then_the_task_now_has_no_deadline(
    created_task,
    repository
):
    loaded_task = repository.get_by_id(created_task.id)
    assert loaded_task.due_at is None

@then("task update is rejected because deadline is invalid")
def then_task_update_is_rejected_because_the_deadline_is_invalid(update_result):
    assert update_result['exception'] is not None
    assert isinstance(update_result['exception'], InvalidTaskDueAtError)

@then('task update is rejected because there is no task with such id')
def then_task_update_is_rejected_because_task_was_not_found_by_id(update_result):
    assert update_result['exception'] is not None
    assert isinstance(update_result['exception'], TaskNotFoundError)

@then(
    parsers.parse(
        'the task now has updated_at at "{raw_expected_updated_at}" in UTC'
    ),
)
def then_the_task_now_has_updated_at(
    created_task,
    raw_expected_updated_at,
    repository
):
    expected_updated_at = datetime.strptime(raw_expected_updated_at, "%d.%m.%Y %H:%M")
    expected_updated_at = expected_updated_at.replace(tzinfo=timezone.utc)

    loaded_task = repository.get_by_id(created_task.id)
    assert loaded_task.updated_at == expected_updated_at