# Cidadolândia

Tela que mostra o estado dos agentes de cada projeto, uma pasta por projeto, com visual limpo e profissional.
Pode mostrar os painéis do tmux dos projetos e, com o controle ligado, enviar texto e teclas a eles.

## Stack

Python 3.12 no servidor, com FastAPI e Uvicorn. Estado em memória, projetos num arquivo TOML.
O estado aparece no terminal e numa página no navegador (HTML, CSS, JavaScript e PNG, sem build nem
biblioteca), servida pelo próprio servidor. A página mostra uma pasta por projeto. Os painéis do tmux são
lidos e controlados pelo servidor, que chama o tmux sem shell.

A tela antiga era uma cidade em pixel art (um prédio por projeto), com desenhos em grades de texto em `art/`
convertidas em PNG. Esse código ainda existe até a nova tela substituí-lo; quando isso acontecer, remova
`art/`, o comando de arte e a regra de licença de imagens daqui.

## Comandos

- Instalar: `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`
- Rodar: `.venv/bin/python -m cidadolandia --config cidadolandia.toml` (copie `cidadolandia.example.toml`)
- Testar: `.venv/bin/pytest`
- Testar a tela: `node --test "tests/js/*.test.js"` (precisa do Node 22.7 ou mais novo)
- Ver a tela: `http://127.0.0.1:8765/` com o servidor rodando (a porta é a da configuração)
- Gerar a arte: `.venv/bin/python art/build.py` (com `--check` confere que os PNG batem com as grades, e com
  `--preview <pasta>` escreve cópias ampliadas para olhar)
- Lint e formato: `.venv/bin/ruff check . && .venv/bin/ruff format --check .`

## Regras do projeto

- Ver os painéis do tmux e controlá-los são opções separadas, e as duas vêm desligadas por padrão.
- Todo pedido de terminal leva token, e o servidor confere Host e Origin.
- O servidor só age em painéis que ele mesmo listou.
- Nenhum comando passa por shell: o tmux é chamado com lista de argumentos.
- Conteúdo de terminal nunca é gravado em disco nem em log.
- O servidor aceita conexões apenas da própria máquina (127.0.0.1).
- Não gravar código, comandos nem segredos vindos dos eventos.
- Falha na tela nunca pode atrapalhar o Claude Code.
- A constituição em `.specify/memory/constitution.md` prevalece sobre estas regras.
- Toda imagem de `src/cidadolandia/web/img` precisa de um registro em `images-licenses.toml` (origem, autor
  e licença `MIT` ou `CC0-1.0`). A arte é CC0.
- Código em inglês, textos da tela em português.
