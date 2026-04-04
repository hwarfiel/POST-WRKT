from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.get('/', response_class=HTMLResponse)
async def P_landing(request: Request):
    return templates.TemplateResponse(
        name="landing.html",
        request=request,
    )


# @app.get('/camera', response_class=HTMLResponse)
# async def P_camera():
#     return templates.TemplateResponse(
#         name="camera.html"
#     )

# @app.get('/feed', response_class=HTMLResponse)
# async def P_home():
#     return templates.TemplateResponse(
#         name="feed.html"
#     )

# @app.get('/account', response_class=HTMLResponse)
# async def P_account():
#     return templates.TemplateResponse(
#         name="account.html"
#     )
