import psycopg
from psycopg.rows import dict_row
from task_tracker.models import Task, ValidStatuses, NotSet, NOT_SET
from datetime import datetime, timezone
import task_tracker.constants as constants
from collections.abc import Callable


class PsycopgTaskRepository:
    def __init__(
            self,
            dsn: str,
            now_provider: Callable[[], datetime] | None = None
        ) -> None:
        self._dsn = dsn
        self._now_provider = (
            now_provider
            if now_provider is not None
            else lambda: datetime.now(timezone.utc)
        )

    def _connect(self):
        return psycopg.connect(self._dsn)

    @staticmethod
    def _to_task(row) -> Task:
        return Task(
            id=row[constants.KEY_STORAGE_ID],
            description=row[constants.KEY_STORAGE_DESCRIPTION],
            status=ValidStatuses(row[constants.KEY_STORAGE_STATUS]),
            created_at=row[constants.KEY_STORAGE_CREATED_AT],
            updated_at=row[constants.KEY_STORAGE_UPDATED_AT],
            due_at=row[constants.KEY_STORAGE_DUE_AT],
        )

    def create(
        self, description: str, status: ValidStatuses, due_at: datetime | None = None
    ) -> Task:
        with self._connect() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                now = self._now_provider()
                row = cursor.execute(
                    """
                    INSERT INTO tasks (description, status, due_at, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING *
                    """,
                    (
                        description,
                        status.value,
                        due_at,
                        now,
                        now
                    ),
                ).fetchone()

        return self._to_task(row)

    def get_all(
        self,
        status: ValidStatuses | None = None,
    ) -> list[Task]:

        with self._connect() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                if status is None:
                    rows = cursor.execute("""
                        SELECT *
                        FROM tasks
                        ORDER BY id
                        """).fetchall()
                else:
                    rows = cursor.execute(
                        """
                        SELECT *
                        FROM tasks
                        WHERE status = %s
                        ORDER BY id
                        """,
                        (status.value,),
                    ).fetchall()

        return [self._to_task(row) for row in rows]

    def get_by_id(self, task_id: int) -> Task | None:
        with self._connect() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                row = cursor.execute(
                    """
                    SELECT
                        id,
                        description,
                        status,
                        created_at,
                        updated_at,
                        due_at
                    FROM tasks
                    WHERE id = %s
                    """,
                    (task_id,),
                ).fetchone()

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

        due_at_change_flag = False if due_at is NOT_SET else True
        due_at_value : datetime | None = (
            due_at 
            if due_at is not None and due_at is not NOT_SET
            else None
        )

        with self._connect() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                row = cursor.execute(
                    """
                    UPDATE tasks
                    SET
                        description = COALESCE(%(description)s, description),
                        status = COALESCE(%(status)s, status),
                        due_at = CASE
                            WHEN %(due_at_change_flag)s = True 
                            THEN %(due_at_value)s
                            ELSE due_at
                        END,
                        updated_at = %(now)s
                    WHERE id = %(task_id)s
                    RETURNING *
                    """,
                    {
                        'description': description,
                        'status': status.value if status is not None else None,
                        'due_at_change_flag': due_at_change_flag,
                        'due_at_value': due_at_value,
                        'task_id': task_id,
                        'now': self._now_provider()
                    },
                ).fetchone()

        if row is None:
            return None

        return self._to_task(row)

    def delete(self, task_id: int) -> bool:
        with self._connect() as conn:
            with conn.cursor() as cursor:
                row = cursor.execute(
                    """
                    DELETE FROM tasks
                    WHERE id = %s
                    RETURNING id
                    """,
                    (task_id,),
                ).fetchone()

        return row is not None
