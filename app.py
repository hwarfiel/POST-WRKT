from fastapi import FastAPI, Form, Request, APIRouter
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

from db import get_db, init_db

from auth import router as auth_router
from camera import router as camera_router
from feed import router as feed_router
from profile import router as profile_router

app = FastAPI()
app.include_router(auth_router)
app.include_router(camera_router)
app.include_router(feed_router)
app.include_router(profile_router)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.get('/', response_class=HTMLResponse)
def P_landing(request: Request):
    return templates.TemplateResponse(
        name="landing.html",
        request=request,
    )

if __name__ == "__main__":
     uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
    # Use "main:app" string for auto-reload to work