from typing import Annotated

from fastapi.testclient import TestClient
from main import app

from sqlalchemy.orm import Session
from models import Task, User

from tests.factories.user import UserFactory
from tests.factories.todo import TodoFactory

from schemas import TaskStatus

from faker import Faker
from datetime import datetime, UTC, timedelta






def test_create_user(db: Session, client_user: TestClient):
    payload = {
        "subject": Faker().word(),
        "content": Faker().text(),
        "status": TaskStatus.todo.value,
        "deadline": (datetime.now(UTC) + timedelta(days=2)).isoformat(),
    }

    response = client_user.post("/tasks", json=payload)

    assert response.status_code == 201

    data = response.json()

    assert data["subject"] == payload["subject"]
    assert data["content"] == payload["content"]
    assert data["status"] == payload["status"]

    task = db.query(Task).first()

    assert task is not None
    assert task.subject == payload["subject"]
    assert task.content == payload["content"]
