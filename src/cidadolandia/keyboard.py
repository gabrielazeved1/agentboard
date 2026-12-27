import asyncio
import json
import logging
import time

logger = logging.getLogger(__name__)

# 20.000 caracteres colados mais as marcas de colagem protegida que o terminal acrescenta
MAX_MESSAGE_CHARS = 20_100
# o tmux recusa um comando com mais de uns 16 mil bytes: cada envio leva no máximo isto
PIECE_BYTES = 8_000
MAX_PENDING_CHARS = 200_000
VALIDATION_SECONDS = 1

INPUT_FIELDS = {"type", "data"}


# devolve o texto da mensagem `input` do navegador, ou nada se ela não tem a forma esperada
def parse_input_message(text):
    if not isinstance(text, str):
        return None
    try:
        fields = json.loads(text)
    except (ValueError, RecursionError):
        return None
    if not isinstance(fields, dict) or set(fields) != INPUT_FIELDS or fields["type"] != "input":
        return None
    data = fields["data"]
    if not isinstance(data, str) or not data or len(data) > MAX_MESSAGE_CHARS or "\x00" in data:
        return None
    try:
        data.encode()
    except UnicodeEncodeError:
        return None
    return data


# cada pedaço cabe no limite em bytes e termina entre dois caracteres, nunca no meio de um
def split_in_pieces(text, limit=PIECE_BYTES):
    pieces, piece, piece_bytes = [], [], 0
    for character in text:
        size = len(character.encode())
        if piece_bytes + size > limit:
            pieces.append("".join(piece))
            piece, piece_bytes = [], 0
        piece.append(character)
        piece_bytes += size
    if piece:
        pieces.append("".join(piece))
    return pieces


class PendingFull(Exception):
    pass


# entrega o texto como está: `-l` não deixa o tmux ler nome de tecla nem comando, e `--` impede que
# um texto começado por hífen seja lido como opção. `-c ""` não nomeia cliente nenhum: sem ele o
# tmux toma como alvo o cliente `attach -r` da visualização e recusa ("client is read-only").
# o texto e o erro do tmux nunca vão ao registro
async def send_literal(tmux, session_name, text):
    target = f"={session_name}:"
    try:
        code, _, _ = await tmux.run("-u", "send-keys", "-c", "", "-t", target, "-l", "--", text)
    except (TimeoutError, OSError) as error:
        logger.error("tmux send-keys failed with %s", type(error).__name__)
        return False
    if code != 0:
        logger.error("tmux send-keys failed with exit code %s", code)
        return False
    return True


# a fila de uma conexão com controle. entrega em ordem, um lote por vez, e o que falha é perdido:
# nada é reenviado. quando a conexão fecha a tarefa é cancelada e o que sobrou não sai
class KeyDelivery:
    def __init__(self, tmux, session_name, still_listed, on_failure, clock=time.monotonic):
        self.tmux = tmux
        self.session_name = session_name
        self.still_listed = still_listed
        self.on_failure = on_failure
        self.clock = clock
        self.waiting = []
        # o lote que está sendo entregue ainda conta: a fila não cresce enquanto o tmux demora
        self.pending_chars = 0
        self.checked_at = None
        self.has_text = asyncio.Event()

    def put(self, text):
        if self.pending_chars + len(text) > MAX_PENDING_CHARS:
            raise PendingFull
        self.waiting.append(text)
        self.pending_chars += len(text)
        self.has_text.set()

    async def run(self):
        while True:
            await self.has_text.wait()
            self.has_text.clear()
            batch = "".join(self.waiting)
            self.waiting.clear()
            try:
                delivered = await self.deliver(batch)
            finally:
                self.pending_chars -= len(batch)
            if not delivered:
                await self.on_failure()

    async def deliver(self, batch):
        if not await self.session_is_still_listed():
            return False
        for piece in split_in_pieces(batch):
            if not await send_literal(self.tmux, self.session_name, piece):
                return False
        return True

    # só confere de novo se a última conferência certa tem um segundo ou mais.
    # uma conferência errada não é guardada
    async def session_is_still_listed(self):
        now = self.clock()
        if self.checked_at is not None and now - self.checked_at < VALIDATION_SECONDS:
            return True
        if not await self.still_listed():
            return False
        self.checked_at = now
        return True
