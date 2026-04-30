from fastapi import FastAPI, Form, Request, APIRouter
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from db import get_db

templates = Jinja2Templates(directory="templates")

router = APIRouter(prefix='/feed', tags=['feed'])

@router.get('/', response_class=HTMLResponse)
def P_feed(request: Request):

    db = get_db()

    return templates.TemplateResponse(
        name="feed.html",
        request=request,
    )