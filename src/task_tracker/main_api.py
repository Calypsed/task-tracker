from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from task_tracker.models import ValidStatuses, TaskCreate, TaskUpdate, TaskResponse
from task_tracker.services import TaskService
from task_tracker.repositories.repository_factory import create_repository
from task_tracker.exceptions import TaskNotFoundError, InvalidTaskDueAtError
from dotenv import load_dotenv
from task_tracker.models import Task
from functools import lru_cache


def to_task_response(task: Task) -> TaskResponse:
    return TaskResponse(
        id=task.id,
        description=task.description,
        status=task.status,
        created_at=task.created_at,
        updated_at=task.updated_at,
        due_at=task.due_at,
    )


load_dotenv()

app = FastAPI()


@lru_cache
def get_service() -> TaskService:
    repository = create_repository()
    return TaskService(repository)


@app.exception_handler(TaskNotFoundError)
def task_not_found_handler(request: Request, exc: TaskNotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})

@app.exception_handler(InvalidTaskDueAtError)
def invalid_due_at_handler(request: Request, exc: InvalidTaskDueAtError):
    return JSONResponse(status_code=422, content={
        "detail": [
            {
                "loc": ["body", "dueAt"],
                "msg": str(exc),
                "type": "datetime_validation"
            }
        ]
    })


@app.get("/tasks", response_model=list[TaskResponse])
def get_tasks(
    status: ValidStatuses | None = None, service: TaskService = Depends(get_service)
):
    return [to_task_response(t) for t in service.get_tasks(status)]


@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, service: TaskService = Depends(get_service)):
    return to_task_response(service.get_task_by_id(task_id))


@app.patch(
        "/tasks/{task_id}",
        status_code=204
)
def update_task(
    task_id: int,
    task_update: TaskUpdate,
    service: TaskService = Depends(get_service),
):
    service.update_task(
        task_id,
        description=task_update.description,
        status=task_update.status,
        due_at=task_update.due_at
    )


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, service: TaskService = Depends(get_service)):
    service.delete_task(task_id)


@app.post("/tasks", response_model=TaskResponse, status_code=201)
def create_task(task: TaskCreate, service: TaskService = Depends(get_service)):
    return to_task_response(
        service.create_task(description=task.description, due_at=task.due_at)
    )
