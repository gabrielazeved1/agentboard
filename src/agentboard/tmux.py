import asyncio
import contextlib
import logging
import os
import re
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

LIST_FORMAT = "#{session_name}\t#{window_width}\t#{window_height}\t#{pane_current_path}"
MINIMUM_VERSION = (3, 2)
VERSION_CACHE_SECONDS = 30
COMMAND_TIMEOUT_SECONDS = 2
MAX_DIMENSION = 500
MAX_STATUS_LINES = 5
HISTORY_LINES = 3000
MAX_HISTORY_CHARS = 400_000
KEPT_VARIABLES = ("PATH", "HOME", "LANG", "LC_ALL", "TMUX_TMPDIR")
NO_SERVER_MESSAGES = ("no server running", "error connecting")
VERSION_PATTERN = re.compile(r"^tmux\s+(?:next-)?(\d+)\.(\d+)")


@dataclass(frozen=True)
class TmuxSession:
    name: str
    columns: int
    rows: int
    path: Path


@dataclass(frozen=True)
class Listing:
    state: str
    sessions: list


# -u nos comandos de leitura: sem um idioma UTF-8 no ambiente o tmux troca os acentos do nome da
# sessão por "_" e o nome deixa de casar. o alvo do show-options é de painel, então "=nome:" (o ":"
# é obrigatório: sem ele o tmux responde "no such session") e continua pedindo o nome exato
# sem TMUX o cliente não acha que está dentro de outro tmux, e o terminal fixo deixa as cores certas
def clean_env():
    env = {name: os.environ[name] for name in KEPT_VARIABLES if name in os.environ}
    env["TERM"] = "xterm-256color"
    env["COLORTERM"] = "truecolor"
    return env


def version_is_supported(text):
    match = VERSION_PATTERN.match(text.strip())
    if match is None:
        return text.strip() == "tmux master"
    return (int(match.group(1)), int(match.group(2))) >= MINIMUM_VERSION


def parse_sessions(text):
    sessions = (parse_session_line(line) for line in text.splitlines())
    return [session for session in sessions if session is not None]


# o caminho é o último campo e pode ter tabulação, por isso a divisão para em 4 partes
def parse_session_line(line):
    parts = line.split("\t", 3)
    if len(parts) != 4:
        return None
    name, columns, rows, folder = parts
    columns, rows = parse_dimension(columns), parse_dimension(rows)
    if not name or columns is None or rows is None or not Path(folder).is_absolute():
        return None
    try:
        path = Path(folder).resolve()
    except (OSError, ValueError):
        return None
    return TmuxSession(name, columns, rows, path)


def parse_dimension(text):
    if not text.isascii() or not text.isdigit():
        return None
    value = int(text)
    return value if 0 < value <= MAX_DIMENSION else None


def parse_status_lines(text):
    value = text.strip()
    if value == "off":
        return 0
    if value.isascii() and value.isdigit() and 2 <= int(value) <= MAX_STATUS_LINES:
        return int(value)
    return 1


# espera um processo já morto terminar, mesmo se a tarefa for cancelada de novo enquanto isso (o
# anyio cancela a cada espera até a tarefa sair). sem isso, o processo fica sem ser esperado e o
# transporte dele só é recolhido com o laço já fechado. a espera é curta: o processo levou um kill
async def wait_for_the_end(process):
    ending = asyncio.ensure_future(process.wait())
    received = None
    while not ending.done():
        try:
            await asyncio.shield(ending)
        except asyncio.CancelledError as cancel:
            received = cancel
    # o mesmo cancelamento recebido: um novo, sem a mensagem do anyio, escaparia do escopo dele
    if received is not None:
        raise received


class Tmux:
    def __init__(self, executable, clock=time.monotonic, timeout=COMMAND_TIMEOUT_SECONDS):
        self.executable = executable
        self.clock = clock
        self.timeout = timeout
        self.cached_state = None
        self.cached_at = 0.0

    @classmethod
    def find(cls):
        return cls(shutil.which("tmux"))

    async def status(self):
        if self.executable is None:
            return "missing"
        now = self.clock()
        if self.cached_state is not None and now - self.cached_at < VERSION_CACHE_SECONDS:
            return self.cached_state
        state = await self.read_version_state()
        if state is not None:
            self.cached_state, self.cached_at = state, now
            return state
        return "missing"

    async def list_sessions(self):
        state = await self.status()
        if state != "ok":
            return Listing(state, [])
        try:
            code, output, error = await self.run("-u", "list-sessions", "-F", LIST_FORMAT)
        except TimeoutError:
            return Listing("no_server", [])
        except OSError:
            return Listing("missing", [])
        if code == 0:
            return Listing("ok", parse_sessions(output))
        if not (code == 1 and any(message in error for message in NO_SERVER_MESSAGES)):
            logger.error("tmux list-sessions failed with exit code %s", code)
        return Listing("no_server", [])

    async def status_lines(self, name):
        try:
            code, output, _ = await self.run(
                "-u", "show-options", "-v", "-A", "-t", f"={name}:", "status"
            )
        except (TimeoutError, OSError) as error:
            logger.error("tmux show-options failed with %s", type(error).__name__)
            return 1
        return parse_status_lines(output) if code == 0 else 1

    # só lê o que o painel já mostrou (linhas que quebraram juntas voltam inteiras, sem cor). nada é
    # guardado: o texto vai direto a quem pediu. None quando o tmux não responde
    async def read_history(self, name):
        try:
            code, output, _ = await self.run(
                "-u", "capture-pane", "-p", "-J", "-S", f"-{HISTORY_LINES}", "-t", f"={name}:"
            )
        except (TimeoutError, OSError) as error:
            logger.error("tmux capture-pane failed with %s", type(error).__name__)
            return None
        if code != 0:
            logger.error("tmux capture-pane failed with exit code %s", code)
            return None
        return output.rstrip()[-MAX_HISTORY_CHARS:]

    async def read_version_state(self):
        try:
            code, output, _ = await self.run("-V")
        except TimeoutError:
            logger.error("tmux -V timed out")
            return None
        except OSError:
            return "missing"
        return "ok" if code == 0 and version_is_supported(output) else "old"

    # só o tmux que o servidor mesmo achou, sempre por lista de argumentos e sem shell
    async def run(self, *arguments):
        process = await asyncio.create_subprocess_exec(
            self.executable,
            *arguments,
            env=clean_env(),
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            output, error = await asyncio.wait_for(process.communicate(), self.timeout)
        except TimeoutError:
            process.kill()
            await wait_for_the_end(process)
            raise
        except asyncio.CancelledError:
            # a tarefa que chamou foi cancelada: o processo que este método abriu não fica solto
            with contextlib.suppress(ProcessLookupError):
                process.kill()
            await wait_for_the_end(process)
            raise
        return process.returncode, output.decode(errors="replace"), error.decode(errors="replace")
