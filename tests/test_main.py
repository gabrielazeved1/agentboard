import uvicorn
from cidadolandia.__main__ import build_server_config, main
from cidadolandia.api import create_app
from cidadolandia.tracker import Tracker

from cidadolandia.config import Config, Project


def write_config(tmp_path, text):
    path = tmp_path / "cidadolandia.toml"
    path.write_text(text)
    return path


class FakeServer:
    instances = []

    def __init__(self, config):
        self.config = config
        self.ran = False
        FakeServer.instances.append(self)

    def run(self):
        self.ran = True


def refuse_to_start(config):
    raise AssertionError("o servidor não deveria subir")


def test_invalid_config_exits_with_error_in_portuguese_and_does_not_start_the_server(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setattr(uvicorn, "Server", refuse_to_start)
    config_path = write_config(tmp_path, "isto não é = = toml")

    exit_code = main(["--config", str(config_path)])

    assert exit_code == 1
    assert "TOML válido" in capsys.readouterr().err


def test_missing_config_file_exits_with_error(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(uvicorn, "Server", refuse_to_start)

    exit_code = main(["--config", str(tmp_path / "nao-existe.toml")])

    assert exit_code == 1
    assert "não encontrado" in capsys.readouterr().err


def test_valid_config_starts_the_server_on_loopback_with_the_configured_port(
    tmp_path, make_project_dir, monkeypatch
):
    FakeServer.instances.clear()
    monkeypatch.setattr(uvicorn, "Server", FakeServer)
    pasta = make_project_dir("api")
    config_path = write_config(
        tmp_path, f'[server]\nport = 9100\n[[project]]\nname = "api"\npath = "{pasta}"\n'
    )

    exit_code = main(["--config", str(config_path)])

    assert exit_code == 0
    (server,) = FakeServer.instances
    assert server.ran
    assert server.config.host == "127.0.0.1"
    assert server.config.port == 9100


def test_server_config_is_fixed_to_loopback_and_does_not_log_requests(make_project_dir):
    projects = (Project("api", make_project_dir("api").resolve()),)
    config = Config(projects=projects, port=9200, silence_seconds=300)
    app = create_app(config, Tracker(["api"], 300), write=lambda text: None)

    server_config = build_server_config(config, app)

    assert server_config.host == "127.0.0.1"
    assert server_config.port == 9200
    assert server_config.access_log is False
    assert server_config.log_level == "warning"
