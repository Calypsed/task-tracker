from task_tracker.models import Task, ValidStatuses, NotSet, NOT_SET
from task_tracker.database.models import TaskModel
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from datetime import datetime, timezone
from collections.abc import Callable


class SqlAlchemyOrmTaskRepository:
    def __init__(
            self,
            session_factory: sessionmaker[Session],
            now_provider: Callable[[], datetime] | None = None
        ) -> None:
        self._session_factory = session_factory
        self._now_provider = (
            now_provider
            if now_provider is not None
            else lambda: datetime.now(timezone.utc)
        )

    @staticmethod
    def _to_task(model: TaskModel) -> Task:
        return Task(
            id=model.id,
            description=model.description,
            status=ValidStatuses(model.status),
            created_at=model.created_at,
            updated_at=model.updated_at,
            due_at=model.due_at,
        )

    def create(
        self, description: str, status: ValidStatuses, due_at: datetime | None = None
    ) -> Task:
        with self._session_factory() as session:
            now = self._now_provider()
            model = TaskModel(
                description=description,
                status=status.value,
                due_at=due_at,
                created_at=now,
                updated_at=now
            )

            session.add(model)
            session.commit()
            session.refresh(model)

            return self._to_task(model)

    def get_all(
        self,
        status: ValidStatuses | None = None,
    ) -> list[Task]:
        """Return tasks ordered by id in ascending order."""
        with self._session_factory() as session:
            statement = select(TaskModel)

            if status is not None:
                statement = statement.where(TaskModel.status == status.value)

            statement = statement.order_by(TaskModel.id)

            models = session.scalars(statement).all()

            return [self._to_task(model) for model in models]

    def get_by_id(self, task_id: int) -> Task | None:
        with self._session_factory() as session:
            model = session.get(TaskModel, task_id)

            if model is None:
                return None

            return self._to_task(model)

    def update(
        self,
        task_id: int,
        *,
        description: str | None = None,
        status: ValidStatuses | None = None,
        due_at: datetime | NotSet | None = NOT_SET
    ) -> Task | None:
        with self._session_factory() as session:
            model = session.get(TaskModel, task_id)

            if model is None:
                return None

            if description is not None:
                model.description = description

            if status is not None:
                model.status = status.value

            if due_at is not NOT_SET:
                model.due_at = due_at

            model.updated_at = self._now_provider()

            session.commit()
            session.refresh(model)

            return self._to_task(model)

    def delete(self, task_id: int) -> bool:
        with self._session_factory() as session:
            model = session.get(TaskModel, task_id)

            if model is None:
                return False

            session.delete(model)
            session.commit()

            return True
