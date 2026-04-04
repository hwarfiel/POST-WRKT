from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from datamodel import user

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.get('/', response_class=HTMLResponse)
async def P_landing():
    return templates.TemplateResponse(
        name="login.html"
    )

@app.get("/login", response_class=HTMLResponse)
async def P_login():
    return templates.TemplateResponse(
        name="login.html"
    )

@app.get("/login", response_class=HTMLResponse)
async def login():
    return templates.TemplateResponse(
        name="login.html"
    )

@app.get('/camera', response_class=HTMLResponse)
async def P_camera():
    return templates.TemplateResponse(
        name="camera.html"
    )

@app.get('/feed', response_class=HTMLResponse)
async def P_home():
    return templates.TemplateResponse(
        name="feed.html"
    )

@app.get('/account', response_class=HTMLResponse)
async def P_account():
    return templates.TemplateResponse(
        name="account.html"
    )
