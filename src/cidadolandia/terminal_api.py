from fastapi import Request
from fastapi.responses import JSONResponse

from cidadolandia.terminals import sessions_of_project

NO_STORE = {"Cache-Control": "no-store"}
BEARER_PREFIX = "bearer "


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


def add_terminal_routes(app, config, access, tmux):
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
