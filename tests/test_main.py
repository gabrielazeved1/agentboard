import logging
import time

import uvicorn
from fastapi.testclient import TestClient

from agentboard import __main__ as entry_point
from agentboard.__main__ import build_server_config, main
from agentboard.api import create_app
from agentboard.config import Config, Project
from agentboard.tmux import Tmux
from agentboard.tracker import Tracker


def write_config(tmp_path, text):
    path = tmp_path / "agentboard.toml"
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


class RecordedStart:
    def __init__(self, monkeypatch):
        self.created = []
        self.screens = []
        monkeypatch.setattr(uvicorn, "Server", FakeServer)
        real_create_app = create_app

        def recording_create_app(config, tracker, **options):
            self.created.append(options)
            return real_create_app(config, tracker, write=self.screens.append, **options)

        monkeypatch.setattr(entry_point, "create_app", recording_create_app)

    def start(self, tmp_path, *options, tmux=None):
        pasta = tmp_path / "pasta-do-main"
        pasta.mkdir(exist_ok=True)
        config_path = write_config(
            tmp_path, f'[server]\nport = 9100\n[[project]]\nname = "api"\npath = "{pasta}"\n'
        )
        FakeServer.instances.clear()
        self.created.clear()
        assert main(["--config", str(config_path), *options], tmux=tmux) == 0
        return self.created[-1]

    def first_screen(self):
        (server,) = FakeServer.instances
        with TestClient(server.config.app, base_url="http://127.0.0.1"):
            deadline = time.monotonic() + 3
            while not self.screens and time.monotonic() < deadline:
                time.sleep(0.01)
        return self.screens[0]


def token_line(folder):
    return (
        f"O token também está em {folder.resolve() / 'agentboard.token'} "
        "(muda a cada início e a cada 8 horas)."
    )


def test_the_view_option_turns_the_access_on_and_puts_the_link_in_the_notice(
    tmp_path, monkeypatch, fake_tmux
):
    recorded = RecordedStart(monkeypatch)

    options = recorded.start(tmp_path, "--view-terminals", tmux=Tmux(str(fake_tmux)))

    access = options["access"]
    assert access.enabled is True
    assert len(access.token) == 43
    assert options["notice"].splitlines() == [
        f"Terminais ao vivo ligados. Abra: http://127.0.0.1:9100/#token={access.token}",
        token_line(tmp_path),
    ]
    assert access.accepts_origin("http://127.0.0.1:9100")
    assert not access.accepts_origin("http://127.0.0.1:8765")


def test_without_the_option_the_access_is_off_and_there_is_no_notice(
    tmp_path, monkeypatch, fake_tmux
):
    recorded = RecordedStart(monkeypatch)

    options = recorded.start(tmp_path, tmux=Tmux(str(fake_tmux)))

    assert options["access"].enabled is False
    assert options["access"].token is None
    assert options["notice"] is None
    assert "token" not in recorded.first_screen()


def test_the_token_is_new_in_every_start(tmp_path, monkeypatch, fake_tmux):
    recorded = RecordedStart(monkeypatch)
    tmux = Tmux(str(fake_tmux))

    first = recorded.start(tmp_path, "--view-terminals", tmux=tmux)
    second = recorded.start(tmp_path, "--view-terminals", tmux=tmux)

    assert first["access"].token != second["access"].token


def test_the_screen_shows_the_link_but_nothing_else_shows_the_token(
    tmp_path, monkeypatch, fake_tmux, caplog, capsys
):
    recorded = RecordedStart(monkeypatch)

    with caplog.at_level(logging.DEBUG):
        options = recorded.start(tmp_path, "--view-terminals", tmux=Tmux(str(fake_tmux)))
        screen = recorded.first_screen()

    token = options["access"].token
    assert f"#token={token}" in screen
    assert token not in caplog.text
    printed = capsys.readouterr()
    assert token not in printed.out
    assert token not in printed.err


def test_a_missing_tmux_adds_a_second_line_and_the_server_still_starts(tmp_path, monkeypatch):
    recorded = RecordedStart(monkeypatch)

    options = recorded.start(tmp_path, "--view-terminals", tmux=Tmux(None))

    first, token_notice, second = options["notice"].splitlines()
    assert first.startswith("Terminais ao vivo ligados. Abra: ")
    assert token_notice == token_line(tmp_path)
    assert second == "tmux não encontrado"
    assert FakeServer.instances[0].ran


def test_an_old_tmux_adds_a_second_line(tmp_path, monkeypatch, fake_tmux, fake_tmux_scenario):
    fake_tmux_scenario.update(version="tmux 3.1")
    recorded = RecordedStart(monkeypatch)

    options = recorded.start(tmp_path, "--view-terminals", tmux=Tmux(str(fake_tmux)))

    assert options["notice"].splitlines()[2] == "tmux 3.2 ou mais novo é necessário"


def test_the_server_limits_a_websocket_message_to_2048_bytes(make_project_dir):
    projects = (Project("api", make_project_dir("api").resolve()),)
    config = Config(projects=projects, port=9200, silence_seconds=300)
    app = create_app(config, Tracker(["api"], 300), write=lambda text: None)

    assert build_server_config(config, app).ws_max_size == 2048


CONTROL_LINE = (
    "Controle ligado: quem tiver o token pode digitar nas sessões. "
    "Quem entrar fica com acesso por 8 horas."
)
CONTROL_WITHOUT_VIEW = "O controle não tem efeito sem --view-terminals."


def test_the_two_options_turn_the_control_on_and_the_notice_says_so(
    tmp_path, monkeypatch, fake_tmux
):
    recorded = RecordedStart(monkeypatch)

    options = recorded.start(
        tmp_path, "--view-terminals", "--control-terminals", tmux=Tmux(str(fake_tmux))
    )

    access = options["access"]
    assert access.enabled is True
    assert access.control is True
    assert options["notice"].splitlines() == [
        f"Terminais ao vivo ligados. Abra: http://127.0.0.1:9100/#token={access.token}",
        token_line(tmp_path),
        CONTROL_LINE,
    ]


def test_the_control_line_comes_before_the_tmux_line(tmp_path, monkeypatch):
    recorded = RecordedStart(monkeypatch)

    options = recorded.start(tmp_path, "--view-terminals", "--control-terminals", tmux=Tmux(None))

    assert options["notice"].splitlines()[2:] == [CONTROL_LINE, "tmux não encontrado"]


def test_the_view_option_alone_does_not_turn_the_control_on(tmp_path, monkeypatch, fake_tmux):
    recorded = RecordedStart(monkeypatch)

    options = recorded.start(tmp_path, "--view-terminals", tmux=Tmux(str(fake_tmux)))

    assert options["access"].control is False
    assert CONTROL_LINE not in options["notice"]


def test_the_control_option_alone_turns_nothing_on_and_says_so(tmp_path, monkeypatch, fake_tmux):
    recorded = RecordedStart(monkeypatch)

    options = recorded.start(tmp_path, "--control-terminals", tmux=Tmux(str(fake_tmux)))

    access = options["access"]
    assert access.enabled is False
    assert access.control is False
    assert access.token is None
    assert options["notice"] == CONTROL_WITHOUT_VIEW
    assert FakeServer.instances[0].ran


def test_the_screen_of_the_server_shows_the_control_notice(tmp_path, monkeypatch, fake_tmux):
    recorded = RecordedStart(monkeypatch)

    recorded.start(tmp_path, "--control-terminals", tmux=Tmux(str(fake_tmux)))

    assert CONTROL_WITHOUT_VIEW in recorded.first_screen()


def test_no_option_means_no_notice_and_no_control(tmp_path, monkeypatch, fake_tmux):
    recorded = RecordedStart(monkeypatch)

    options = recorded.start(tmp_path, tmux=Tmux(str(fake_tmux)))

    assert options["notice"] is None
    assert options["access"].control is False


def test_the_server_limit_of_a_message_grows_to_128_kib_only_with_the_control(make_project_dir):
    projects = (Project("api", make_project_dir("api").resolve()),)
    config = Config(projects=projects, port=9200, silence_seconds=300)
    app = create_app(config, Tracker(["api"], 300), write=lambda text: None)

    assert build_server_config(config, app).ws_max_size == 2048
    assert build_server_config(config, app, control=False).ws_max_size == 2048
    assert build_server_config(config, app, control=True).ws_max_size == 131072


def test_the_token_file_holds_the_token_while_the_server_runs_and_is_gone_after(
    tmp_path, monkeypatch, fake_tmux
):
    recorded = RecordedStart(monkeypatch)
    seen = {}

    def run_and_look(self):
        path = tmp_path / "agentboard.token"
        seen["text"] = path.read_text()
        seen["mode"] = path.stat().st_mode & 0o777
        self.ran = True

    monkeypatch.setattr(FakeServer, "run", run_and_look)

    options = recorded.start(tmp_path, "--view-terminals", tmux=Tmux(str(fake_tmux)))

    assert seen["text"] == options["access"].token + "\n"
    assert seen["mode"] == 0o600
    assert not (tmp_path / "agentboard.token").exists()


def test_the_token_file_is_removed_even_when_the_server_fails(tmp_path, monkeypatch, fake_tmux):
    recorded = RecordedStart(monkeypatch)

    def fail(self):
        raise RuntimeError("o servidor caiu")

    monkeypatch.setattr(FakeServer, "run", fail)

    try:
        recorded.start(tmp_path, "--view-terminals", tmux=Tmux(str(fake_tmux)))
    except RuntimeError:
        pass

    assert not (tmp_path / "agentboard.token").exists()


def test_without_the_view_option_no_token_file_is_written(tmp_path, monkeypatch, fake_tmux):
    recorded = RecordedStart(monkeypatch)

    recorded.start(tmp_path, tmux=Tmux(str(fake_tmux)))
    recorded.start(tmp_path, "--control-terminals", tmux=Tmux(str(fake_tmux)))

    assert not (tmp_path / "agentboard.token").exists()
