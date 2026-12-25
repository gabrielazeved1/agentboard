import asyncio
import contextlib

from fastapi import FastAPI, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from cidadolandia.display import run_display, write_to_terminal
from cidadolandia.projects import find_project

LOCAL_HOSTS = ["127.0.0.1", "localhost"]


class Event(BaseModel):
    session_id: str = Field(min_length=1)
    cwd: str
    hook_event_name: str = Field(min_length=1)
    notification_type: str | None = None


def create_app(config, tracker, write=write_to_terminal):
    @contextlib.asynccontextmanager
    async def lifespan(app):
        display = asyncio.create_task(run_display(tracker.project_states, write))
        try:
            yield
        finally:
            display.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await display

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)

    # a resposta padrão repete o corpo recebido, que pode ter código e segredos
    @app.exception_handler(RequestValidationError)
    async def reject_invalid_event(request, error):
        return JSONResponse(status_code=422, content={"detail": "evento inválido"})

    # resposta vazia: um corpo json seria lido pelo claude code como decisão do hook
    @app.post("/events", status_code=204)
    async def receive_event(event: Event):
        project = find_project(event.cwd, config.projects)
        tracker.apply(
            project.name if project else None,
            event.session_id,
            event.hook_event_name,
            event.notification_type,
        )
        return Response(status_code=204)

    return app
