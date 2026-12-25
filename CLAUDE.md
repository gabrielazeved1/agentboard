# Cidadolândia

Cidade em pixel art que mostra o estado dos agentes de cada projeto.

## Stack

Python 3.12 no servidor, com FastAPI e Uvicorn. Estado em memória, projetos num arquivo TOML.
Na tela gráfica, TypeScript e PixiJS (proposta, fica para outra feature). Por enquanto o estado
aparece só no terminal.

## Comandos

- Instalar: `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`
- Rodar: `.venv/bin/python -m cidadolandia --config cidadolandia.toml` (copie `cidadolandia.example.toml`)
- Testar: `.venv/bin/pytest`
- Lint e formato: `.venv/bin/ruff check . && .venv/bin/ruff format --check .`

## Regras do projeto

- A cidade só observa. Nunca executa comandos dos agentes.
- O servidor aceita conexões apenas da própria máquina (127.0.0.1).
- Não gravar código, comandos nem segredos vindos dos eventos.
- Falha na cidade nunca pode atrapalhar o Claude Code.
- Código em inglês, textos da tela em português.
