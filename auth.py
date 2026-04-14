from fastapi import APIRouter, FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory="templates")

auth = APIRouter(prefix='/auth', tags=[])

@auth.get("/", response_class=HTMLResponse)
async def P_login(request: Request):
    return templates.TemplateResponse(
        name="landing.html",
        request=request,
    )

@auth.get("/login", response_class=HTMLResponse)
async def login(request: Request):
    return templates.TemplateResponse(
        name="home.html",
        request=request
    )