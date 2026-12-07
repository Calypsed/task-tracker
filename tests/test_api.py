import pytest
from fastapi.testclient import TestClient
from task_tracker.models import ValidStatuses
from task_tracker.main_api import app, get_service
from task_tracker.services import TaskService
from tests.fakes import FakeTaskRepository
import task_tracker.constants as constants
from datetime import datetime, timezone


FIXED_NOW = datetime(2025, 1, 2, 3, 45, 6, 789, tzinfo=timezone.utc)

FUTURE_DUE_AT = datetime(2030, 1, 2, 3, 45, 6, 789, tzinfo=timezone.utc)
FUTURE_DUE_AT_ALSO = datetime(2035, 1, 2, 3, 45, 6, 789, tzinfo=timezone.utc)
PAST_DUE_AT = datetime(2020, 1, 2, 3, 45, 6, 789, tzinfo=timezone.utc)


@pytest.fixture
def repository():
    return FakeTaskRepository()


@pytest.fixture
def service(repository):
    return TaskService(
        repository,
        now_provider=lambda: FIXED_NOW,
    )


@pytest.fixture
def client(service):
    app.dependency_overrides[get_service] = lambda: service

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()


def test_create_task_returns_201_with_real_dependencies(monkeypatch, tmp_path):
    monkeypatch.setenv("REPOSITORY_TYPE", constants.RepositoryType.JSON.value)
    monkeypatch.setenv(
        "JSON_FILENAME",
        str(tmp_path / "tasks.json"),
    )
    get_service.cache_clear()

    with TestClient(app) as client:
        due_at = FUTURE_DUE_AT
        str_due_at = due_at.isoformat()
        response = client.post(
            "/tasks",
            json={
                constants.KEY_API_DESCRIPTION: "Learn pytest",
                constants.KEY_API_DUE_AT: str_due_at,
            },
        )

    assert response.status_code == 201


@pytest.mark.parametrize(
    ("payload", "expected_due_at"),
    [
        (
            {
                constants.KEY_API_DESCRIPTION: "Learn API testing",
            },
            None,
        ),
        (
            {
                constants.KEY_API_DESCRIPTION: "Learn API testing",
                constants.KEY_API_DUE_AT: None,
            },
            None,
        ),
        (
            {
                constants.KEY_API_DESCRIPTION: "Learn API testing",
                constants.KEY_API_DUE_AT: FUTURE_DUE_AT.isoformat(),
            },
            FUTURE_DUE_AT,
        ),
    ],
)
def test_create_task_returns_created_task(client, payload, expected_due_at):
    response = client.post(
        "/tasks",
        json=payload,
    )

    assert response.status_code == 201
    data = response.json()
    assert data[constants.KEY_API_ID] == 1
    assert data[constants.KEY_API_DESCRIPTION] == "Learn API testing"
    assert data[constants.KEY_API_STATUS] == "todo"
    response_due_at = (
        datetime.fromisoformat(data[constants.KEY_API_DUE_AT])
        if data[constants.KEY_API_DUE_AT] is not None
        else None
    )
    assert response_due_at == expected_due_at
    assert "createdAt" in data
    assert "updatedAt" in data


def test_create_task_returns_422_when_description_is_too_short(client):
    response = client.post(
        "/tasks",
        json={
            constants.KEY_API_DESCRIPTION: "ab",
        },
    )

    assert response.status_code == 422


def test_create_task_returns_422_when_description_is_missing(client):
    response = client.post(
        "/tasks",
        json={},
    )

    assert response.status_code == 422


def test_create_task_returns_422_when_due_at_is_not_timezone_aware(client):
    due_at_no_tz = FUTURE_DUE_AT.replace(tzinfo=None)
    response = client.post(
        "/tasks",
        json={
            constants.KEY_API_DESCRIPTION: "Description",
            constants.KEY_API_DUE_AT: due_at_no_tz.isoformat(),
        },
    )

    assert response.status_code == 422


def test_get_tasks_returns_200_and_all_tasks(client, repository):
    first = repository.create(
        description="First task",
        status=ValidStatuses.TODO,
    )
    second = repository.create(
        description="Second task",
        status=ValidStatuses.DONE,
    )

    response = client.get("/tasks")

    assert response.status_code == 200
    data = response.json()
    assert [task["id"] for task in data] == [
        first.id,
        second.id,
    ]


def test_get_tasks_can_return_tasks_filtered_by_status(client, repository):
    first_todo = repository.create(
        description="First task",
        status=ValidStatuses.DONE,
    )
    repository.create(
        description="Second task",
        status=ValidStatuses.TODO,
    )
    second_todo = repository.create(
        description="Third task",
        status=ValidStatuses.DONE,
    )

    response = client.get("/tasks?status=done")

    assert response.status_code == 200
    data = response.json()
    assert {task["id"] for task in data} == {
        first_todo.id,
        second_todo.id,
    }


def test_get_tasks_returns_422_when_status_is_invalid(client):
    response = client.get("/tasks?status=banana")

    assert response.status_code == 422


def test_get_task_by_id_returns_task(client, repository):
    task = repository.create(
        description="Learn API testing",
        status=ValidStatuses.TODO,
    )

    response = client.get(f"/tasks/{task.id}")

    data = response.json()
    assert response.status_code == 200
    assert data["id"] == task.id
    assert data["description"] == task.description
    assert data["status"] == "todo"


def test_get_task_by_id_returns_422_when_id_not_int(client):
    response = client.get("/tasks/ab")

    assert response.status_code == 422


def test_get_task_by_id_returns_404_when_task_not_found(client):
    response = client.get("/tasks/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Task with id 999 not found"}

def test_update_task_does_not_change_due_at_when_it_is_not_provided(client, repository):
    task = repository.create(
        description="Task description",
        status=ValidStatuses.TODO,
        due_at=FUTURE_DUE_AT
    )

    patch_response = client.patch(
        f"/tasks/{task.id}",
        json={
            constants.KEY_API_DESCRIPTION: "New description",
            constants.KEY_API_STATUS: ValidStatuses.DONE,
        }
    )

    get_response = client.get(f"/tasks/{task.id}")

    assert patch_response.status_code == 204
    data = get_response.json()
    assert data[constants.KEY_API_DESCRIPTION] == "New description"
    assert data[constants.KEY_API_STATUS] == ValidStatuses.DONE
    assert datetime.fromisoformat(data[constants.KEY_API_DUE_AT]) == FUTURE_DUE_AT

def test_update_task_sets_a_new_deadline(client, repository):
    task = repository.create(
        description="Task description",
        status=ValidStatuses.TODO,
    )

    patch_response = client.patch(
        f"/tasks/{task.id}",
        json={
            constants.KEY_API_DUE_AT: datetime.isoformat(FUTURE_DUE_AT)
        }
    )

    get_response = client.get(f"/tasks/{task.id}")

    assert patch_response.status_code == 204
    data = get_response.json()
    assert datetime.fromisoformat(data[constants.KEY_API_DUE_AT]) == FUTURE_DUE_AT

def test_update_task_modifies_existing_deadline(client, repository):
    task = repository.create(
        description="Task description",
        status=ValidStatuses.TODO,
        due_at=FUTURE_DUE_AT
    )

    patch_response = client.patch(
        f"/tasks/{task.id}",
        json={
            constants.KEY_API_DESCRIPTION: "New description",
            constants.KEY_API_STATUS: ValidStatuses.DONE,
            constants.KEY_API_DUE_AT: datetime.isoformat(FUTURE_DUE_AT_ALSO)
        }
    )

    get_response = client.get(f"/tasks/{task.id}")

    assert patch_response.status_code == 204
    data = get_response.json()
    assert data[constants.KEY_API_DESCRIPTION] == "New description"
    assert data[constants.KEY_API_STATUS] == ValidStatuses.DONE
    assert datetime.fromisoformat(data[constants.KEY_API_DUE_AT]) == FUTURE_DUE_AT_ALSO

def test_update_task_removes_existing_deadline(client, repository):
    task = repository.create(
        description="Task description",
        status=ValidStatuses.TODO,
        due_at=FUTURE_DUE_AT
    )

    patch_response = client.patch(
        f"/tasks/{task.id}",
        json={
            constants.KEY_API_DESCRIPTION: "New description",
            constants.KEY_API_STATUS: ValidStatuses.DONE,
            constants.KEY_API_DUE_AT: None
        }
    )

    get_response = client.get(f"/tasks/{task.id}")

    assert patch_response.status_code == 204
    data = get_response.json()
    assert data[constants.KEY_API_DESCRIPTION] == "New description"
    assert data[constants.KEY_API_STATUS] == ValidStatuses.DONE
    assert data[constants.KEY_API_DUE_AT] == None


def test_update_task_returns_code_204_with_empty_body_on_success(client, repository):
    task = repository.create(
        description="Task description",
        status=ValidStatuses.TODO,
    )

    response = client.patch(
        f"/tasks/{task.id}",
        json={
            constants.KEY_API_DESCRIPTION: "New description",
            constants.KEY_API_STATUS: ValidStatuses.DONE,
            constants.KEY_API_DUE_AT: datetime.isoformat(FUTURE_DUE_AT)
        }
    )

    assert response.status_code == 204
    assert response.content == b''

def test_update_task_returns_422_when_request_body_is_empty(client):
    response = client.patch(
        "/tasks/1",
        json={},
    )

    assert response.status_code == 422


def test_update_task_returns_404_when_task_not_found(client):
    response = client.patch(
        "/tasks/999",
        json={
            "status": "done",
        },
    )

    assert response.status_code == 404


def test_update_task_returns_422_when_status_is_invalid(
    client,
):
    #valid status is one of enum ValidStatuses
    response = client.patch(
        "/tasks/1",
        json={
            constants.KEY_API_STATUS: "banana",
        },
    )

    assert response.status_code == 422

# def test_update_task_returns_422_when_description_is_invalid(client):
#     #invalid description has stripped length < 3
#     response = client.patch(
#         "/tasks/1",
#         json={
#             constants.KEY_API_DESCRIPTION: "ab",
#         },
#     )

#     assert response.status_code == 422

@pytest.mark.parametrize(
        "payload",
        (
            {
                constants.KEY_API_DUE_AT: "abc"
            },
            {
                constants.KEY_API_DUE_AT: FUTURE_DUE_AT.replace(tzinfo=None).isoformat()
            },
            {
                constants.KEY_API_DUE_AT: PAST_DUE_AT.isoformat()
            }
        )
)
def test_update_task_returns_422_when_due_at_is_invalid(client, payload, repository):
    #valid due_at is a dt that has tz and is strictly in the future
    task = repository.create(
        description="Task description",
        status=ValidStatuses.TODO,
        due_at=FUTURE_DUE_AT
    )
    patch_response = client.patch(
        f"/tasks/{task.id}",
        json=payload
    )

    get_response = client.get(f"/tasks/{task.id}")
    loaded_task = get_response.json()

    assert patch_response.status_code == 422
    loc = patch_response.json()['detail'][0]['loc']
    assert 'body' in loc
    assert 'dueAt' in loc
    assert loaded_task[constants.KEY_API_DESCRIPTION] == "Task description"
    assert loaded_task[constants.KEY_API_STATUS] == ValidStatuses.TODO
    assert datetime.fromisoformat(loaded_task[constants.KEY_API_DUE_AT]) == FUTURE_DUE_AT
    

def test_delete_task_deletes_task(client, repository):
    task = repository.create(description="Learn API testing", status=ValidStatuses.TODO)
    response = client.delete(f"/tasks/{task.id}")

    assert response.status_code == 204
    assert repository.get_by_id(task.id) is None


def test_delete_task_returns_404_when_task_not_found(client):
    response = client.delete("/tasks/999")

    assert response.status_code == 404
