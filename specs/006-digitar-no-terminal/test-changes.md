# Test changes: o que muda, o que entra no lugar

Seu CLAUDE.md diz: nunca apagar nem enfraquecer um teste para ele passar. Esta feature relaxa, **por decisão sua**, a regra "nada do que eu
digito chega à sessão", só na aba do terminal e só com o controle ligado. Alguns testes da 005 protegem exatamente essa regra.

- **Nenhum teste sai sem um equivalente ao lado**, e cada novo é **igual** ou **mais estrito** sobre o que continua proibido.
- O desenho evita mexer nos testes: o `send-keys` fica num módulo só (`keyboard.py`), então a lista de verbos de `test_tmux.py`, o "nenhuma função escreve no PTY"
  e todos os de `test_terminal_stream.py` (que abrem sem `mode`) **continuam valendo como estão**.
- **Precisa da sua aprovação** antes de eu tocar em qualquer teste existente.

Tudo isto é plano. Nenhum teste foi alterado ou escrito ainda.

## Testes existentes que mudam (3, todos em `tests/test_web_files.py`)

| Teste de hoje | Muda para | Força |
| --- | --- | --- |
| `test_the_socket_script_has_one_send_and_it_is_the_open_message`: exatamente um `.send(`, o da abertura, e o retorno só tem `stop` | `test_the_socket_script_has_two_sends_the_open_message_and_the_input`: exatamente dois `.send(`. O primeiro continua dentro de `socket.onopen` com `type: "open"`. O segundo está só dentro de `sendInput`, com `type: "input"`, e depois de conferir `controlEnabled` e o socket aberto. As funções exportadas continuam as mesmas, e o retorno de `openTerminalSocket` passa a ter exatamente `stop` e `sendInput` (nenhum devolve o socket) | igual para a abertura e para o que é exportado, **mais estrito** no novo envio (lugar, tipo e condição conferidos) |
| `test_no_script_listens_to_what_the_user_types_or_pastes`: nenhuma das 11 palavras (`onData`, `onBinary`, `onKey`, `keydown`, `keypress`, `keyup`, `paste`, `wheel`, `contenteditable`, `beforeinput`, `execCommand`) em nenhum script próprio | as mesmas 11 continuam proibidas em **todos** os scripts, com uma exceção nomeada: `terminal-keyboard.js` pode ter `onData`, `keydown`, `paste` e `wheel`. `onBinary`, `onKey`, `keypress`, `keyup`, `contenteditable`, `beforeinput` e `execCommand` seguem proibidas também nele. O `main.js` mantém a sua exceção de `keydown` (Enter e Espaço na pasta). Novo, no mesmo teste: `terminal-keyboard.js` é o **único** arquivo que cita `.paste(`, `attachCustomWheelEventHandler` e `attachCustomKeyEventHandler` | igual para todos os outros arquivos, **uma** exceção nomeada, e mais estrito dentro dela |
| `test_the_terminal_script_makes_the_terminal_read_only`: `disableStdin: true` no `terminal.js` | `disableStdin: !control` (a página só deixa o xterm emitir dados quando o controle está ligado **e** a aba é a de tela cheia). `scrollback: 0`, `cursorBlink: false`, `cursorInactiveStyle: "block"` continuam. `tabIndex = -1` passa a valer só sem controle. Novo no mesmo teste: o `terminal.js` não tem `onData`, não chama `sendInput` e só liga o teclado quando `document.body.dataset.mode === "full"` | igual para o que continua, **mais estrito** sobre onde o teclado liga |

### Aprovada depois, na implementação (2026-12-27)

A T028 mostrou um quarto teste existente que o desenho quebra, fora de `test_web_files.py`. O usuário aprovou a troca antes de qualquer edição.

| Teste de hoje | Muda para | Força |
| --- | --- | --- |
| `tests/js/terminal-socket.test.js`: `the module exports nothing that sends and the handle only stops`, que exige `Object.keys(handle)` igual a `["stop"]` | `the module exports nothing that sends and the handle only stops or sends input`: `Object.keys(handle)` é exatamente `["stop", "sendInput"]`. Continua conferindo que nenhum nome exportado do módulo tem `send`, `write`, `input`, `type` ou `key`, e que o token não aparece no handle. Novo: `sendInput` devolve só `true` ou `false`, nunca o socket | igual para o que é exportado e para o token, **mais estrito** sobre o que `sendInput` devolve. É a mesma regra do teste Python nº 1 acima |

## Listas que ganham um item (sem tirar nada)

| Onde | O que entra |
| --- | --- |
| `tests/test_web_files.py::SCRIPTS` (scripts servidos como JavaScript) | `terminal-keyboard.js` |
| `tests/test_privacy.py` (lista de caminhos que nunca mostram o marcador nem a pasta da máquina) | `/terminal-keyboard.js` |
| `test_the_scripts_use_no_other_way_to_talk_to_the_network_or_to_store_things` | nada muda no teste: `terminal-keyboard.js` passa a ser varrido pelo laço que já existe e não pode ter `WebSocket`, `localStorage`, `console.` nem os outros nomes |

## O que continua exatamente como está

- `test_tmux.py::test_the_code_never_uses_a_shell_and_only_these_tmux_verbs`: varre `tmux.py` e `viewer.py`, e `send-keys` não está em nenhum dos dois.
- `test_terminal_stream.py::test_no_function_writes_to_the_pty` e `test_anything_the_browser_sends_after_the_first_message_closes_with_1008_and_reaches_nothing`:
  o `viewer.py` não muda, e as conexões deles abrem sem `mode`, logo continuam `view`.
- `test_main.py::…ws_max_size == 2048`: vale sem `--control-terminals`.
- `test_web_files.py`: o painel da pasta (`PANEL_TEXTS`, `readonly-tag` do `index.html`) e o `readonly-tag` estático do `terminal.html`. A página esconde a tag por script, quando o controle está ligado, sem tirá-la do HTML.
- `test_terminal_files.py::test_the_terminal_page_only_has_the_token_form`: `#keyboard-state` é um `<span>`, e nenhum `<button>`, `<input>` nem `<form>` novo entra na página.
- Todos os testes de `tests/js/` existentes, menos o da seção "Aprovada depois". O `mode` só entra na mensagem de abertura quando é passado.

## Testes novos

### `tests/test_keyboard.py` (servidor, sem rede)

| Teste | O que prova |
| --- | --- |
| `parse_input_message` aceita só `{"type":"input","data":…}` | formato exato, `data` vazio, `\x00`, substituto solto, campo extra, tipo errado, acima de 20.100 caracteres: todos recusados |
| `split_in_pieces` | nunca passa de 8.000 bytes, não parte um caractere de 2, 3 ou 4 bytes, e juntar os pedaços devolve o texto |
| a entrega junta o que está na fila e envia em ordem | três `put` seguidos viram um envio, na ordem |
| a entrega confere a sessão antes de enviar | com o relógio injetado: 1 leitura da lista para vários lotes em 1 s, outra depois de 1 s |
| sessão fora do projeto, ou lista que falha | o lote não é enviado, `input_failed` é avisado, e **nada é reenviado** |
| falha do tmux no meio de um lote | o resto é descartado, `input_failed` uma vez, o lote seguinte funciona |
| o argv é exatamente `-u send-keys -t =<nome>: -l -- <texto>` | com texto que começa com `-`, com aspas, `$(…)`, `;`, `Enter`, `C-c`, acentos e quebra de linha: um único argumento, sem alteração |
| só `keyboard.py` tem `send-keys` | varre `src/cidadolandia/*.py` |
| nada do texto vai a log | `caplog` em `DEBUG` depois de sucesso e de falha |

### `tests/test_terminal_control.py` (WebSocket com o tmux falso)

| Teste | O que prova |
| --- | --- |
| controle desligado: `input` fecha com 1008 e nada chega, mesmo com o token certo | FR-010, SC-003 |
| conexão `mode: "view"`: `input` fecha com 1008 | FR-007, FR-008 |
| conexão sem `mode`: nenhum quadro `control` e `input` fecha com 1008 | a 005 não muda |
| sem token, token errado, outra origem, outro Host: recusados como hoje, e nada entregue | FR-011 a FR-013, SC-004 |
| sessão que o servidor não listou, ou de outro projeto | recusada (4404), nada entregue |
| `mode` inválido (`"x"`, número) | fecha com 4400 |
| `input` válido chega à sessão literal e na ordem | SC-001, SC-008 |
| uma colagem de 20.000 caracteres chega inteira, em vários pedaços, na ordem | SC-011 |
| mensagem acima do limite, binária, ou em fila acima de 200.000 | 1008 e nada entregue |
| o cliente de ver não recebe nada no `stdin` | o `attach -r` continua mudo mesmo com digitação |
| o quadro `control` chega depois do `ready`, uma vez, com `enabled` certo | FR-010 |
| sessão que sai do projeto: `left` e 1000, e teclas depois não chegam | história 7 |
| sessão que acaba: `ended` e 1000, como na 005 | história 7 |
| fechar a conexão com teclas na fila: elas não são entregues | SC-009 |
| digitar não muda o tamanho, a janela nem o painel ativo | SC-012 |
| o servidor segue atualizando o estado das pastas durante a digitação | SC-012, FR-025 |

### `tests/test_main.py`, `tests/test_terminal_access.py`, `tests/test_terminal_privacy.py` (só acrescentam)

- `--control-terminals` com `--view-terminals` liga o controle e acrescenta o aviso à tela do servidor. Sem `--view-terminals`, nada liga e o aviso diz que não tem efeito. Sem nenhuma, nada muda.
- `ws_max_size` é 131072 só com o controle ligado.
- `TerminalAccess.control` nunca é verdadeiro com `enabled=False`, e não aparece no `repr`.
- Um marcador digitado e colado (e o token) não está em arquivo gravado, em `caplog`, em `capsys`, em resposta HTTP nem em quadro do WebSocket, nem com falhas provocadas (SC-007).

### `tests/test_real_tmux.py` (só acrescenta, pula sem tmux)

Com um servidor isolado e um painel que mostra o que recebe: texto cheio de caracteres especiais chega igual; setas, Esc e Tab chegam como sequências; Ctrl+B seguido de `d` não solta nada e a sessão continua;
Ctrl+C interrompe um `sleep`; o tamanho da janela é o mesmo antes e depois; uma colagem de 20.000 caracteres entregue em pedaços chega inteira.

### `tests/js/terminal-keyboard.test.js` (`node --test`, com xterm, janela e socket falsos)

| Teste | O que prova |
| --- | --- |
| só o estado `typing` envia | `unfocused`, `view-only`, `offline`, `ended`, `left` e `waiting` não enviam nada, e **não guardam** para depois |
| cada estado calculado de (conexão, controle, foco) | a tabela do data-model, uma linha por estado, com o texto próprio de cada um |
| relatórios de mouse (SGR, urxvt, X10) e de foco são descartados por inteiro | e uma tecla ou um texto que só se parece com um deles, não |
| a roda é desligada (`attachCustomWheelEventHandler` devolve `false`) | FR-008 |
| Shift+Esc tira o foco, move o foco ao estado e não envia nada | FR-018 |
| Tab e Esc são enviados e o foco não sai | FR-018 |
| `blur` da janela e aba oculta tiram o foco | FR-017, cenário 7 da história 6 |
| colagem acima de 20.000: aviso e nada enviado. Dentro do limite: caracteres de controle saem, `\t`, `\n`, `\r` ficam | história 5, FR-005 |
| o evento `paste` é cancelado e o texto passa por `terminal.paste` | uma só entrada de colagem |
| um texto digitado num campo da página (token) nunca chega ao envio | FR-019 |
| nada é guardado | o módulo não usa `localStorage`, `console` nem guarda o texto em variável de módulo |

### `tests/js/terminal-socket.test.js` (acrescenta)

`mode` entra na abertura só quando passado. O quadro `control` liga e desliga `sendInput`. `sendInput` não envia com o socket fechado, em queda ou antes do `control`.
Depois de uma queda, `sendInput` volta a falhar até o novo `control`. `left` é um estado final e `input_failed` chama o aviso. O `open` continua o único envio na abertura.

### `tests/test_terminal_files.py` (acrescenta)

`terminal.html` tem `#keyboard-state` com `role="status"` e `tabindex="-1"`, tem `#embed-hint`, e **não** ganha `<button>`, `<input>` nem `<form>`.
`terminal.css` tem a regra `body[data-keyboard="typing"] #terminal` com contorno `solid` e **nenhuma** cor dos estados de projeto (FOUR_STATE_COLORS).
