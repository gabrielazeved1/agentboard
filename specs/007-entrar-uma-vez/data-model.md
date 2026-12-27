# Data Model: Entrar uma vez com o token

Tudo em memória. Nada é gravado em disco. Os nomes de código ficam em inglês, como no resto do projeto.

## Token do servidor (`TerminalAccess.token`, já existe)

- Gerado a cada partida com a visualização ligada (`secrets.token_urlsafe(32)`), mostrado só na tela do terminal do servidor.
- **Muda de papel**: deixa de ser conferido a cada pedido e passa a ser conferido só em `POST /terminals/login`, com `secrets.compare_digest`.
- Fora do `repr` (já é assim).

## Acesso (`Login`, novo, em `logins.py`)

| Campo | O que é |
| --- | --- |
| `fingerprint` | SHA-256 do valor do cookie. É a chave. O valor puro nunca é guardado. |
| `opened_monotonic` | `time.monotonic()` na entrada |
| `opened_wall` | `time.time()` na entrada |
| `connections` | as conexões WebSocket abertas com este acesso (para fechá-las ao sair ou trocar) |

**Regras**:
- `expired(now_monotonic, now_wall)`: verdadeiro quando `now_monotonic - opened_monotonic >= 28800` **ou** `now_wall - opened_wall >= 28800`
  (research.md, item 6).
- `expires_in(...)`: `max(0, 28800 - max(decorrido_monotonic, decorrido_wall))`, arredondado para baixo, em segundos.
- O `repr` não mostra `fingerprint` nem as conexões.

**Estados**:

```
            login com token certo
 (nenhum) ───────────────────────────▶ aberto
                                          │
          ┌───────────────────────────────┼───────────────────────────────┐
          │ 8 h por qualquer relógio      │ logout, ou login novo         │ o servidor para
          ▼                               ▼ neste navegador               ▼
       vencido (4402)              encerrado (4410)                (some; a reconexão leva 4401)
```

Vencido e encerrado saem do registro. Um cookie com um valor que o registro não conhece vale como "sem acesso".

## Registro de acessos (`Logins`, novo)

| Campo | O que é |
| --- | --- |
| `_by_fingerprint` | `dict` de impressão para `Login` |
| `_wrong` | momentos (`monotonic`) das últimas tentativas erradas, dentro da janela |
| `_locked_until` | `monotonic` até quando o `login` está travado, ou `None` |
| `clock`, `wall_clock` | `time.monotonic` e `time.time` por padrão. Os testes passam relógios falsos. |

**Operações** (só as que as rotas usam):

| Operação | Faz | Devolve |
| --- | --- | --- |
| `open(candidate, token, replacing=None)` | trava? → `Locked(retry_after)`. Token errado → anota a tentativa (5 em 60 s travam 60 s) → `WrongToken`. Mais de 32 abertos (depois de tirar os vencidos) → `Full`. Senão, cria o acesso, encerra o que `replacing` indicava | o valor novo do cookie e `expires_in`, ou o motivo da recusa |
| `find(cookie_value)` | procura pela impressão e tira se venceu | `Login` ou `None` |
| `close(cookie_value)` | tira do registro e devolve as conexões para fechar com 4410 | lista de conexões |
| `attach(login, connection)` / `detach(...)` | registra ou tira uma conexão aberta | – |

**Limites** (constantes do módulo): `LOGIN_SECONDS = 28_800`, `MAX_LOGINS = 32`, `MAX_WRONG = 5`, `WRONG_WINDOW_SECONDS = 60`,
`LOCK_SECONDS = 60`.

## Primeira mensagem do WebSocket (muda)

| Hoje (005 e 006) | Com a 007 |
| --- | --- |
| `{"type":"open","token","project","session"}` + `mode` opcional | `{"type":"open","project","session"}` + `mode` opcional |

Um campo a mais (inclusive `token`) continua fechando com 4400. O acesso vem do cookie do aperto de mão, conferido depois da primeira mensagem,
na mesma posição em que o token era conferido: as recusas por mensagem malformada (4400) continuam vindo antes da recusa por acesso (4401).

## Na página (`access.js`, novo)

| Estado | Quando |
| --- | --- |
| `unknown` | antes de perguntar `/terminals/access` |
| `signed-out` | sem acesso: mostra a tela de entrar quando um terminal é pedido |
| `signed-in` (com `expiresAt`) | com acesso. `expiresAt = Date.now() + expires_in * 1000`, só para mostrar a hora |
| `locked` (com `retryAfter`) | o servidor travou o `login` |

O motivo da última saída (`expired`, `ended`, `restarted`) só escolhe o texto da tela de entrar. Nada disso é guardado: recarregar a página
pergunta `/terminals/access` de novo.
