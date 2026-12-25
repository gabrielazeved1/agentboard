import math
import tomllib
from dataclasses import dataclass
from pathlib import Path

DEFAULT_PORT = 8765
DEFAULT_SILENCE_SECONDS = 300


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Project:
    name: str
    path: Path


@dataclass(frozen=True)
class Config:
    projects: tuple[Project, ...]
    port: int
    silence_seconds: float


def load_config(path):
    raw = read_toml(Path(path))
    server = read_section(raw, "server")
    tracking = read_section(raw, "tracking")
    if "host" in server:
        raise ConfigError("host não é configurável: o servidor só aceita conexões em 127.0.0.1")
    return Config(
        projects=parse_projects(raw.get("project", [])),
        port=parse_port(server.get("port", DEFAULT_PORT)),
        silence_seconds=parse_silence_seconds(
            tracking.get("silence_seconds", DEFAULT_SILENCE_SECONDS)
        ),
    )


def read_toml(path):
    try:
        with path.open("rb") as file:
            return tomllib.load(file)
    except FileNotFoundError:
        raise ConfigError(f"arquivo de configuração não encontrado: {path}") from None
    except tomllib.TOMLDecodeError as error:
        raise ConfigError("o arquivo de configuração não é um TOML válido") from error
    except OSError as error:
        raise ConfigError(
            f"não foi possível ler o arquivo de configuração {path}: {error.strerror}"
        ) from error


def read_section(raw, name):
    section = raw.get(name, {})
    if not isinstance(section, dict):
        raise ConfigError(f"a seção [{name}] do arquivo de configuração está no formato errado")
    return section


def parse_port(value):
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 65535:
        raise ConfigError(f"port deve ser um número inteiro entre 1 e 65535, recebi {value!r}")
    return value


def parse_silence_seconds(value):
    is_number = isinstance(value, int | float) and not isinstance(value, bool)
    if not is_number or not math.isfinite(value) or value <= 0:
        raise ConfigError(f"silence_seconds deve ser um número maior que 0, recebi {value!r}")
    return value


def parse_projects(entries):
    if not entries:
        raise ConfigError("nenhum projeto cadastrado: adicione ao menos um [[project]]")
    if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries):
        raise ConfigError("os projetos devem ser escritos como [[project]], um bloco por projeto")
    projects = [parse_project(number, entry) for number, entry in enumerate(entries, start=1)]
    reject_repeated(projects)
    return tuple(projects)


def parse_project(number, entry):
    name = read_text_field(number, entry, "name")
    path = Path(read_text_field(number, entry, "path")).expanduser().resolve()
    if not path.is_dir():
        raise ConfigError(f"a pasta do projeto {name} não existe: {path}")
    return Project(name=name, path=path)


def read_text_field(number, entry, field):
    if field not in entry:
        raise ConfigError(f"projeto {number}: falta o campo {field}")
    value = entry[field]
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"projeto {number}: {field} deve ser um texto não vazio")
    return value.strip()


def reject_repeated(projects):
    seen_names = set()
    seen_paths = set()
    for project in projects:
        if project.name in seen_names:
            raise ConfigError(f"nome de projeto repetido: {project.name}")
        if project.path in seen_paths:
            raise ConfigError(f"pasta de projeto repetida: {project.path}")
        seen_names.add(project.name)
        seen_paths.add(project.path)
