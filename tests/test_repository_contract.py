from task_tracker.models import ValidStatuses, NotSet
from task_tracker.repositories.json_repository import JsonTaskRepository
from task_tracker.repositories.psycopg_repository import PsycopgTaskRepository
from task_tracker.repositories.sqlalchemy_orm_repository import (
    SqlAlchemyOrmTaskRepository,
)
from task_tracker.repositories.sqlalchemy_core_repository import (
    SqlAlchemyCoreTaskRepository,
)
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import pytest
import os
import psycopg
from dotenv import load_dotenv
from task_tracker.constants import RepositoryType
from typing import Any, assert_never
from task_tracker.database.connection import make_sqlalchemy_url
from datetime import datetime, timezone, timedelta

NOT_SET = NotSet.NOT_SET
FIXED_NOW = datetime(2025, 1, 2, 3, 45, 6, 789, tzinfo=timezone.utc)
FUTURE_DUE_AT = datetime(2030, 1, 2, 3, 45, 6, 789, tzinfo=timezone.utc)
FUTURE_DUE_AT_ANOTHER = datetime(2031, 1, 2, 3, 45, 6, 789, tzinfo=timezone.utc)


load_dotenv()

def clear_database(dsn: str) -> None:
    with psycopg.connect(dsn) as conn:
        conn.execute("TRUNCATE TABLE tasks RESTART IDENTITY")


# This fixture builds repositories that have a FIXED now_provider
# Which means they treat the time for create and update as frozen at FIXED_NOW by default
# You can manipulate this set time for repositories inside tests
# To do that use the clock fixture and modify clock.now property
@pytest.fixture(
    params=[
        RepositoryType.JSON,
        RepositoryType.PSYCOPG,
        RepositoryType.SQLALCHEMY_ORM,
        RepositoryType.SQLALCHEMY_CORE,
    ]
)
def repository_factory(request, tmp_path, clock):
    repository_type: RepositoryType = request.param

    match repository_type:
        case RepositoryType.JSON:
            filename = tmp_path / "tasks.json"

            def create_json_repository():
                return JsonTaskRepository(
                    filename=str(filename),
                    now_provider=clock()
                )

            yield create_json_repository
            return

        case RepositoryType.PSYCOPG:
            request.getfixturevalue("migrate_test_database")

            dsn = os.environ["TEST_DATABASE_URL"]

            def create_psycopg_repository():
                return PsycopgTaskRepository(
                    dsn,
                    now_provider=clock()
                )

            clear_database(dsn)
            yield create_psycopg_repository
            clear_database(dsn)
            return

        case RepositoryType.SQLALCHEMY_ORM:
            request.getfixturevalue("migrate_test_database")

            dsn = os.environ["TEST_DATABASE_URL"]
            engine = create_engine(make_sqlalchemy_url(dsn))
            session_factory = sessionmaker(
                bind=engine,
                expire_on_commit=False,
            )

            def create_orm_repository():
                return SqlAlchemyOrmTaskRepository(
                    session_factory,
                    now_provider=clock()
                )

            clear_database(dsn)
            yield create_orm_repository
            clear_database(dsn)
            engine.dispose()
            return

        case RepositoryType.SQLALCHEMY_CORE:
            request.getfixturevalue("migrate_test_database")

            dsn = os.environ["TEST_DATABASE_URL"]
            engine = create_engine(make_sqlalchemy_url(dsn))

            def create_core_repository():
                return SqlAlchemyCoreTaskRepository(
                    engine,
                    now_provider=clock()
                )

            clear_database(dsn)
            yield create_core_repository
            clear_database(dsn)
            engine.dispose()
            return

    assert_never(repository_type)


@pytest.fixture
def repository(repository_factory):
    return repository_factory()


@pytest.mark.parametrize(
    "due_at",
    [
        None,
        datetime(2030, 1, 2, 3, 45, 6, 789, tzinfo=timezone.utc),
    ],
)
def test_create_returns_tasks_with_provided_values(repository, due_at):
    task = repository.create(
        description="Buy groceries", status=ValidStatuses.TODO, due_at=due_at
    )

    assert task.description == "Buy groceries"
    assert task.status == ValidStatuses.TODO
    assert task.due_at == due_at


@pytest.mark.parametrize(
    "due_at",
    [
        None,
        datetime(2030, 1, 2, 3, 45, 6, 789, tzinfo=timezone.utc),
        datetime(2030, 1, 2, 3, 45, 6, 789, tzinfo=timezone(offset=timedelta(hours=5))),
    ],
)
def test_create_persists_task(repository_factory, due_at):
    repo1 = repository_factory()
    created_task = repo1.create(
        description="Learn pytest",
        status=ValidStatuses.TODO,
        due_at=due_at,
    )
    repo2 = repository_factory()

    loaded_task = repo2.get_by_id(created_task.id)

    assert loaded_task == created_task


def test_created_task_dates_have_timestamps(repository):
    task = repository.create(
        "Buy groceries",
        ValidStatuses.TODO,
        due_at=datetime(2030, 1, 2, 3, 45, 6, 789, tzinfo=timezone.utc),
    )

    assert task.created_at is not None
    assert task.updated_at is not None
    assert task.created_at == task.updated_at
    assert task.created_at.tzinfo is not None
    assert task.updated_at.tzinfo is not None
    assert task.due_at.tzinfo is not None


def test_created_task_has_unique_id(repository):
    first_task = repository.create(
        "First task",
        ValidStatuses.TODO,
    )
    second_task = repository.create(
        "Second task",
        ValidStatuses.TODO,
    )

    assert first_task.id != second_task.id


def test_get_all_returns_tasks_ordered_by_id(repository):
    repository.create(
        "First task",
        ValidStatuses.TODO,
    )
    repository.create(
        "Second task",
        ValidStatuses.DONE,
    )

    tasks = repository.get_all()

    assert [task.id for task in tasks] == sorted(task.id for task in tasks)


def test_get_all_can_return_tasks_filtered_by_status(repository):
    todo_task = repository.create(
        "Todo task",
        ValidStatuses.TODO,
    )
    repository.create(
        "Done task",
        ValidStatuses.DONE,
    )
    second_todo_task = repository.create(
        "Another todo task",
        ValidStatuses.TODO,
    )

    tasks = repository.get_all(ValidStatuses.TODO)

    assert tasks == [todo_task, second_todo_task]


def test_get_by_id_returns_a_single_task(repository):
    repository.create(
        "First task",
        ValidStatuses.TODO,
    )
    created_task = repository.create(
        "Second task",
        ValidStatuses.TODO,
    )

    found_task = repository.get_by_id(created_task.id)

    assert found_task is not None
    assert found_task.id == created_task.id
    assert found_task.description == "Second task"


def test_get_by_id_returns_none_when_task_not_found(repository):
    task = repository.get_by_id(999)

    assert task is None


# def test_update_changes_description(repository):
#     task = repository.create(
#         "Old description",
#         ValidStatuses.DONE,
#     )

#     updated = repository.update(
#         task.id,
#         description="New description",
#     )

#     assert updated is not None
#     assert updated.description == "New description"
#     assert updated.status == ValidStatuses.DONE


# def test_update_changes_status(repository):
#     task = repository.create(
#         "Learn pytest",
#         ValidStatuses.TODO,
#     )

#     updated = repository.update(
#         task.id,
#         status=ValidStatuses.DONE,
#     )

#     assert updated is not None
#     assert updated.status == ValidStatuses.DONE
#     assert updated.description == "Learn pytest"

@pytest.mark.parametrize(
        ("old_description",
         "old_status",
         "old_due_at",
         "new_description",
         "new_status",
         "new_due_at",
         "expected_description",
         "expected_status",
         "expected_due_at",),
        (
            ("Description", ValidStatuses.TODO, FUTURE_DUE_AT,
             None, None, NOT_SET,
             "Description", ValidStatuses.TODO, FUTURE_DUE_AT),

            ("Old Description", ValidStatuses.TODO, FUTURE_DUE_AT,
             "New Description", None, NOT_SET,
             "New Description", ValidStatuses.TODO, FUTURE_DUE_AT),

            ("Old Description", ValidStatuses.TODO, FUTURE_DUE_AT,
             "New Description", ValidStatuses.DONE, FUTURE_DUE_AT_ANOTHER,
             "New Description", ValidStatuses.DONE, FUTURE_DUE_AT_ANOTHER)
        )
)
def test_update_persists_and_returns_specified_args_and_omits_not_specified(
    repository_factory,
    old_description,
    old_status,
    old_due_at,
    new_description,
    new_status,
    new_due_at,
    expected_description,
    expected_status,
    expected_due_at,
):
    repo1 = repository_factory()
    task = repo1.create(
        description=old_description,
        status=old_status,
        due_at=old_due_at
    )

    updated_task = repo1.update(
        task.id,
        description=new_description,
        status=new_status,
        due_at=new_due_at
    )

    repo2 = repository_factory()
    loaded_task = repo2.get_by_id(task.id)
    

    assert loaded_task is not None
    assert loaded_task == updated_task
    assert loaded_task.description == expected_description
    assert loaded_task.status == expected_status
    assert loaded_task.due_at == expected_due_at

def test_update_persists_and_returns_due_at_removal(repository_factory):
    repo1 = repository_factory()
    task = repo1.create(
        description="Task Description",
        status=ValidStatuses.TODO,
        due_at=FUTURE_DUE_AT
    )

    updated_task = repo1.update(
        task.id,
        due_at=None
    )

    repo2 = repository_factory()
    loaded_task = repo2.get_by_id(task.id)

    assert loaded_task is not None
    assert loaded_task == updated_task
    assert loaded_task.due_at is None


def test_update_returns_none_when_task_not_found(repository):
    updated = repository.update(
        999,
        description="New description",
    )

    assert updated is None

def test_repository_uses_external_clock_if_provided(repository, clock):
    fixed1 = datetime(2040, 1, 2, 3, 45, 6, 789, tzinfo=timezone.utc)
    fixed2 = datetime(2041, 1, 2, 3, 45, 6, 789, tzinfo=timezone.utc)

    clock.now = fixed1

    created_task = repository.create(
        description="Old Description",
        status=ValidStatuses.TODO
    )

    clock.now = fixed2

    updated_task = repository.update(
        created_task.id,
        description="New Description"
    )

    assert updated_task is not None
    assert updated_task.created_at == fixed1
    assert updated_task.updated_at == fixed2

def test_successful_update_does_not_change_created_at(repository):
    created_task = repository.create(
        description="Old Description",
        status=ValidStatuses.TODO
    )

    updated_task = repository.update(
        created_task.id,
        description="New Description"
        )

    assert updated_task is not None
    assert updated_task.created_at == created_task.created_at

def test_update_without_changes_does_not_change_updated_at(repository):
    task = repository.create(
        "Some task",
        ValidStatuses.TODO,
    )

    updated = repository.update(task.id)

    assert updated is not None
    assert updated.updated_at == task.updated_at


def test_delete_returns_true_when_task_exists(repository):
    repository.create(
        "First task",
        ValidStatuses.TODO,
    )
    task = repository.create(
        "Second task",
        ValidStatuses.TODO,
    )

    deleted = repository.delete(task.id)

    assert deleted is True
    assert repository.get_by_id(task.id) is None


def test_delete_returns_false_when_task_not_found(repository):
    deleted = repository.delete(999)

    assert deleted is False


def test_mutating_returned_task_does_not_change_persisted_task(repository):
    task = repository.create(
        "Created description",
        ValidStatuses.TODO,
    )

    task.description = "New description"

    persisted = repository.get_by_id(task.id)

    assert persisted is not None
    assert persisted.description == "Created description"
