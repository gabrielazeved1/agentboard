import asyncio
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import pytest

from cidadolandia.tmux import Tmux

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
