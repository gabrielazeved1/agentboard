# Cidadolândia

Cidade em pixel art que mostra o estado dos agentes de cada projeto.

## Stack

Python 3.12 no servidor, com FastAPI e Uvicorn. Estado em memória, projetos num arquivo TOML.
O estado aparece no terminal e numa página no navegador (HTML, CSS, JavaScript e PNG, sem build nem
biblioteca), servida pelo próprio servidor. A página é uma cidade em pixel art: cada projeto é um prédio, e os
desenhos são grades de texto em `art/` convertidas em PNG.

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

- A cidade só observa. Nunca executa comandos dos agentes.
- O servidor aceita conexões apenas da própria máquina (127.0.0.1).
- Não gravar código, comandos nem segredos vindos dos eventos.
- Falha na cidade nunca pode atrapalhar o Claude Code.
- Toda imagem de `src/cidadolandia/web/img` precisa de um registro em `images-licenses.toml` (origem, autor
  e licença `MIT` ou `CC0-1.0`). A arte é CC0.
- Código em inglês, textos da tela em português.
