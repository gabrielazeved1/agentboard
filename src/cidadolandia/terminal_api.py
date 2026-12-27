import asyncio
import json

from fastapi import Request, WebSocket
from fastapi.responses import JSONResponse
from starlette.websockets import WebSocketDisconnect

from cidadolandia.terminals import sessions_of_project
from cidadolandia.viewer import open_viewer

NO_STORE = {"Cache-Control": "no-store"}
BEARER_PREFIX = "bearer "
FIRST_MESSAGE_SECONDS = 5
CHECK_SECONDS = 2
FIRST_MESSAGE_MAX_BYTES = 1024
OPEN_FIELDS = {"type", "token", "project", "session"}
# `mode` é opcional: quem não o manda é uma conexão só de ver, como na 005, e não ouve nada novo
OPEN_MODES = {"view", "control"}
CLOSE_NORMAL = 1000
CLOSE_POLICY = 1008
CLOSE_BAD_FIRST_MESSAGE = 4400
CLOSE_BAD_TOKEN = 4401
CLOSE_NOT_FOUND = 4404
CLOSE_TMUX_FAILED = 4500


def refuse(status_code, detail):
    return JSONResponse(status_code=status_code, content={"detail": detail}, headers=NO_STORE)


def bearer_token(authorization):
    if authorization is None or not authorization.lower().startswith(BEARER_PREFIX):
        return None
    return authorization[len(BEARER_PREFIX) :].strip() or None


# a ordem é fixa: desligada, origem, token. o host já foi conferido pelo filtro de host
def refusal_for(request, access):
    if not access.enabled:
        return refuse(403, "visualização desligada")
    origin = request.headers.get("origin")
    if origin is not None and not access.accepts_origin(origin):
        return refuse(403, "origem não permitida")
    if not access.accepts_token(bearer_token(request.headers.get("authorization"))):
        return refuse(401, "token inválido")
    return None


def parse_open_message(message):
    text = message.get("text")
    if text is None or len(text.encode()) > FIRST_MESSAGE_MAX_BYTES:
        return None
    try:
        fields = json.loads(text)
    except ValueError:
        return None
    if not isinstance(fields, dict) or set(fields) not in (OPEN_FIELDS, OPEN_FIELDS | {"mode"}):
        return None
    if not all(isinstance(value, str) for value in fields.values()) or fields["type"] != "open":
        return None
    if fields.get("mode", "view") not in OPEN_MODES:
        return None
    return {**fields, "mode": fields.get("mode")}


async def read_open_message(websocket, seconds):
    try:
        message = await asyncio.wait_for(websocket.receive(), seconds)
    except TimeoutError:
        await websocket.close(code=CLOSE_BAD_FIRST_MESSAGE)
        return None
    if message["type"] == "websocket.disconnect":
        return None
    fields = parse_open_message(message)
    if fields is None:
        await websocket.close(code=CLOSE_BAD_FIRST_MESSAGE)
    return fields


# depois da primeira mensagem o navegador não tem nada a dizer: qualquer coisa que venha (texto ou
# bytes) nunca é lida como dado, só encerra a conexão. devolve se o navegador falou em vez de sair
async def browser_spoke(websocket):
    message = await websocket.receive()
    return message["type"] != "websocket.disconnect"


# o cliente do tmux só sai da tela alternativa quando está saindo. nessa hora ele limpa a tela e
# escreve "[exited]", o que apagaria o último conteúdo: dali em diante nada mais é repassado
LEAVE_ALTERNATE_SCREEN = b"\x1b[?1049l"


async def send_the_screen(websocket, viewer):
    leaving = False
    async for chunk in viewer.read_chunks():
        leaving = leaving or LEAVE_ALTERNATE_SCREEN in chunk
        if not leaving:
            await websocket.send_bytes(chunk)


def add_terminal_routes(
    app,
    config,
    access,
    tmux,
    first_message_seconds=FIRST_MESSAGE_SECONDS,
    check_seconds=CHECK_SECONDS,
):
    @app.get("/terminals/status")
    async def read_terminals_status():
        return JSONResponse({"enabled": access.enabled}, headers=NO_STORE)

    @app.get("/terminals/sessions")
    async def read_terminal_sessions(request: Request):
        refusal = refusal_for(request, access)
        if refusal is not None:
            return refusal
        project = request.query_params.get("project")
        if not any(candidate.name == project for candidate in config.projects):
            return refuse(404, "projeto não encontrado")
        listing = await tmux.list_sessions()
        sessions = sessions_of_project(config.projects, project, listing.sessions)
        body = {
            "tmux": listing.state,
            "sessions": [
                {"name": session.name, "columns": session.columns, "rows": session.rows}
                for session in sessions
            ],
        }
        return JSONResponse(body, headers=NO_STORE)

    # a recusa antes do accept vira 403 no aperto de mão, e nada do pedido volta na resposta
    @app.websocket("/terminals/ws")
    async def stream_terminal(websocket: WebSocket):
        if not access.enabled or not access.accepts_origin(websocket.headers.get("origin")):
            await websocket.close(code=CLOSE_POLICY)
            return
        await websocket.accept()
        fields = await read_open_message(websocket, first_message_seconds)
        if fields is None:
            return
        if not access.accepts_token(fields["token"]):
            await websocket.close(code=CLOSE_BAD_TOKEN)
            return
        # a lista é lida de novo agora: o servidor só age numa sessão que o tmux acabou de listar
        listing = await tmux.list_sessions()
        sessions = sessions_of_project(config.projects, fields["project"], listing.sessions)
        chosen = next((s for s in sessions if s.name == fields["session"]), None)
        if chosen is None:
            await websocket.close(code=CLOSE_NOT_FOUND)
            return
        lines = await tmux.status_lines(chosen.name)
        watch = SessionWatch(tmux, config, fields["project"], chosen.name, check_seconds)
        size = (chosen.columns, chosen.rows + lines)
        await serve_viewer(websocket, tmux, watch, size, fields["mode"], access.control)


# relê a sessão aberta de tempos em tempos. uma consulta por vez: a próxima só começa depois de
# esta acabar e de esperar o intervalo
class SessionWatch:
    def __init__(self, tmux, config, project, name, seconds):
        self.tmux = tmux
        self.config = config
        self.project = project
        self.name = name
        self.seconds = seconds

    async def read_size(self):
        listing = await self.tmux.list_sessions()
        sessions = sessions_of_project(self.config.projects, self.project, listing.sessions)
        session = next((s for s in sessions if s.name == self.name), None)
        if session is None:
            return None
        return session.columns, session.rows + await self.tmux.status_lines(self.name)

    # None quando a sessão acabou, ou o tamanho novo. uma consulta que falha ou demora parece uma
    # lista vazia, então só dá a sessão por encerrada depois de duas leituras seguidas sem ela
    async def wait_for_a_change(self, size):
        while True:
            await asyncio.sleep(self.seconds)
            found = await self.read_size() or await self.read_size()
            if found != size:
                return found


# `mode` é None para quem abriu sem ele. só quem o mandou ouve o quadro `control`, uma vez, logo
# depois do primeiro `ready`
async def serve_viewer(websocket, tmux, watch, size, mode=None, control_on=False):
    message_kind = "ready"
    try:
        while size is not None:
            async with open_viewer(tmux.executable, watch.name, *size) as viewer:
                columns, rows = size
                await websocket.send_text(
                    json.dumps({"type": message_kind, "columns": columns, "rows": rows})
                )
                if message_kind == "ready" and mode is not None:
                    await websocket.send_text(
                        json.dumps({"type": "control", "enabled": control_on})
                    )
                message_kind = "resize"
                size = await keep_streaming(websocket, viewer, watch, size)
    except OSError:
        await close_quietly(websocket, CLOSE_TMUX_FAILED)


# quem acabar primeiro encerra os outros: o cliente do tmux (a sessão acabou), o navegador, ou a
# conferência (a sessão sumiu ou mudou de tamanho). devolve o tamanho novo se o cliente precisa
# recomeçar, ou None quando a conexão acabou
async def keep_streaming(websocket, viewer, watch, size):
    screen = asyncio.create_task(send_the_screen(websocket, viewer))
    leaving = asyncio.create_task(browser_spoke(websocket))
    change = asyncio.create_task(watch.wait_for_a_change(size))
    tasks = (screen, leaving, change)
    try:
        done, _ = await asyncio.wait(set(tasks), return_when=asyncio.FIRST_COMPLETED)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
    if change in done:
        # um erro na conferência é um defeito e sobe, em vez de deixar a conexão aberta e parada
        new_size = change.result()
        if new_size is not None:
            return new_size
        await end_the_session(websocket)
    elif screen in done and screen.exception() is None:
        await end_the_session(websocket)
    elif leaving in done and leaving.result():
        await close_quietly(websocket, CLOSE_POLICY)
    return None


async def end_the_session(websocket):
    await websocket.send_text(json.dumps({"type": "ended"}))
    await close_quietly(websocket, CLOSE_NORMAL)


# o navegador pode já ter ido embora: fechar de novo não é erro
async def close_quietly(websocket, code):
    try:
        await websocket.close(code=code)
    except (WebSocketDisconnect, RuntimeError):
        pass
