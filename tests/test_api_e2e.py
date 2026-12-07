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

def test_task_can_be_created_and_updated(client):
    old_description = "Old Description"
    post_response = client.post(
        "/tasks",
        json={
            constants.KEY_API_DESCRIPTION: old_description,
            constants.KEY_API_DUE_AT: FUTURE_DUE_AT.isoformat()
        },
    )

    assert post_response.status_code == 201

    get_response = client.get(
        f"/tasks/{post_response.json()[constants.KEY_API_ID]}"
    )

    assert get_response.status_code == 200
    data = get_response.json()
    assert data[constants.KEY_API_DESCRIPTION] == old_description
    assert datetime.fromisoformat(data[constants.KEY_API_DUE_AT]) == FUTURE_DUE_AT

    new_description = "New Description"
    patch_response = client.patch(
        f"/tasks/{post_response.json()[constants.KEY_API_ID]}",
        json={
            constants.KEY_API_DESCRIPTION:new_description,
            constants.KEY_API_STATUS:ValidStatuses.IN_PROGRESS,
            constants.KEY_API_DUE_AT:FUTURE_DUE_AT_ALSO.isoformat()
        }
    )

    assert patch_response.status_code == 204

    get_response = client.get(
        f"/tasks/{post_response.json()[constants.KEY_API_ID]}"
    )

    assert get_response.status_code == 200
    data = get_response.json()
    assert data[constants.KEY_API_DESCRIPTION] == new_description
    assert data[constants.KEY_API_STATUS] == ValidStatuses.IN_PROGRESS
    assert datetime.fromisoformat(data[constants.KEY_API_DUE_AT]) == FUTURE_DUE_AT_ALSO

