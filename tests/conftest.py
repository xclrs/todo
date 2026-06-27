from typing import Generator
from config import settings 
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.orm import sessionmaker, Session
from database import Base

from fastapi.testclient import TestClient
from main import app

from tests.factories.todo import TodoFactory
from tests.factories.user import UserFactory
from models import User

from database import get_db

from auth import create_access_token

import pytest

admin_engine = create_engine(settings.postgresql_admin_database_url, isolation_level="AUTOCOMMIT")

engine = create_engine(settings.postgresql_test_database_url)
TestingSessionLocal = sessionmaker(autoflush=False, autocommit=False, bind=engine)

def create_test_database():
    """Create a test database if it doesn't exists"""
    try:
        with admin_engine.connect() as connection:
            connection.execute(text(f"CREATE DATABASE {settings.postgresql_test_database_url.split("/")[-1]} OWNER todoowner"))

    except ProgrammingError:
        print("Database is already exists, continuing . . .")
        

@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    """Create the test database before any tests run,
        and drop it after all tests are done."""

    create_test_database()
    Base.metadata.create_all(bind=engine)

    yield

    Base.metadata.drop_all(bind=engine)

    
@pytest.fixture(scope="function")
def db() -> Generator:
    """
    Create a new database session for each test and roll it back after the test. 
    """

    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(autouse=True)
def set_session_for_factories(db: sessionmaker):
    UserFactory._meta.sqlalchemy_session = db
    TodoFactory._meta.sqlalchemy_session = db



@pytest.fixture(scope="function")
def client(db: Session) -> Generator[TestClient, None, None]: # Generator[YieldType, SendType, ReturnType]
    """
    Provide a TestClient that uses test database session.
    Override the get_db dependency to use the test session.
    """

    def override_get_db():
        yield db
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()



@pytest.fixture(scope="function")
def client_superuser(client: TestClient) -> Generator[TestClient, None, None]:
    """
    Fixture that return a TestClient with superuser authentication headers.
    It also create a user in DB
    """
    user: User = UserFactory(
        email="superuser@gmail.com",
        password="superuserpass",
        username="superuser"
    )
    access_token = create_access_token({"sub": str(user.id)})
    headers = {"Authorization": f"Bearer {access_token}"}
    
    # Modify the client to automatically include the superuser heasers in each requests
    client.headers.update(headers)
    
    yield client

    # Clean up: Remove the superuser headers after the test
    client.headers.clear()


@pytest.fixture(scope="function")
def client_user(client: TestClient) -> Generator[TestClient, None, None]:
    """
    Fixture that returns a TestClient with authentication headers . it also create user in DB.
    """
    user: User = UserFactory()
    access_token = create_access_token({"sub": str(user.id)})
    headers = {"Authorization": f"Bearer {access_token}"}
    client.headers.update(headers)
    yield client
    client.headers.clear()