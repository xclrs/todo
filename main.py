from typing import Annotated

from datetime import datetime, UTC

from fastapi import FastAPI, status, Depends, HTTPException
from schemas import TaskResponse, TaskUpdate

from sqlalchemy import select
from sqlalchemy.orm import Session
from database import Base, engine, get_db
import models

Base.metadata.create_all(engine)

app = FastAPI()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/create", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(task: TaskResponse, db: Annotated[Session, Depends(get_db)]):
   new_task = models.Task(
       subject=task.subject,
       content=task.content,
       is_complete=task.is_complete,
       deadline=task.deadline,
   ) 

   db.add(new_task)
   db.commit()
   db.refresh(new_task)

   return new_task


@app.get("/tasks", response_model=list[TaskResponse])
def get_tasks(db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(models.Task))
    tasks = result.scalars().all()

    return tasks


@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(models.Task).where(models.Task.id == task_id))
    task = result.scalars().first()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    return task


@app.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(update_data: TaskUpdate, task_id: int, db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(models.Task).where(models.Task.id == task_id))
    task_update = result.scalars().first()

    if not task_update:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    if update_data.subject is not None:
        task_update.subject = update_data.subject
    if update_data.content is not None:
        task_update.content = update_data.content
    if update_data.deadline is not None:
        task_update.deadline = update_data.deadline
    if update_data.is_complete is not None:
        task_update.is_complete = update_data.is_complete
    
    task_update.updated_at = datetime.now(UTC)
    

    db.commit()
    db.refresh(task_update)
    return task_update



@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(models.Task).where(models.Task.id == task_id))
    task = result.scalars().first()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    db.delete(task)
    db.commit()