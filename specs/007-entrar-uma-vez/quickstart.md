# Quickstart: conferir a feature 007

## Pré-requisitos

O projeto instalado (`python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`), Node 22.7 ou mais novo, tmux 3.2 ou mais novo para as
conferências com terminal, e um navegador atual.

## 1. Testes automáticos

```sh
.venv/bin/pytest
node --test "tests/js/*.test.js"
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

Os que tratam da 007: `tests/test_logins.py` (registro, prazos com relógios falsos, travas), `tests/test_terminal_login.py` (rotas, cookie,
origem, fechamento das conexões), `tests/test_terminal_uvicorn.py` (cookie no aperto de mão do WebSocket com o Uvicorn de verdade),
`tests/test_terminal_privacy.py` (marcador do token e do cookie) e `tests/js/access.test.js`.

## 2. Pelo terminal, sem navegador

Suba o servidor com a visualização (troque a porta, se quiser):

```sh
.venv/bin/python -m agentboard --config agentboard.toml --view-terminals --control-terminals
```

Em outro terminal, com `T` igual ao token mostrado e `O` igual a `http://127.0.0.1:8765`:

| Faça | Esperado |
| --- | --- |
| `curl -si $O/terminals/access -H "Origin: $O"` | `401` |
| `curl -si -X POST $O/terminals/login -H "Origin: $O" -H 'Content-Type: application/json' -d '{"token":"errado"}'` | `401` |
| o mesmo com `{"token":"'$T'"}` e `-c jar` | `200`, `{"expires_in":28800}` e `Set-Cookie: agentboard_access=…; HttpOnly; Max-Age=28800; Path=/terminals; SameSite=Strict` |
| `curl -si -b jar $O/terminals/access -H "Origin: $O"` | `200` |
| `curl -si -b jar "$O/terminals/sessions?project=agentboard" -H "Origin: $O"` | `200` com as sessões |
| o mesmo com `-H "Origin: http://127.0.0.1:3000"` | `403` (outra porta) |
| o mesmo com `-H "Sec-Fetch-Site: same-site"` e sem `Origin` | `403` |
| `curl -si -X POST $O/terminals/login -H "Origin: http://evil.example" -H 'Content-Type: application/json' -d '{"token":"'$T'"}'` | `403` |
| `curl -si -X POST $O/terminals/login -H "Origin: $O" -H 'Content-Type: text/plain' -d '{"token":"'$T'"}'` | `415` |
| 5 logins errados seguidos, depois o certo | o 5º e o certo: `429` com `Retry-After` |
| `curl -si -b jar -X POST $O/terminals/logout -H "Origin: $O"` e depois `access` com o mesmo `jar` | `204`, depois `401` |
| `grep -r "$T" . ~/.cache 2>/dev/null` e procurar o valor do cookie (`cat jar`) nos logs | nada (o `jar` é seu, apague depois) |

Reinicie o servidor: o `jar` antigo responde `401` em `access`.

## 3. No navegador

Com o servidor ligado (visualização e controle) e uma sessão do tmux na pasta de um projeto:

1. Abra `http://127.0.0.1:8765/` **sem** o token. A tela das pastas aparece. Clique numa pasta: aparece a tela de entrar, com o botão `Entrar`.
2. Cole um token errado: `O token não confere…`. Cole o certo: o terminal aparece, e o topo mostra `Acesso até HH:MM` e `Sair`.
3. Recarregue: nada pede o token. Abra a tela cheia: nada pede. Copie o endereço da tela cheia, abra numa aba nova: nada pede.
4. Feche o navegador inteiro, abra de novo e vá a `http://127.0.0.1:8765/`: o acesso continua.
5. Abra o link do servidor (`/#token=…`): o token some da barra de endereço na hora.
6. Ferramentas do desenvolvedor → Armazenamento: em Cookies, `agentboard_access` com HttpOnly, SameSite Strict e Path `/terminals`. Em Local
   e Session Storage, nada. No console, `document.cookie` não mostra `agentboard_access`.
7. Com terminais abertos em duas abas, clique em `Sair` numa delas: as duas param e mostram a tela de entrar (`O acesso foi encerrado…`) em até
   5 s. Digite no terminal: nada chega à sessão.
8. Entre de novo numa aba: a outra volta sozinha, sem recarregar.
9. Reinicie o servidor com um terminal aberto: a aba diz `O servidor foi reiniciado…` e pede o token novo.
10. Abra `http://localhost:8765/`: pede o token (outro endereço, outro cookie).
11. Vencimento: não dá para esperar 8 horas aqui, e o prazo não é configurável, de propósito. Quem prova o vencimento (inclusive com o
    relógio atrasado e com a máquina dormindo) são os testes com relógios falsos, em `tests/test_logins.py` e `tests/test_terminal_login.py`.

## 4. Limpar

Pare o servidor (Ctrl+C), apague o `jar` do `curl` e as sessões de teste do tmux.
