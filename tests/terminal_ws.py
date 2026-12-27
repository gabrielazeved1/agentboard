"""ajudantes de websocket dos testes do controle.

copiados de test_terminal_stream.py, que não pode ser editado: lá eles ficam como estão.
"""

import json
import signal

import pytest
from conftest import cookie_header

ORIGIN = "http://127.0.0.1:8765"
# o cliente de teste manda "testserver" como host nos websockets, e o filtro de host o recusaria
LOCAL_HEADERS = {"origin": ORIGIN, "host": "127.0.0.1"}
TIME_LIMIT_SECONDS = 10


# o cliente de teste espera sem limite: este alarme faz um teste travado falhar em vez de pendurar
@pytest.fixture(autouse=True)
def time_limit():
    def give_up(number, frame):
        raise TimeoutError("o teste passou de 10 s")

    previous = signal.signal(signal.SIGALRM, give_up)
    signal.alarm(TIME_LIMIT_SECONDS)
    yield
    signal.alarm(0)
    signal.signal(signal.SIGALRM, previous)


def open_message(**changes):
    return {
        "type": "open",
        "project": "api",
        "session": "api-dev",
        **changes,
    }


def connect(client):
    return client.websocket_connect(
        "/terminals/ws", headers={**LOCAL_HEADERS, **cookie_header(client)}
    )


# `mode="control"` entra como mais um campo da mensagem
def send_open(websocket, **changes):
    websocket.send_text(json.dumps(open_message(**changes)))


class Frames:
    def __init__(self, websocket):
        self.websocket = websocket
        self.texts = []
        self.data = b""
        self.closed_with = None

    def next(self):
        message = self.websocket.receive()
        if message["type"] == "websocket.close":
            self.closed_with = message.get("code", 1000)
        elif message.get("text") is not None:
            self.texts.append(json.loads(message["text"]))
        else:
            self.data += message["bytes"]
        return message

    def until(self, done):
        while self.closed_with is None and not done(self):
            self.next()
        return self


def read_ready_and_the_screen(websocket, finish=b"tamanho "):
    frames = Frames(websocket)
    return frames.until(lambda f: finish in f.data and f.data.endswith(b"\r\n"))
