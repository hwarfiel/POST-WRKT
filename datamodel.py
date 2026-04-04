from pydantic import BaseModel
from datetime import datetime

class user(BaseModel):
    first_name: str
    last_name: str
    email: str
    date_joined: datetime