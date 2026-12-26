# Cidadolândia

Cidade em pixel art que mostra o estado dos agentes de cada projeto.

## Stack

Python 3.12 no servidor, com FastAPI e Uvicorn. Estado em memória, projetos num arquivo TOML.
O estado aparece no terminal e numa página simples no navegador (HTML, CSS e JavaScript sem build),
servida pelo próprio servidor. Na tela gráfica em pixel art, TypeScript e PixiJS (proposta, fica para
outra feature).

## Comandos

- Instalar: `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`
- Rodar: `.venv/bin/python -m cidadolandia --config cidadolandia.toml` (copie `cidadolandia.example.toml`)
- Testar: `.venv/bin/pytest`
- Testar a tela: `node --test "tests/js/*.test.js"` (precisa do Node 22.7 ou mais novo)
- Ver a tela: `http://127.0.0.1:8765/` com o servidor rodando (a porta é a da configuração)
- Lint e formato: `.venv/bin/ruff check . && .venv/bin/ruff format --check .`

## Regras do projeto

- A cidade só observa. Nunca executa comandos dos agentes.
- O servidor aceita conexões apenas da própria máquina (127.0.0.1).
- Não gravar código, comandos nem segredos vindos dos eventos.
- Falha na cidade nunca pode atrapalhar o Claude Code.
- Código em inglês, textos da tela em português.
