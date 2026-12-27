import asyncio
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import pytest

from cidadolandia.keyboard import send_literal, split_in_pieces
from cidadolandia.tmux import Tmux
from cidadolandia.viewer import open_viewer

pytestmark = pytest.mark.skipif(shutil.which("tmux") is None, reason="tmux não está instalado")

ACCENTED = "ação 1"


# o falso não pega o que só o tmux de verdade responde: este roda num servidor isolado, que o
# próprio teste cria e derruba, e nunca toca nas sessões de quem o roda
@pytest.fixture
def real_server(monkeypatch):
    socket_folder = tempfile.mkdtemp(prefix="t")
    project = Path(socket_folder) / "pasta"
    project.mkdir()
    monkeypatch.setenv("TMUX_TMPDIR", socket_folder)
    monkeypatch.delenv("TMUX", raising=False)
    # sem idioma UTF-8 o tmux troca os acentos por "_": é o caso que o -u cobre
    monkeypatch.delenv("LANG", raising=False)
    monkeypatch.delenv("LC_ALL", raising=False)

    def tmux(*arguments):
        subprocess.run(["tmux", "-u", *arguments], check=True, capture_output=True)

    tmux("new-session", "-d", "-s", ACCENTED, "-x", "120", "-y", "30", "-c", str(project))
    tmux("new-session", "-d", "-s", "api-dev", "-x", "100", "-y", "25", "-c", str(project))
    tmux("set-option", "-t", "api-dev:", "status", "off")
    yield project.resolve()
    subprocess.run(["tmux", "kill-server"], capture_output=True)
    shutil.rmtree(socket_folder, ignore_errors=True)


def list_until_the_panes_are_in_their_folder(wanted, seconds=5):
    # logo depois do new-session o filho do tmux pode ainda não ter entrado na pasta pedida,
    # e o tmux informa a do servidor. num runner lento isso dura o bastante para ser visto
    deadline = time.monotonic() + seconds
    while True:
        listing = asyncio.run(Tmux.find().list_sessions())
        found = {s.name: (s.columns, s.rows, s.path) for s in listing.sessions}
        if found == wanted or time.monotonic() > deadline:
            return listing, found
        time.sleep(0.1)


def test_the_real_tmux_lists_the_sessions_with_exact_names_and_sizes(real_server):
    wanted = {ACCENTED: (120, 30, real_server), "api-dev": (100, 25, real_server)}

    listing, found = list_until_the_panes_are_in_their_folder(wanted)

    assert listing.state == "ok"
    assert found == wanted


def test_the_real_tmux_answers_the_status_lines_of_the_exact_session(real_server):
    tmux = Tmux.find()

    assert asyncio.run(tmux.status_lines("api-dev")) == 0
    assert asyncio.run(tmux.status_lines(ACCENTED)) == 1


def test_the_real_tmux_does_not_match_a_name_by_prefix(real_server):
    # "api" é prefixo de "api-dev": o alvo exato não pode casar. cai no valor padrão, 1
    assert asyncio.run(Tmux.find().status_lines("api")) == 1


def test_the_real_tmux_is_new_enough():
    assert asyncio.run(Tmux.find().status()) == "ok"


# --- o envio de teclas (feature 006) com o tmux de verdade ---


def real_tmux(*arguments):
    return subprocess.run(
        ["tmux", "-u", *arguments], check=True, capture_output=True, text=True
    ).stdout


def wait_for(condition, seconds=3):
    deadline = time.monotonic() + seconds
    while not condition() and time.monotonic() < deadline:
        time.sleep(0.05)
    return condition()


# o painel guarda num arquivo os bytes que recebe, sem o terminal interpretar nada (nem Ctrl+C).
# o arquivo `ready` diz que o modo cru já vale, para nenhuma tecla chegar antes dele
def start_raw_session(folder, name):
    out, ready = folder / f"{name}.out", folder / f"{name}.ready"
    command = f"stty raw -echo; : > '{ready}'; exec cat > '{out}'"
    real_tmux("new-session", "-d", "-s", name, "-x", "90", "-y", "20", "sh", "-c", command)
    assert wait_for(ready.exists), "o painel não entrou no modo cru"
    return out


def send(name, text):
    return asyncio.run(send_literal(Tmux.find(), name, text))


def received(out, expected):
    wait_for(lambda: out.exists() and out.read_bytes() == expected)
    return out.read_bytes()


@pytest.mark.parametrize(
    "text",
    [
        "-n Enter C-c kill-session $(x) `y` ;&|>\"'",
        "ação ñ 🙂",
        "\x1b[A\x1b[B\x1b[C\x1b[D\x1b[Z",
        "linha 1\rlinha 2\n",
    ],
)
def test_the_real_tmux_delivers_the_text_byte_for_byte(real_server, text):
    out = start_raw_session(real_server, "cru")

    assert send("cru", text) is True
    assert received(out, text.encode()) == text.encode()


def test_ctrl_b_d_is_two_bytes_and_never_detaches_or_ends_anything(real_server):
    out = start_raw_session(real_server, "cru")

    assert send("cru", "\x02d") is True

    assert received(out, b"\x02d") == b"\x02d"
    names = real_tmux("list-sessions", "-F", "#{session_name}").split()
    assert "cru" in names


def test_ctrl_c_interrupts_what_runs_in_a_shell(real_server):
    real_tmux("new-session", "-d", "-s", "shell", "-x", "90", "-y", "20", "sh")

    assert send("shell", "sleep 100\r") is True
    time.sleep(0.3)
    assert send("shell", "\x03") is True
    assert send("shell", "echo VOLTOU-$((40+2))\r") is True

    assert wait_for(lambda: "VOLTOU-42" in real_tmux("capture-pane", "-p", "-t", "=shell:"))


def test_typing_changes_neither_the_size_nor_the_active_window_or_pane(real_server):
    start_raw_session(real_server, "cru")
    shape = "#{window_width}x#{window_height} #{window_index} #{pane_index}"
    before = real_tmux("display-message", "-p", "-t", "=cru:", shape)

    assert send("cru", "abc\r\x1b[A") is True

    assert real_tmux("display-message", "-p", "-t", "=cru:", shape) == before


def test_a_long_text_in_pieces_arrives_whole(real_server):
    out = start_raw_session(real_server, "cru")
    text = "a" * 20_000 + "ç🙂" * 3000

    pieces = split_in_pieces(text)
    assert len(pieces) >= 3
    assert all(send("cru", piece) for piece in pieces)

    assert received(out, text.encode()) == text.encode()


def test_a_session_that_does_not_exist_is_false(real_server):
    assert send("nao-existe", "oi") is False


# a visualização deixa um cliente `attach -r` ligado à sessão enquanto se digita. sem `-c` o
# tmux 3.8 escolhe esse cliente como alvo do send-keys e recusa com "client is read-only"
def test_typing_works_while_the_read_only_viewer_is_attached(real_server):
    out = start_raw_session(real_server, "cru")

    async def type_while_viewing():
        tmux = Tmux.find()
        async with open_viewer(tmux.executable, "cru", 90, 21):
            await asyncio.sleep(0.3)
            clients = await tmux.run("list-clients", "-F", "#{client_flags}")
            assert "read-only" in clients[1]
            return await send_literal(tmux, "cru", "visto e digitado")

    assert asyncio.run(type_while_viewing()) is True
    assert received(out, b"visto e digitado") == b"visto e digitado"
