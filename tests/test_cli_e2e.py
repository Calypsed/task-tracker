import os
import subprocess
import re
from task_tracker.constants import RepositoryType
from task_tracker.models import ValidStatuses, NotSet, NOT_SET
from datetime import datetime, timezone

FIXED_NOW = datetime(2025, 1, 2, 3, 45, 6, 789, tzinfo=timezone.utc)

def run_cli(*args, env=None):
    return subprocess.run(
        [
            "task-tracker",
            *args,
        ],
        capture_output=True,
        text=True,
        env=env,
    )


def test_cli_entrypoint_displays_help():
    result = run_cli("--help")

    assert result.returncode == 0
    assert "Task Tracker CLI" in result.stdout


def test_cli_add_and_list_e2e(tmp_path):
    filename = tmp_path / "tasks.json"

    env = os.environ.copy()
    env["REPOSITORY_TYPE"] = RepositoryType.JSON.value
    env["JSON_FILENAME"] = str(filename)

    add_result = run_cli("add", "Learn pytest", env=env)

    list_result = run_cli("list", env=env)

    assert add_result.returncode == 0
    assert "Task added successfully" in add_result.stdout

    assert list_result.returncode == 0
    assert "Learn pytest" in list_result.stdout


def test_cli_task_lifecycle_e2e(tmp_path):
    filename = tmp_path / "tasks.json"
    env = os.environ.copy()
    env["REPOSITORY_TYPE"] = RepositoryType.JSON.value
    env["JSON_FILENAME"] = str(filename)

    # Assume 2060 is in the future
    add_result = run_cli(
        "add",
        "Learn pytest",
        "-d",
        "18.04.2060",
        env=env)
    assert add_result.returncode == 0
    assert "Task added successfully" in add_result.stdout

    match = re.search(r"ID=(\d+)", add_result.stdout)
    assert match is not None
    task_id = match.group(1)

    list_result = run_cli("list", env=env)
    assert "Learn pytest" in list_result.stdout

    # Assume 2060 is in the future
    update_result = run_cli(
        "update",
        task_id,
        "--description",
        "Learn pytest deeply",
        "--status",
        ValidStatuses.IN_PROGRESS,
        "-d",
        "02.07.2080",
        env=env
    )
    assert update_result.returncode == 0
    assert "Task updated successfully" in update_result.stdout

    mark_progress_result = run_cli("mark-in-progress", task_id, env=env)
    assert mark_progress_result.returncode == 0
    assert "Task marked as in progress" in mark_progress_result.stdout

    mark_done_result = run_cli("mark-done", task_id, env=env)
    assert mark_done_result.returncode == 0
    assert "Task marked as done" in mark_done_result.stdout

    list_done_result = run_cli("list", "done", env=env)
    assert "Learn pytest deeply" in list_done_result.stdout

    delete_result = run_cli("delete", task_id, env=env)
    assert delete_result.returncode == 0

    list_final_result = run_cli("list", env=env)
    assert "Learn pytest deeply" not in list_final_result.stdout
    assert "No tasks found" in list_final_result.stdout
