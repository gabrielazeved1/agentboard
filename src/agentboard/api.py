import asyncio
import contextlib
from pathlib import Path

from fastapi import FastAPI, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.staticfiles import StaticFiles

from agentboard.display import run_display, write_to_terminal
from agentboard.projects import find_project
from agentboard.snapshot import build_snapshot
from agentboard.terminal_api import add_terminal_routes
from agentboard.terminals import TerminalAccess
from agentboard.tmux import Tmux

LOCAL_HOSTS = ["127.0.0.1", "localhost"]
WEB_DIR = Path(__file__).parent / "web"

TERMINAL_PAGE = "/terminal.html"


# a página só carrega o que vem do próprio servidor. a do terminal precisa de estilo inline, porque
# o xterm cria <style> sozinho, e do websocket para o mesmo endereço: só ela afrouxa a regra
def security_headers_for(path, port):
    policy = "default-src 'self'"
    if path == TERMINAL_PAGE:
        policy += (
            f"; style-src 'self' 'unsafe-inline'; connect-src 'self' "
            f"ws://127.0.0.1:{port} ws://localhost:{port}"
        )
    return {"Content-Security-Policy": policy, "X-Content-Type-Options": "nosniff"}


class Event(BaseModel):
    session_id: str = Field(min_length=1)
    cwd: str
    hook_event_name: str = Field(min_length=1)
    notification_type: str | None = None


def create_app(
    config, tracker, write=write_to_terminal, access=None, tmux=None, notice=None, logins=None
):
    access = access or TerminalAccess.disabled()
    tmux = tmux or Tmux.find()

    @contextlib.asynccontextmanager
    async def lifespan(app):
        display = asyncio.create_task(run_display(tracker.project_states, write, notice=notice))
        try:
            yield
        finally:
            display.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await display

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)

    # registrado depois do filtro de host, então também vale para as respostas 400 dele
    @app.middleware("http")
    async def add_security_headers(request, call_next):
        response = await call_next(request)
        response.headers.update(security_headers_for(request.url.path, config.port))
        return response

    # a resposta padrão repete o corpo recebido, que pode ter código e segredos
    @app.exception_handler(RequestValidationError)
    async def reject_invalid_event(request, error):
        return JSONResponse(status_code=422, content={"detail": "evento inválido"})

    # o erro inesperado é tratado pelo middleware de fora, que não passa pelo de cabeçalhos acima.
    # ele continua sendo registrado pelo servidor, só a resposta ganha os cabeçalhos
    @app.exception_handler(Exception)
    async def answer_unexpected_error(request, error):
        return PlainTextResponse(
            "Internal Server Error",
            status_code=500,
            headers=security_headers_for(request.url.path, config.port),
        )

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

    # sem cache: o navegador nunca pode mostrar um estado guardado como se fosse o atual
    @app.get("/state")
    async def read_state():
        return JSONResponse(
            build_snapshot(tracker.project_states()), headers={"Cache-Control": "no-store"}
        )

    # sem ícone: o navegador pede /favicon.ico sozinho, e a resposta vazia evita um 404
    @app.get("/favicon.ico", status_code=204)
    async def answer_without_favicon():
        return Response(status_code=204)

    add_terminal_routes(app, config, access, tmux, logins=logins)

    # por último: as rotas acima têm prioridade sobre os arquivos da página
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")

    return app
