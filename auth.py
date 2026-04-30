from fastapi import APIRouter, FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory="templates")

router = APIRouter(prefix='/auth', tags=['auth'])

@router.get("/", response_class=HTMLResponse)
def P_login(request: Request):
    return templates.TemplateResponse(
        name="login.html",
        request=request,
    )

@router.get("/login", response_class=HTMLResponse)
def login(request: Request):
    return templates.TemplateResponse(
        name="home.html",
        request=request
    )

@router.get('/signup_page', response_class=HTMLResponse)
def P_signup(request: Request):
    return templates.TemplateResponse(
        name='signup.html',
        request=request
    )

@router.get('/submit_signup', response_class=HTMLResponse)
def signup(request: Request):
    return templates.TemplateResponse(
        name='login.html',
        request=request
    )
