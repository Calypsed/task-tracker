class TaskNotFoundError(Exception):
    def __init__(self, task_id: int) -> None:
        self.task_id = task_id
        super().__init__(f"Task with id {task_id} not found")


class InvalidTaskDescriptionError(Exception):
    def __init__(self, reason) -> None:
        super().__init__(reason)


class InvalidTaskDueAtError(Exception):
    def __init__(self, reason) -> None:
        super().__init__(reason)
