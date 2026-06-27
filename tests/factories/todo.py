import factory
from models import Task
from datetime import datetime, UTC, timedelta
from schemas import TaskStatus
from tests.factories.user import UserFactory

class TodoFactory(factory.alchemy.SQLAlchemyModelFactory):
    class Meta:
        model = Task
        sqlalchemy_session_persistence = "commit"
    
    subject = factory.Faker("word")
    content = factory.Faker("text")
    created_at = factory.LazyFunction(lambda: datetime.now(UTC))
    updated_at = factory.LazyFunction(lambda: datetime.now(UTC))
    deadline = factory.LazyFunction(lambda: datetime.now(UTC) + timedelta(days=2))
    status = factory.Iterator(TaskStatus)

    author = factory.SubFactory(UserFactory)