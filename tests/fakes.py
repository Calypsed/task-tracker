from datetime import datetime, timezone

from task_tracker.models import Task, ValidStatuses, NotSet, NOT_SET
from collections.abc import Callable

class FakeTaskRepository:
    def __init__(
            self,
            now_provider: Callable[[], datetime] | None = None,
        ) -> None:
        self.tasks: list[Task] = []
        self.next_id = 1
        self._now_provider = (
            now_provider
            if now_provider is not None
            else lambda: datetime.now(timezone.utc)
        )

    def create(
        self, *, description: str, status: ValidStatuses, due_at: datetime | None = None
    ) -> Task:
        now = self._now_provider()

        task = Task(
            id=self.next_id,
            description=description,
            status=status,
            created_at=now,
            updated_at=now,
            due_at=due_at,
        )

        self.tasks.append(task)
        self.next_id += 1

        return task

    def get_all(self, status: ValidStatuses | None = None) -> list[Task]:
        if status is None:
            return self.tasks.copy()

        return [task for task in self.tasks if task.status == status]

    def get_by_id(self, task_id: int) -> Task | None:
        for task in self.tasks:
            if task.id == task_id:
                return task

        return None

    def update(
        self,
        task_id: int,
        *,
        description: str | None = None,
        status: ValidStatuses | None = None,
        due_at: datetime | None | NotSet = NOT_SET
    ) -> Task | None:
        task = self.get_by_id(task_id)

        if task is None:
            return None

        if description is not None:
            task.description = description

        if status is not None:
            task.status = status

        if due_at is not NOT_SET:
            task.due_at = due_at

        task.updated_at = self._now_provider()

        return task

    def delete(self, task_id: int) -> bool:
        task = self.get_by_id(task_id)

        if task is None:
            return False

        self.tasks.remove(task)

        return True
