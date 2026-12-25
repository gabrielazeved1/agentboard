import argparse
import sys

import uvicorn

from cidadolandia.api import create_app
from cidadolandia.config import ConfigError, load_config
from cidadolandia.tracker import Tracker

# o endereço não é configurável: o servidor só aceita conexões da própria máquina
LOOPBACK_HOST = "127.0.0.1"


def build_server_config(config, app):
    return uvicorn.Config(
        app,
        host=LOOPBACK_HOST,
        port=config.port,
        log_level="warning",
        access_log=False,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(prog="cidadolandia")
    parser.add_argument("--config", default="cidadolandia.toml", help="arquivo de configuração")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as error:
        print(f"erro: {error}", file=sys.stderr)
        return 1
    tracker = Tracker([project.name for project in config.projects], config.silence_seconds)
    app = create_app(config, tracker)
    uvicorn.Server(build_server_config(config, app)).run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
