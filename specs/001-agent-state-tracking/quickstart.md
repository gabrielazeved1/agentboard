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

Com o servidor rodando, em outro terminal, use os exemplos de `tests/fixtures/events/`. A função abaixo
troca o `cwd` e o `session_id` do exemplo e envia o evento (escreva o `PROJETO` com a pasta de um projeto
cadastrado):

```sh
PROJETO=~/projects/portfolio/cidadolandia
enviar() {  # uso: enviar <evento> <session_id> [cwd]
  sed -e "s#/caminho/do/projeto#${3:-$PROJETO}#" -e "s#sessao-a#$2#" "tests/fixtures/events/$1.json" |
    curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8765/events \
      -H 'Content-Type: application/json' --data @-
}

enviar user_prompt_submit a
```

| Passo | Esperado |
| --- | --- |
| `enviar user_prompt_submit a` | resposta `204`, projeto `trabalhando` em até 2 s |
| `enviar permission_request a` | projeto `esperando você` |
| `enviar stop a` | projeto `parado` |
| `enviar user_prompt_submit nova /tmp` (sessão nova, pasta não cadastrada) | resposta `204`, tela igual |
| `enviar user_prompt_submit a /tmp` (sessão `a` já conhecida, pasta fora dos projetos) | resposta `204`, o projeto de `a` fica `trabalhando` |
| enviar corpo sem `session_id` | resposta `422` com mensagem fixa |
| esperar o tempo limite depois de um `user_prompt_submit` | projeto `sem sinal` |
| enviar `Host` não local (`-H 'Host: exemplo.com'`) | resposta `400` |

Para ver "sem sinal" sem esperar 5 minutos, ponha `silence_seconds = 10` no arquivo.

## 5. Várias sessões e worktree

1. Rode `enviar user_prompt_submit a` e depois `enviar permission_request b`, as duas no mesmo projeto.
   Esperado: `esperando você`.
2. Rode `enviar stop b`. Esperado: `trabalhando`.
3. Crie uma worktree de um projeto cadastrado (`git worktree add ../teste-wt`) e rode
   `enviar user_prompt_submit c "$PWD/../teste-wt"`. Esperado: o evento conta no mesmo projeto, sem projeto novo.

## 6. Com o Claude Code de verdade

1. Ponha os hooks do [contrato](./contracts/events-endpoint.md) no seu `settings.json`, ou no
   `.claude/settings.local.json` do projeto, e abra uma sessão nova do Claude Code.
2. Abra o Claude Code numa pasta cadastrada e peça algo que precise de permissão.
   Esperado: `trabalhando` e depois `esperando você` enquanto o pedido está aberto.
3. **Pergunta ao usuário**: peça algo que faça o Claude oferecer opções. Esperado: `esperando você`
   (confirmado em [research.md](./research.md), item 11).
4. **Servidor desligado**: pare o servidor (Ctrl+C) e use o Claude Code normalmente por alguns
   minutos. Esperado: nenhum erro, nenhum aviso de hook falhou, nenhuma espera perceptível.
5. **Servidor travado**: suba o servidor de novo, ache o processo (`pgrep -f cidadolandia`), pare-o com
   `kill -STOP <pid>` e use o Claude Code por alguns minutos. Esperado: nenhum erro e nenhum evento atrasa
   o Claude Code por mais de cerca de 2 s. Depois `kill -CONT <pid>`.
6. **Sem vazamento**: nenhum texto de prompt ou comando aparece na tela do servidor nem em logs.
