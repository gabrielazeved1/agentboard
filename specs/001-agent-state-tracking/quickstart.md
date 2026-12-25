# Quickstart: validar a feature

Guia para provar que a feature funciona de ponta a ponta. Os formatos estão em
[contracts/](./contracts/) e as regras de estado em [data-model.md](./data-model.md).

## Pré-requisitos

- Python 3.12 ou mais novo.
- Dependências aprovadas (ver [research.md](./research.md), item 10).

## 1. Instalar

```sh
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## 2. Testes, lint e formato

```sh
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/ruff format --check .
```

Esperado: tudo passa, sem avisos.

## 3. Configurar e subir o servidor

1. Copie `cidadolandia.example.toml` para `cidadolandia.toml` e ponha pelo menos um projeto seu.
2. Suba:

```sh
.venv/bin/python -m cidadolandia --config cidadolandia.toml
```

Esperado: uma tabela com os projetos cadastrados, todos `parado`, redesenhada a cada segundo.

## 4. Enviar eventos de exemplo (sem o Claude Code)

Com o servidor rodando, em outro terminal, use os exemplos de `tests/fixtures/events/`. Troque o
`cwd` do exemplo pela pasta de um projeto cadastrado.

```sh
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8765/events \
  -H 'Content-Type: application/json' --data @tests/fixtures/events/user_prompt_submit.json
```

| Passo | Esperado |
| --- | --- |
| enviar `user_prompt_submit` | resposta `204`, projeto `trabalhando` em até 2 s |
| enviar `permission_request` | projeto `esperando você` |
| enviar `stop` | projeto `parado` |
| enviar evento com `cwd` não cadastrado | resposta `204`, tela igual |
| enviar corpo sem `session_id` | resposta `422` com mensagem fixa |
| esperar o tempo limite depois de um `user_prompt_submit` | projeto `sem sinal` |
| enviar `Host` não local (`-H 'Host: exemplo.com'`) | resposta `400` |

Para ver "sem sinal" sem esperar 5 minutos, ponha `silence_seconds = 10` no arquivo.

## 5. Várias sessões e worktree

1. Envie `user_prompt_submit` com `session_id` "a" e depois `permission_request` com `session_id` "b",
   as duas com o `cwd` do mesmo projeto. Esperado: `esperando você`.
2. Envie `stop` para "b". Esperado: `trabalhando`.
3. Crie uma worktree de um projeto cadastrado (`git worktree add ../teste-wt`) e envie um evento com
   `cwd` dela. Esperado: o evento conta no mesmo projeto, sem projeto novo.

## 6. Com o Claude Code de verdade

1. Ponha os hooks do [contrato](./contracts/events-endpoint.md) no seu `settings.json`.
2. Abra o Claude Code numa pasta cadastrada e peça algo que precise de permissão.
   Esperado: `trabalhando` e depois `esperando você` enquanto o pedido está aberto.
3. **Conferir os dois pontos em aberto** ([research.md](./research.md), item 11): se o hook `http`
   aceita a URL `http://127.0.0.1`, e se a pergunta que o Claude faz a você aparece como
   `esperando você`.
4. **Servidor desligado**: pare o servidor (Ctrl+C) e use o Claude Code normalmente por alguns
   minutos. Esperado: nenhum erro, nenhuma espera perceptível.
5. **Sem vazamento**: nenhum texto de prompt ou comando aparece na tela do servidor nem em logs.
