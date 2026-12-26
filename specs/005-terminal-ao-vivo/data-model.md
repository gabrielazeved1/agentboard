# Data Model: Terminal ao vivo (somente leitura)

Nada é gravado. Tudo abaixo vive na memória do servidor ou na memória da página, e vale até a página fechar ou o servidor reiniciar.

## No servidor

### `TerminalAccess` (`terminals.py`)

A decisão de quem pode ver terminais. Criada uma vez na partida e imutável.

| Campo | Tipo | Regra |
| --- | --- | --- |
| `enabled` | bool | `False` por padrão. `True` só com `--view-terminals`. |
| `token` | texto ou `None` | `secrets.token_urlsafe(32)` quando `enabled`, senão `None`. Nunca vai a log, a resposta, a exceção nem a disco. |
| `allowed_origins` | conjunto de 2 textos | `http://127.0.0.1:<porta>` e `http://localhost:<porta>`. |

Operações: `accepts_token(texto)` (compara em tempo constante, falso sem token ou com tipo errado) e `accepts_origin(texto)`.
Sem `--view-terminals`, o objeto existe com `enabled=False`, para as rotas responderem "desligada" sem tratar `None`.

### `TmuxSession` (`tmux.py`)

Uma linha lida de `list-sessions`. Só existe durante a resposta.

| Campo | Tipo | Regra |
| --- | --- | --- |
| `name` | texto | Não vazio. O tmux garante que não tem controle, `:` nem `.`. |
| `columns`, `rows` | inteiros | De `window_width` e `window_height`. Maiores que 0 e até 500, senão a sessão é descartada. |
| `path` | `Path` | De `pane_current_path`, resolvido e absoluto. Vazio ou relativo descarta a sessão. |

### `ProjectSession` (`terminals.py`)

`TmuxSession` mais o projeto a que pertence, pelo `deepest_containing`. A resposta de `GET /terminals/sessions` só leva o nome da
sessão e o tamanho. O caminho **nunca** sai do servidor (FR-029 da 004, SC-012).

### `TmuxStatus` (`tmux.py`)

O resultado de olhar o tmux: `ok`, `missing` (sem o executável), `old` (menor que 3.2) ou `no_server`
(sem servidor rodando ou sem sessão). Vai na resposta das sessões para a tela escolher a explicação certa.

### `Viewer` (`viewer.py`)

Um cliente do tmux ligado a um PTY, para uma conexão de WebSocket.

| Campo | Regra |
| --- | --- |
| `session` | `ProjectSession` confirmada na lista **depois** do token e **antes** do `attach`. |
| `columns`, `rows` | `window_width` e `window_height + linhas de status`. É o tamanho do PTY. |
| `process` | o `tmux attach-session -r …`. |
| `master_fd` | lado mestre do PTY, não bloqueante. |

Transições:

```text
aberto ──(sessão acabou)──────────────► encerrado   (manda "ended", fecha 1000)
   │
   ├──(tamanho da janela mudou)───────► reiniciado   (manda "resize", novo cliente, volta a "aberto")
   │
   └──(WebSocket fechou ou erro)──────► fechado       (mestre fechado, SIGTERM, SIGKILL, wait)
```

Em todos os casos o cliente do tmux é encerrado e a sessão **não**.

## Na página

### `TerminalLink` (`terminal-link.js`)

O que o fragmento carrega. Os três campos são texto.

| Campo | Regra |
| --- | --- |
| `project` | nome do projeto, como em `/state`. |
| `session` | nome da sessão, como listada. |
| `token` | opcional. Presente só na abertura. A página o move para a memória e o tira do endereço. |
| `embed` | opcional (`1`). Só o `iframe` do quadro a usa. |

Funções puras: `parseLink(hash)`, `buildLink({project, session, token, embed})`, `stripToken(hash)`, `windowName(project, session)`
(`cidadolandia:<projeto>/<sessão>` com `encodeURIComponent`), `windowTitle(project, session)`.

### `TerminalConnection` (`terminal-socket.js`)

O WebSocket de um terminal, com uma função pura de transição (como `nextConnection` em `state.js`).

| Estado | Significa | Aparece como |
| --- | --- | --- |
| `connecting` | abrindo, ainda sem a primeira resposta | "Conectando…" |
| `live` | recebeu `ready` e segue recebendo | ao vivo |
| `stale` | caiu sem ter acabado, tentando de novo | desatualizado |
| `ended` | recebeu `ended` | encerrada |
| `refused` | 4401 (token), 4403 (desligada), 4404 (sem a sessão) ou 1008 | a mensagem do caso |

```text
connecting ──ready──► live ──queda──► stale ──(nova tentativa)──► connecting
live ──ended──► ended          (não reconecta)
connecting/live/stale ──4401──► refused(token)      → pede o token e volta a connecting com o novo
connecting/live/stale ──4403/4404/1008──► refused   (não reconecta)
```

O intervalo das tentativas é de 1 s e dobra até 8 s, e volta a 1 s quando conecta. O token fica em uma variável do módulo
`terminals.js` (página principal) ou do `terminal.js` (tela cheia e `iframe`). Esse é o **único** lugar onde ele existe.

### `SessionList` (`terminals.js`)

O que a consulta de sessões devolve para a página principal: a lista de nomes, o `TmuxStatus` e a escolhida. Regras:

- A escolhida começa na primeira da lista (a ordem que o servidor mandou: ordem do `list-sessions`).
- Uma sessão nova **não** troca a escolhida (FR-024).
- Se a escolhida sumir da lista, o botão dela fica "encerrada" até eu escolher outra ou reabrir a pasta.
- Reabrir a pasta recomeça da primeira.

## Mensagens do WebSocket

Definidas em [contracts/terminal-api.md](./contracts/terminal-api.md). Resumo: **uma** mensagem do navegador (`open`), e do servidor quadros binários
(a saída do terminal) e quadros de texto JSON (`ready`, `resize`, `ended`, `error`).
