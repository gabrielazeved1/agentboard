import hashlib
import math
import secrets
import time
from dataclasses import dataclass, field

LOGIN_SECONDS = 28_800
MAX_LOGINS = 32
MAX_WRONG = 5
WRONG_WINDOW_SECONDS = 60
LOCK_SECONDS = 60


@dataclass(frozen=True)
class Opened:
    value: str = field(repr=False)
    expires_in: int
    # as conexões do acesso que este substituiu, para quem chamou fechá-las
    ended: tuple = field(default=(), repr=False)


@dataclass(frozen=True)
class WrongToken:
    pass


@dataclass(frozen=True)
class Locked:
    retry_after: int


@dataclass(frozen=True)
class Full:
    pass


def fingerprint_of(value):
    return hashlib.sha256(value.encode()).hexdigest()


# um acesso aberto com o token. só a impressão do cookie é guardada, e fica fora do repr
@dataclass(eq=False)
class Login:
    fingerprint: str = field(repr=False)
    opened_monotonic: float
    opened_wall: float
    connections: set = field(default_factory=set, repr=False)

    # o relógio de subida para quando a máquina dorme, e o da parede pode ser mudado: o que andar
    # mais decide
    def elapsed(self, now_monotonic, now_wall):
        return max(now_monotonic - self.opened_monotonic, now_wall - self.opened_wall)

    def expired(self, now_monotonic, now_wall):
        return self.elapsed(now_monotonic, now_wall) >= LOGIN_SECONDS

    def expires_in(self, now_monotonic, now_wall):
        return max(0, math.floor(LOGIN_SECONDS - self.elapsed(now_monotonic, now_wall)))


# os acessos vivem só na memória deste processo: reiniciar o servidor encerra todos
class Logins:
    def __init__(self, clock=time.monotonic, wall_clock=time.time):
        self.clock = clock
        self.wall_clock = wall_clock
        self._by_fingerprint = {}
        self._wrong = []
        self._locked_until = None

    def __repr__(self):
        return f"Logins(open={len(self._by_fingerprint)})"

    # a trava usa só o relógio de subida: mudar a hora da máquina não a encurta
    def open(self, candidate, token, replacing=None):
        now = self.clock()
        if self._locked_until is not None and now < self._locked_until:
            return Locked(retry_after=math.ceil(self._locked_until - now))
        self._locked_until = None
        if not secrets.compare_digest(candidate.strip().encode(), token.encode()):
            return self._count_wrong(now)
        self._drop_expired()
        replaced = self._lookup(replacing)
        if len(self._by_fingerprint) - (replaced is not None) >= MAX_LOGINS:
            return Full()
        ended = ()
        if replaced is not None:
            del self._by_fingerprint[replaced.fingerprint]
            ended = tuple(replaced.connections)
        value = secrets.token_urlsafe(32)
        login = Login(fingerprint_of(value), now, self.wall_clock())
        self._by_fingerprint[login.fingerprint] = login
        return Opened(value=value, expires_in=LOGIN_SECONDS, ended=ended)

    def _count_wrong(self, now):
        self._wrong = [moment for moment in self._wrong if now - moment < WRONG_WINDOW_SECONDS]
        self._wrong.append(now)
        if len(self._wrong) < MAX_WRONG:
            return WrongToken()
        self._wrong = []
        self._locked_until = now + LOCK_SECONDS
        return Locked(retry_after=LOCK_SECONDS)

    def _lookup(self, value):
        if not isinstance(value, str) or not value:
            return None
        login = self._by_fingerprint.get(fingerprint_of(value))
        if login is None or self.has_expired(login):
            return None
        return login

    def _drop_expired(self):
        for login in list(self._by_fingerprint.values()):
            self.has_expired(login)

    def find(self, value):
        return self._lookup(value)

    # o vencido sai do registro na hora: nem um relógio que volte o traz de volta
    def has_expired(self, login):
        if not login.expired(self.clock(), self.wall_clock()):
            return False
        if self._by_fingerprint.get(login.fingerprint) is login:
            del self._by_fingerprint[login.fingerprint]
        return True

    def expires_in(self, login):
        return login.expires_in(self.clock(), self.wall_clock())

    def close(self, value):
        login = self._lookup(value)
        if login is None:
            return []
        del self._by_fingerprint[login.fingerprint]
        return list(login.connections)

    def attach(self, login, connection):
        login.connections.add(connection)

    def detach(self, login, connection):
        login.connections.discard(connection)
