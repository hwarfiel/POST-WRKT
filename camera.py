from fastapi import FastAPI, Form, Request, APIRouter
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from db import get_db

templates = Jinja2Templates(directory="templates")

router = APIRouter(prefix='/camera', tags=['camera'])

@router.get('/', response_class=HTMLResponse)
def P_camera(request: Request):
    return templates.TemplateResponse(
        name="camera.html",
        request=request,
    )

@router.post('/post', response_class=HTMLResponse)
def post_picture(request: Request):
    
    db = get_db


    return templates.TemplateResponse(
    
    )