from task_tracker.models import Task, ValidStatuses, NotSet, NOT_SET
from task_tracker.database.models import TaskModel 
from sqlalchemy import Engine, Table, delete, func, insert, select, update
from sqlalchemy.engine import Row
from typing import cast
from datetime import datetime, timezone
from collections.abc import Callable


class SqlAlchemyCoreTaskRepository:
    def __init__(
            self,
            engine: Engine,
            now_provider: Callable[[], datetime] | None = None
        ) -> None:
        self._engine = engine
        self._table = cast(Table, TaskModel.__table__)
        self._now_provider = (
            now_provider
            if now_provider is not None
            else lambda: datetime.now(timezone.utc)
        )

    @staticmethod
    def _to_task(row: Row) -> Task:
        return Task(
            id=row.id,
            description=row.description,
            status=ValidStatuses(row.status),
            created_at=row.created_at,
            updated_at=row.updated_at,
            due_at=row.due_at,
        )

    def create(
        self, description: str, status: ValidStatuses, due_at: datetime | None = None
    ) -> Task:
        now = self._now_provider()
        statement = (
            insert(self._table)
            .values(
                description=description,
                status=status.value,
                due_at=due_at,
                created_at=now,
                updated_at=now
            )
            .returning(self._table)
        )

        with self._engine.begin() as connection:
            row = connection.execute(statement).one()

        return self._to_task(row)

    def get_all(
        self,
        status: ValidStatuses | None = None,
    ) -> list[Task]:
        """Return tasks ordered by id in ascending order."""
        statement = select(self._table)

        if status is not None:
            statement = statement.where(self._table.c.status == status.value)

        statement = statement.order_by(self._table.c.id)

        with self._engine.connect() as connection:
            rows = connection.execute(statement).all()

        return [self._to_task(row) for row in rows]

    def get_by_id(
        self,
        task_id: int,
    ) -> Task | None:
        statement = select(self._table).where(self._table.c.id == task_id)

        with self._engine.connect() as connection:
            row = connection.execute(statement).one_or_none()

        if row is None:
            return None

        return self._to_task(row)

    def update(
        self,
        task_id: int,
        *,
        description: str | None = None,
        status: ValidStatuses | None = None,
        due_at: datetime | NotSet | None = NOT_SET
    ) -> Task | None:
        if description is None and status is None and due_at is NOT_SET:
            return self.get_by_id(task_id)

        values = {}

        if description is not None:
            values["description"] = description

        if status is not None:
            values["status"] = status.value

        if due_at is not NOT_SET:
            values["due_at"] = due_at

        values["updated_at"] = self._now_provider()

        statement = (
            update(self._table)
            .where(self._table.c.id == task_id)
            .values(**values)
            .returning(self._table)
        )

        with self._engine.begin() as connection:
            row = connection.execute(statement).one_or_none()

        if row is None:
            return None

        return self._to_task(row)

    def delete(
        self,
        task_id: int,
    ) -> bool:
        statement = (
            delete(self._table)
            .where(self._table.c.id == task_id)
            .returning(self._table.c.id)
        )

        with self._engine.begin() as connection:
            deleted_id = connection.execute(statement).scalar_one_or_none()

        return deleted_id is not None
