import argparse
import asyncio
import sys

import uvicorn

from agentboard.api import create_app
from agentboard.config import ConfigError, load_config
from agentboard.terminals import TerminalAccess
from agentboard.tmux import Tmux
from agentboard.tracker import Tracker

# o endereço não é configurável: o servidor só aceita conexões da própria máquina
LOOPBACK_HOST = "127.0.0.1"
# a primeira mensagem do navegador cabe em 1 KiB: o dobro disso é recusado antes de chegar ao código
WEBSOCKET_MAX_BYTES = 2048
# com o controle, 20.100 caracteres cabem numa mensagem mesmo no pior caso do json (6 bytes cada)
CONTROL_WEBSOCKET_MAX_BYTES = 131072
CONTROL_WITHOUT_VIEW_NOTICE = "O controle não tem efeito sem --view-terminals."
CONTROL_NOTICE = (
    "Controle ligado: quem tiver o token pode digitar nas sessões. "
    "Quem entrar fica com acesso por 8 horas."
)
TMUX_NOTICES = {
    "missing": "tmux não encontrado",
    "old": "tmux 3.2 ou mais novo é necessário",
}


def build_server_config(config, app, control=False):
    return uvicorn.Config(
        app,
        host=LOOPBACK_HOST,
        port=config.port,
        log_level="warning",
        access_log=False,
        ws_max_size=CONTROL_WEBSOCKET_MAX_BYTES if control else WEBSOCKET_MAX_BYTES,
    )


# o link com o token só aparece na tela do terminal onde o servidor foi iniciado
def build_notice(access, port, tmux_status):
    lines = [
        f"Terminais ao vivo ligados. Abra: http://{LOOPBACK_HOST}:{port}/#token={access.token}"
    ]
    if access.control:
        lines.append(CONTROL_NOTICE)
    if tmux_status in TMUX_NOTICES:
        lines.append(TMUX_NOTICES[tmux_status])
    return "\n".join(lines)


def main(argv=None, tmux=None):
    parser = argparse.ArgumentParser(prog="agentboard")
    parser.add_argument("--config", default="agentboard.toml", help="arquivo de configuração")
    parser.add_argument(
        "--view-terminals",
        action="store_true",
        help="mostra, só para leitura, o terminal das sessões do tmux de cada projeto",
    )
    parser.add_argument(
        "--control-terminals",
        action="store_true",
        help="deixa digitar, pela aba do terminal, nas sessões que --view-terminals mostra",
    )
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as error:
        print(f"erro: {error}", file=sys.stderr)
        return 1
    tracker = Tracker([project.name for project in config.projects], config.silence_seconds)
    tmux = tmux or Tmux.find()
    access, notice = TerminalAccess.disabled(), None
    if args.view_terminals:
        access = TerminalAccess.enabled_for(config.port, control=args.control_terminals)
        notice = build_notice(access, config.port, asyncio.run(tmux.status()))
    elif args.control_terminals:
        notice = CONTROL_WITHOUT_VIEW_NOTICE
    app = create_app(config, tracker, access=access, tmux=tmux, notice=notice)
    uvicorn.Server(build_server_config(config, app, control=access.control)).run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
