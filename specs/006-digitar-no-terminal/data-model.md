# Data Model: Digitar no terminal (controle)

Nada é gravado. Tudo abaixo vive na memória do servidor ou da página e some quando a conexão ou a página fecha. O que se digita nunca é
guardado além do tempo de chegar à sessão.

## No servidor

### `TerminalAccess` (`terminals.py`, muda)

Ganha um campo. O resto (token, origens, `accepts_token`, `accepts_origin`) não muda.

| Campo | Tipo | Regra |
| --- | --- | --- |
| `control` | bool | `False` por padrão. `True` só com `--control-terminals` **e** `enabled`. Sem a visualização, o objeto fica totalmente desligado (`enabled=False`, `control=False`). |

`TerminalAccess.enabled_for(port, control=False)` recebe o controle como parâmetro. `disabled()` não muda.

### `KeyDelivery` (`keyboard.py`, novo)

Uma por conexão com controle. Recebe o que a página manda e o entrega à sessão, em ordem.

| Campo | Tipo | Regra |
| --- | --- | --- |
| `session_name` | texto | O nome da sessão que a conexão abriu. Nunca vem de uma mensagem `input`. |
| `pending` | lista de textos | O que ainda não foi entregue. Esvazia quando a conexão fecha, sem entregar. |
| `pending_chars` | inteiro | Soma de `pending`. Acima de 200.000, `put` recusa e a conexão fecha com 1008. |
| `checked_at` | número | Quando a sessão foi conferida pela última vez (relógio injetável, como o do `Tmux`). |

Operações: `put(texto)`, a tarefa `run()` (entrega em ordem), e as funções puras `parse_input_message(texto)` (devolve o texto ou `None`) e
`split_in_pieces(texto, limite_de_bytes)` (não parte um caractere).

Regras de `parse_input_message`: o JSON tem exatamente `{"type": "input", "data": <texto>}`, `data` não vazio, até 20.100 caracteres, sem `\x00`,
e codificável em UTF-8 (sem substituto solto). Qualquer outra forma devolve `None`.

### `SessionWatch` (`terminal_api.py`, muda um pouco)

Ganha `still_listed()` (uma leitura da lista, sem a barra de status) e `end_reason()` (`"ended"` ou `"left"`, ver abaixo). O resto não muda.

### Mensagens do WebSocket (`terminal_api.py`)

Do navegador:

| Mensagem | Quando | Campos |
| --- | --- | --- |
| `open` | a primeira, em até 5 s | `type`, `token`, `project`, `session` e, **opcional**, `mode` (`"view"` ou `"control"`). Mais nenhum campo. |
| `input` | depois do `ready`, só em conexão `mode: "control"` com o controle ligado | `type`, `data`. Nada mais. |

Do servidor (os quadros `ready`, `resize`, `ended` e os binários não mudam):

| Quadro | Quando |
| --- | --- |
| `{"type":"control","enabled":<bool>}` | uma vez, logo depois do primeiro `ready`, **só** se o `open` trouxe `mode` |
| `{"type":"left"}` | a sessão continua no tmux mas saiu da pasta do projeto, **só** se o `open` trouxe `mode`. Depois, fecha com 1000 |
| `{"type":"input_failed"}` | um lote não foi entregue. Nunca leva texto |

## Na página

### Estado do teclado (`terminal-keyboard.js`, novo)

Calculado, nunca guardado. A entrada são três coisas: o estado da conexão (o que o `terminal-socket.js` já tem), se o controle está ligado (`unknown`,
`off` ou `on`, vindo do quadro `control`) e se o terminal está em foco.

| Estado | Quando (a primeira linha que valer, de cima para baixo) | Envia teclas? |
| --- | --- | --- |
| `ended` | a conexão está `ended` | não |
| `left` | o servidor mandou `left` | não |
| `offline` | a conexão está `stale` | não |
| `waiting` | a conexão está `connecting`, `needs-token` ou `refused`, ou o controle ainda é `unknown` | não |
| `view-only` | o controle é `off` | não |
| `typing` | o controle é `on`, a conexão está `live` e o terminal está em foco | **sim** |
| `unfocused` | o controle é `on`, a conexão está `live` e o terminal não está em foco | não |

Só o estado `typing` deixa uma tecla ir. Ao sair de `typing`, a página **não guarda** nada para enviar depois. Na aba aberta como quadro (`embed`) o módulo nem é ligado.

Cada estado tem um texto próprio (em [control-screen.md](./contracts/control-screen.md)) e o destaque de `typing` aparece só nele.

### O que a página manda

Só o `terminal-socket.js` tem um `.send(`: um na abertura (`open`) e um em `sendInput(texto)`. `sendInput` devolve se enviou, e **não envia** se o
socket não está aberto, se o quadro `control` ainda não chegou ou se `enabled` é falso. Não há fila na página.

| Entrada do xterm | O que a página faz |
| --- | --- |
| `onData` com tecla ou texto | envia, se `typing` |
| `onData` que é, por inteiro, relatório de mouse (SGR, urxvt, X10) ou de foco (`ESC[I`, `ESC[O`) | descarta |
| `onBinary` | não é assinado: o xterm não tem para onde mandar |
| roda do mouse | o `attachCustomWheelEventHandler` devolve `false`: o xterm a ignora |
| evento `paste` | recusa se passa de 20.000 caracteres (aviso, nada enviado); senão limpa os caracteres de controle e chama `terminal.paste(limpo)` |
| Shift+Esc | tira o foco do terminal. Não é enviada |
| `blur` da janela ou aba oculta | tira o foco do terminal |
