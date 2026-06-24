from enum import Enum
from pydantic import BaseModel

class TaskStatus(Enum):
    DONE='done'
    TODO='todo'
    IN_PROGRES='in_progres'



class task(BaseModel):
    sub:str
    status: TaskStatus


print(task(sub="todo1", status="done"))
