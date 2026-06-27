import factory
from models import User
from auth import get_password_hash


class UserFactory(factory.alchemy.SQLAlchemyModelFactory):
    class Meta:
        model = User
        sqlalchemy_session_persistence = "commit"
    
    username = factory.Faker("user_name")
    email = factory.Faker("email")
    password_hash = factory.LazyFunction(lambda: get_password_hash("testpassword")) # chage hard code testpassword


    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        if "password" in kwargs:
            kwargs["password_hash"] = get_password_hash(kwargs.pop("password"))
        return super()._create(model_class, *args, **kwargs)
