Section           | Invariants |
__________________|____________|
Behaviour         |  Update task description |
HTTP Method       |     PATCH |
URL               |     /tasks/{task_id} |
Path params       |     task_id |
Query params      |     None |
Request body      |     description: str, status: ValidStatuses, due_at: datetime or None |
Successful reply  |     200 |
Errors            |     TaskNotFound : 404 |