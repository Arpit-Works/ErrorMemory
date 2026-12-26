from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from fastapi.concurrency import run_in_threadpool
from fastapi.responses import PlainTextResponse

from app.core.masking import mask
from app.core.validation import read_input
from app.db.connection import initialize

APP_DIR = Path(__file__).resolve().parent
DEFAULT_DB = APP_DIR.parent / "data" / "errormemory.db"
templates = Jinja2Templates(directory=APP_DIR / "templates")


def create_app(database: Path = DEFAULT_DB) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        initialize(database)
        yield

    app = FastAPI(title="ErrorMemory", lifespan=lifespan, openapi_url=None)
    app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")

    @app.get("/")
    async def home(request: Request):
        mode = "incident" if request.query_params.get("mode") == "incident" else "traceback"
        return templates.TemplateResponse(request, "index.html", {"mode": mode})

    @app.post("/preview/{mode}")
    async def preview(request: Request, mode: str):
        text = await read_input(request, mode)
        masked = await run_in_threadpool(mask, text)
        return PlainTextResponse(masked, headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        })

    return app


app = create_app()
