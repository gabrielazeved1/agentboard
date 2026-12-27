import os
import threading
import time
from pathlib import Path

TOKEN_FILE_NAME = "agentboard.token"
ROTATION_SECONDS = 28_800
CHECK_SECONDS = 60


def token_path_next_to(config_path):
    return Path(config_path).resolve().parent / TOKEN_FILE_NAME


# o token em arquivo, só para o dono ler. o arquivo está no .gitignore e nunca vai ao git. é trocado
# a cada início e a cada 8 horas, e some quando o servidor para. o relógio de subida para quando
# a máquina dorme e o da parede pode ser mudado: o que andar mais decide (como nos acessos)
class TokenFile:
    def __init__(self, path, access, clock=time.monotonic, wall_clock=time.time):
        self.path = Path(path)
        self.access = access
        self.clock = clock
        self.wall_clock = wall_clock
        self._published_monotonic = clock()
        self._published_wall = wall_clock()

    def publish(self):
        # 0600 desde a criação: o token nunca fica legível por outros usuários, nem por um instante
        descriptor = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "w") as file:
            os.fchmod(file.fileno(), 0o600)
            file.write(f"{self.access.token}\n")
        self._published_monotonic = self.clock()
        self._published_wall = self.wall_clock()

    def is_due(self):
        elapsed = max(
            self.clock() - self._published_monotonic, self.wall_clock() - self._published_wall
        )
        return elapsed >= ROTATION_SECONDS

    def rotate_if_due(self):
        if self.is_due():
            self.access.rotate_token()
            self.publish()
            return True
        return False

    def remove(self):
        self.path.unlink(missing_ok=True)

    # roda numa thread à parte enquanto o servidor roda: `stop` encerra a espera
    def keep_fresh(self, stop: threading.Event, check_seconds=CHECK_SECONDS):
        while not stop.wait(check_seconds):
            self.rotate_if_due()
