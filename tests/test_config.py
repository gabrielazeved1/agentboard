import pytest

from cidadolandia.config import ConfigError, Project, load_config


def write_config(tmp_path, text):
    path = tmp_path / "cidadolandia.toml"
    path.write_text(text)
    return path


def project_block(name, path):
    return f'[[project]]\nname = "{name}"\npath = "{path}"\n'


def test_loads_projects_with_default_port_and_silence(tmp_path, make_project_dir):
    api = make_project_dir("api")
    site = make_project_dir("site")
    text = project_block("api", api) + project_block("site", site)

    config = load_config(write_config(tmp_path, text))

    assert config.projects == (
        Project("api", api.resolve()),
        Project("site", site.resolve()),
    )
    assert config.port == 8765
    assert config.silence_seconds == 300


def test_reads_port_and_silence_seconds(tmp_path, make_project_dir):
    api = make_project_dir("api")
    text = "[server]\nport = 9000\n[tracking]\nsilence_seconds = 12\n" + project_block("api", api)

    config = load_config(write_config(tmp_path, text))

    assert config.port == 9000
    assert config.silence_seconds == 12


def test_expands_tilde_in_project_path(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "meu-projeto").mkdir()

    config = load_config(write_config(tmp_path, project_block("meu", "~/meu-projeto")))

    assert config.projects[0].path == (tmp_path / "meu-projeto").resolve()


def test_rejects_missing_file(tmp_path):
    with pytest.raises(ConfigError, match="não encontrado"):
        load_config(tmp_path / "nao-existe.toml")


def test_rejects_invalid_toml(tmp_path):
    with pytest.raises(ConfigError, match="TOML válido"):
        load_config(write_config(tmp_path, "isto não é = = toml"))


def test_rejects_config_without_projects(tmp_path):
    with pytest.raises(ConfigError, match="nenhum projeto"):
        load_config(write_config(tmp_path, "[server]\nport = 9000\n"))


def test_rejects_project_without_name(tmp_path, make_project_dir):
    api = make_project_dir("api")
    text = f'[[project]]\npath = "{api}"\n'

    with pytest.raises(ConfigError, match="projeto 1.*name"):
        load_config(write_config(tmp_path, text))


def test_rejects_project_with_empty_name(tmp_path, make_project_dir):
    api = make_project_dir("api")

    with pytest.raises(ConfigError, match="projeto 1.*name.*vazio"):
        load_config(write_config(tmp_path, project_block("  ", api)))


def test_rejects_project_without_path(tmp_path):
    text = '[[project]]\nname = "api"\n'

    with pytest.raises(ConfigError, match="projeto 1.*path"):
        load_config(write_config(tmp_path, text))


def test_rejects_duplicate_name(tmp_path, make_project_dir):
    text = project_block("api", make_project_dir("a")) + project_block("api", make_project_dir("b"))

    with pytest.raises(ConfigError, match="repetido.*api"):
        load_config(write_config(tmp_path, text))


def test_rejects_duplicate_path(tmp_path, make_project_dir):
    pasta = make_project_dir("api")
    text = project_block("um", pasta) + project_block("dois", pasta)

    with pytest.raises(ConfigError, match="repetida"):
        load_config(write_config(tmp_path, text))


def test_rejects_duplicate_path_that_differs_only_by_trailing_slash(tmp_path, make_project_dir):
    pasta = make_project_dir("api")
    text = project_block("um", pasta) + project_block("dois", f"{pasta}/")

    with pytest.raises(ConfigError, match="repetida"):
        load_config(write_config(tmp_path, text))


def test_rejects_duplicate_path_that_differs_only_by_tilde(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "api").mkdir()
    text = project_block("um", "~/api") + project_block("dois", tmp_path / "api")

    with pytest.raises(ConfigError, match="repetida"):
        load_config(write_config(tmp_path, text))


def test_rejects_path_that_does_not_exist(tmp_path):
    text = project_block("api", tmp_path / "nao-existe")

    with pytest.raises(ConfigError, match="não existe.*nao-existe"):
        load_config(write_config(tmp_path, text))


def test_rejects_path_that_is_a_file(tmp_path):
    arquivo = tmp_path / "arquivo.txt"
    arquivo.write_text("x")

    with pytest.raises(ConfigError, match="não existe"):
        load_config(write_config(tmp_path, project_block("api", arquivo)))


@pytest.mark.parametrize("port", [0, 65536, -1])
def test_rejects_port_out_of_range(tmp_path, make_project_dir, port):
    text = f"[server]\nport = {port}\n" + project_block("api", make_project_dir("api"))

    with pytest.raises(ConfigError, match=f"port.*1 e 65535.*{port}"):
        load_config(write_config(tmp_path, text))


@pytest.mark.parametrize("silence", [0, -5])
def test_rejects_silence_seconds_not_positive(tmp_path, make_project_dir, silence):
    api = make_project_dir("api")
    text = f"[tracking]\nsilence_seconds = {silence}\n" + project_block("api", api)

    with pytest.raises(ConfigError, match=f"silence_seconds.*maior que 0.*{silence}"):
        load_config(write_config(tmp_path, text))


def test_rejects_host_because_address_is_fixed(tmp_path, make_project_dir):
    text = '[server]\nhost = "0.0.0.0"\n' + project_block("api", make_project_dir("api"))

    with pytest.raises(ConfigError, match="host.*127.0.0.1"):
        load_config(write_config(tmp_path, text))


def test_error_message_does_not_print_file_content(tmp_path):
    text = 'segredo = "MARCADOR-NAO-GRAVAR"\n[[project]]\nname = "api"\n'

    with pytest.raises(ConfigError) as erro:
        load_config(write_config(tmp_path, text))

    assert "MARCADOR-NAO-GRAVAR" not in str(erro.value)


@pytest.mark.parametrize(
    "projects_toml",
    [
        '[project]\nname = "api"\npath = "/tmp"\n',
        "project = 5\n",
        "project = [1]\n",
        'project = ["api"]\n',
    ],
    ids=["tabela", "numero", "lista de numeros", "lista de textos"],
)
def test_rejects_projects_that_are_not_a_list_of_tables(tmp_path, projects_toml):
    with pytest.raises(ConfigError, match=r"\[\[project\]\]"):
        load_config(write_config(tmp_path, projects_toml))


@pytest.mark.parametrize("silence", ["nan", "inf", "-inf"])
def test_rejects_silence_seconds_that_is_not_a_finite_number(tmp_path, make_project_dir, silence):
    api = make_project_dir("api")
    text = f"[tracking]\nsilence_seconds = {silence}\n" + project_block("api", api)

    with pytest.raises(ConfigError, match=f"silence_seconds.*maior que 0.*{silence}"):
        load_config(write_config(tmp_path, text))


@pytest.mark.parametrize("silence", ["true", '"cinco"'])
def test_rejects_silence_seconds_that_is_not_a_number(tmp_path, make_project_dir, silence):
    api = make_project_dir("api")
    text = f"[tracking]\nsilence_seconds = {silence}\n" + project_block("api", api)

    with pytest.raises(ConfigError, match="silence_seconds"):
        load_config(write_config(tmp_path, text))


@pytest.mark.parametrize("port", ["true", '"8765"', "80.5"])
def test_rejects_port_that_is_not_an_integer(tmp_path, make_project_dir, port):
    api = make_project_dir("api")
    text = f"[server]\nport = {port}\n" + project_block("api", api)

    with pytest.raises(ConfigError, match="port"):
        load_config(write_config(tmp_path, text))


@pytest.mark.parametrize("field", ["name", "path"])
def test_rejects_project_field_that_is_not_text(tmp_path, field):
    other = 'path = "/tmp"' if field == "name" else 'name = "api"'
    text = f"[[project]]\n{field} = 5\n{other}\n"

    with pytest.raises(ConfigError, match=f"projeto 1.*{field}"):
        load_config(write_config(tmp_path, text))
