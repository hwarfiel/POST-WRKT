from fastapi import APIRouter
from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory="templates")
profile = APIRouter(prefix='/profile', tags=[])