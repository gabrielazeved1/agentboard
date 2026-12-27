---

description: "Lista de tarefas: digitar no terminal (controle)"
---

# Tasks: Digitar no terminal (controle)

**Input**: documentos de design em `specs/006-digitar-no-terminal/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/control-api.md](./contracts/control-api.md), [contracts/control-screen.md](./contracts/control-screen.md), [test-changes.md](./test-changes.md), [quickstart.md](./quickstart.md)

**Tests**: obrigatórios. A constituição (princípio I) exige teste em toda feature. Em cada história, os testes são escritos antes da implementação e DEVEM falhar primeiro. Python: `.venv/bin/pytest`. Tela: `node --test "tests/js/*.test.js"`. Ponto de partida medido em 2026-12-26 na `main`: `pytest` 484 passam, `node --test` 243 passam, `ruff check` e `ruff format --check` limpos. Há tmux de verdade nesta máquina (3.8a): os testes de `tests/test_real_tmux.py` rodam nele, em servidor isolado. Todo o resto usa o tmux falso (`tests/fake_tmux.py`).

**Organization**: tarefas agrupadas por história da spec (US1 a US7), na ordem de dependência: **US2** (só com o controle ligado e o token) → **US1** (digitar) → **US3** (saber onde estou digitando) → **US4** (nada gravado) → **US5** (colar) → **US6** (entrar e sair) → **US7** (sem sessão, sem conexão). Cada fase termina com os testes verdes e um checkpoint de commit. **O MVP é as fases 1 a 6 (US2, US1, US3 e US4, as quatro P1).** Sem a US3 (a tela dizer onde se digita) e a US4 (conferir que nada é gravado) a feature **não** deve ser usada, e sem a US6 não há como sair do terminal só pelo teclado, então pare e valide antes de entregar.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência de tarefa incompleta)
- **[Story]**: história da spec (US1 a US7). Setup, Foundational e Polish não têm
- Todos os caminhos são relativos à raiz do repositório
- Comandos usam o ambiente virtual: `.venv/bin/pytest`, `.venv/bin/ruff`
- **Nenhuma dependência nova.** Nada de `package.json`, `npm install` no projeto nem outra biblioteca. Só `websockets`, FastAPI, Uvicorn e o xterm.js 6.0.0 copiado, que já existem.
- Comentários em código, CSS, HTML e Python só com letras minúsculas, e só o porquê do que não for óbvio. Código em inglês, textos da tela em português.
- **Regra dos testes trocados** ([test-changes.md](./test-changes.md)): nenhum teste sai sem o equivalente ao lado, e nenhuma verificação fica mais fraca. **Só se mexe nos 3 testes existentes e nas 2 listas daquele arquivo depois que o usuário aprovar o `test-changes.md`** (a tarefa T003 confere). Se um limite de teste não passar, muda-se o código, nunca o limite.
- **Não editar `tests/test_terminal_stream.py`, `tests/test_tmux.py` nem `tests/js/terminal-link.test.js`**: o desenho já os mantém verdadeiros. Se algum falhar, é defeito do código novo.
- **Os testes de hoje leem o texto dos scripts, comentários incluídos.** Nenhuma das 11 palavras de `EVERYTHING_THE_USER_DOES` (`onData`, `onBinary`, `onKey`, `keydown`, `keypress`, `keyup`, `paste`, `wheel`, `contenteditable`, `beforeinput`, `execCommand`) pode aparecer em **nenhum** comentário ou texto de script próprio, salvo `onData`, `keydown`, `paste` e `wheel` dentro de `terminal-keyboard.js`. Escrever "não ouve o relatório binário do mouse" em vez de citar o nome. O `terminal.js` não pode citar nem `onData`.
- **Regras de segurança** (valem em toda tarefa): nenhum comando por shell (`asyncio.create_subprocess_exec` com lista de argumentos, nunca `shell=True`, `os.system`, `subprocess.run(str)`); o `viewer.py` continua sem escrever no PTY; o texto digitado, o token e o conteúdo de terminal nunca vão a `logging`, `print` (exceto a linha do token e os avisos na tela do servidor), disco, `localStorage`, `sessionStorage`, cookie, endereço nem `console.`; o JavaScript só escreve atributos, classes e texto (nunca `style`, `innerHTML`).
- Commits: uma linha de até uns 50 caracteres, um por mudança lógica, prefixo `feat`, `fix`, `test`, `refactor`, `docs` ou `chore`, sem `Co-Authored-By` nem link de sessão. Cada commit deixa os testes verdes. Não adicionar `.vscode/`.
- O tmux de verdade só entra em `tests/test_real_tmux.py` e no quickstart. Nenhum outro teste automático o chama.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: partir de um ponto conhecido e ter o aval para tocar nos testes existentes

- [X] T001 Conferir o ponto de partida: `git branch --show-current` mostra `main` e `git status --short` só mostra `specs/006-digitar-no-terminal/`. Rodar `.venv/bin/pytest` (esperado 484 passam), `node --test "tests/js/*.test.js"` (243), `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .`, e anotar que passam. Se algo falhar, parar e avisar, sem consertar nesta feature. Depois `git switch -c feature/digitar-no-terminal`.
- [X] T002 Commitar os documentos da feature: `git add specs/006-digitar-no-terminal` e `git commit -m "docs: especifica e planeja o controle do terminal"`. (`.specify/feature.json` é ignorado pelo git, não adicionar.)
- [X] T003 **Conferir a aprovação**: perguntar ao usuário se o [test-changes.md](./test-changes.md) está aprovado (3 testes existentes em `tests/test_web_files.py` e 2 listas que ganham um item, mais o argumento do Shift+Esc e o texto digitado como argumento do tmux, decisões do plan.md). Sem a resposta, **não executar T025 nem T032**, que são as únicas que mexem em teste existente, e continuar só com as demais. Não escrever nada em arquivo nesta tarefa.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: o que todas as histórias usam: as funções puras do teclado, o `send-keys` no tmux falso, os ajudantes de teste do WebSocket e o cálculo do estado do teclado na página. Nada aqui muda o que o usuário vê.

**⚠️ CRITICAL**: nenhuma história começa antes desta fase.

### As funções puras do servidor

- [X] T004 [P] Criar `tests/test_keyboard.py` (deve falhar: `cidadolandia.keyboard` não existe) com os testes das duas funções puras de `cidadolandia.keyboard`:
  - `parse_input_message(text)` recebe o texto JSON de uma mensagem do navegador e devolve a string `data` ou `None`. Aceita **só** `{"type": "input", "data": <texto>}`. Devolve `None` para: JSON inválido, valor que não é objeto, campo a mais ou a menos, `type` diferente de `"input"`, `data` que não é texto, `data` vazio, `data` com `"\x00"`, `data` com substituto solto (`"\ud800"`), `data` com 20.101 caracteres. Aceita `data` com exatamente 20.100 caracteres, com `\r`, `\x1b[A`, `\x03`, acentos e emoji.
  - `split_in_pieces(text, limit=8000)` devolve a lista de pedaços na ordem, cada um com **no máximo 8.000 bytes em UTF-8**, sem partir um caractere (testar com texto só de `"a"`, só de `"ç"` (2 bytes), só de `"€"` (3 bytes) e só de `"🙂"` (4 bytes), com 20.000 caracteres cada), e `"".join(pedaços) == text`. Texto vazio devolve lista vazia. Um texto de 8.000 bytes exatos vira um pedaço, e de 8.001 vira dois.
  Rodar `.venv/bin/pytest tests/test_keyboard.py` e ver falhar.
- [X] T005 Criar `src/cidadolandia/keyboard.py` só com as constantes `MAX_MESSAGE_CHARS = 20_100`, `PIECE_BYTES = 8_000`, `MAX_PENDING_CHARS = 200_000`, `VALIDATION_SECONDS = 1` e as duas funções de T004. Sem I/O. Fazer T004 passar, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .`, e commitar: `feat: valida e divide o que se digita`.

### O tmux falso e os ajudantes de teste

- [X] T006 [P] Em `tests/fake_tmux.py`, ensinar o verbo `send-keys` (sem mudar nada do que já existe): quando o argv, depois de remover o `-u` do começo como já é feito para `list-sessions` e `show-options`, é exatamente `["send-keys", "-t", "=<nome>:", "-l", "--", <texto>]` e `<nome>` é uma sessão do cenário, anotar no log uma linha `{"event": "keys", "pid": os.getpid(), "hex": <texto em UTF-8, em hexadecimal>}` e sair com 0. Sessão que não existe: `can't find session` no `stderr` e código 1. Qualquer outra forma de `send-keys` (sem `-l`, sem `--`, com alvo sem `=` ou sem `:`, sem texto) sai com 2 e `fake tmux: argumento inesperado`. O cenário ganha duas chaves opcionais: `send_delay` (segundos de `sleep` antes de responder) e `send_failure` (`{"stderr": ..., "code": ...}`, que responde isso em vez de entregar). Em `tests/conftest.py`, acrescentar a `FakeTmuxScenario` o método `typed()`, que devolve, **na ordem do log**, a lista dos textos entregues (`bytes.fromhex(hex).decode()` de cada linha `event == "keys"`), e a fixture `control_access` (um `TerminalAccess(enabled=True, token=TERMINAL_TOKEN, allowed_origins=LOCAL_ORIGINS, control=True)`; **só funciona depois da T016**, então por enquanto escreva-a e deixe o import dentro da fixture) e `control_client` (como `terminal_client`, mas com `control_access`). Rodar `.venv/bin/pytest` (484 passam, nenhum teste existente muda de resultado). Commitar: `test: ensina o send-keys ao tmux falso`.
- [X] T007 [P] Criar `tests/terminal_ws.py` com os ajudantes de WebSocket para os testes novos, **copiados** (sem tirar nada do `tests/test_terminal_stream.py`, que não pode ser editado): `ORIGIN`, `LOCAL_HEADERS`, `open_message(**changes)`, `connect(client)`, `send_open(websocket, **changes)`, `Frames` (com `next`, `until`, `texts`, `data`, `closed_with`), `read_ready_and_the_screen(websocket, finish=b"tamanho ")`, e a fixture autouse `time_limit` (alarme de 10 s). `send_open` e `open_message` aceitam `mode="control"` pelo `**changes` (o `mode` é só um campo a mais da mensagem). Não criar nenhum teste neste arquivo. Rodar `.venv/bin/pytest` (nada muda). Commitar: `test: separa os ajudantes de websocket do controle`.

### O estado do teclado na página

- [X] T008 [P] Criar `tests/js/terminal-keyboard.test.js` (deve falhar: o módulo não existe) para `src/cidadolandia/web/terminal-keyboard.js`, funções puras:
  - `keyboardState({ connection, control })` com `connection` em `connecting`, `live`, `stale`, `ended`, `left`, `refused`, `needs-token` e `control` em `unknown`, `off`, `on`, mais `focused` (bool). Regras, a primeira que valer, de cima para baixo: `ended` → `"ended"`; `left` → `"left"`; `stale` → `"offline"`; `connecting`, `needs-token`, `refused` ou `control === "unknown"` → `"waiting"`; `control === "off"` → `"view-only"`; `focused` → `"typing"`; senão `"unfocused"`. Testar **todas** as linhas e que só `live` + `on` + `focused` dá `"typing"` (percorrer o produto cartesiano das três entradas e contar exatamente uma combinação que dá `"typing"`).
  - `keyboardText(state, project, session)` devolve o texto exato de cada estado de [contracts/control-screen.md](./contracts/control-screen.md) (tabela "Estados e textos"), com `{projeto} · {sessão}` nos que levam. Os sete estados têm texto, dois estados nunca têm o mesmo texto, e **todos os sete textos contêm o projeto e a sessão recebidos**.
  - `createKeyboardModel(onChange)` guarda `connection` (começa `connecting`), `control` (começa `unknown`) e `focused` (começa `false`), com `setConnection`, `setControl("unknown"|"off"|"on")`, `setFocused`, `state()` e `canSend()` (`state() === "typing"`). `onChange(state)` só é chamado quando o estado calculado muda. Mudar para um estado sem `typing` e voltar não guarda nada.
  Rodar `node --test "tests/js/terminal-keyboard.test.js"` e ver falhar.
- [X] T009 Criar `src/cidadolandia/web/terminal-keyboard.js` só com `keyboardState`, `keyboardText` e `createKeyboardModel` (T008). Sem tocar em `window` nem `document`. Nenhuma das palavras que o `test_web_files.py` proíbe (`WebSocket`, `localStorage`, `console.`, `innerHTML`…). Fazer T008 passar, `.venv/bin/ruff check .`, e commitar: `feat: calcula o estado do teclado da página`.
  (Por enquanto o `test_web_files.py` ainda não conhece o arquivo novo: ele só entra nas listas na T031.)

**Checkpoint**: nada mudou na tela nem nas rotas. `pytest` (484) e `node --test` (243 mais os novos) verdes. A US2 pode começar.

---

## Phase 3: User Story 2 - Só funciona com o controle ligado e o mesmo token (Priority: P1) 🎯 base de segurança

**Goal**: o controle é uma opção própria, desligada, que não liga a visualização. Sem ela, ou sem o token, ou vindo do painel da pasta, nenhuma tecla chega à sessão. Nesta fase **nenhuma tecla é entregue ainda**: só a opção, o campo `mode`, o quadro `control` e as recusas existem.

**Independent Test**: subir só com `--view-terminals` e ver, na aba, o aviso de controle desligado. Subir com `--control-terminals` sozinha e ver o aviso na tela do servidor. Subir com as duas e ver o aviso de controle ligado, o quadro `control` com `enabled: true`, e um `input` recusado com 1008 em todas as formas (conexão `view`, sem `mode`, sem token, de outra origem).

### Tests for User Story 2 (escrever antes, ver falhar)

- [X] T010 [P] [US2] Em `tests/test_terminal_access.py`, **acrescentar** testes (nenhum dos de hoje muda) para o campo novo de `TerminalAccess`: `control` é `False` por padrão e em `disabled()`; `TerminalAccess.enabled_for(8765, control=True)` tem `enabled` e `control` verdadeiros, e `enabled_for(8765)` tem `control` falso; `TerminalAccess(control=True)` (sem `enabled`) levanta `ValueError`; `control` não aparece no `repr`. Rodar e ver falhar.
- [X] T011 [P] [US2] Em `tests/test_main.py`, **acrescentar** testes (seguir o padrão de como o arquivo já chama `main(argv, tmux=...)` e captura o aviso e o `uvicorn.Config`; os de hoje não mudam): `--view-terminals --control-terminals` liga o controle e o aviso da tela do servidor tem a linha `Controle ligado: quem tiver o token pode digitar nas sessões.` além do link com o token; só `--view-terminals`: o aviso **não** tem a linha de controle; só `--control-terminals`: o acesso fica **desligado** (sem token), e o aviso é exatamente `O controle não tem efeito sem --view-terminals.`; nenhuma opção: nenhum aviso. `build_server_config(config, app).ws_max_size == 2048` (já existe) e `build_server_config(config, app, control=True).ws_max_size == 131072`. Rodar e ver falhar.
- [X] T012 [US2] Criar `tests/test_terminal_control.py` (importar os ajudantes de `terminal_ws`; fixtures `control_client`, `terminal_client`, `fake_tmux_scenario`) com os testes de protocolo desta história, todos com o cliente de teste e o tmux falso, e **todos conferindo no fim que `fake_tmux_scenario.typed() == []`**:
  - abrir com `mode: "control"` ou `mode: "view"` no servidor com controle: chega `{"type":"ready",…}` e, **depois dele e uma vez só**, `{"type":"control","enabled":true}`.
  - abrir com `mode: "control"` num servidor sem controle (`terminal_client`): chega `control` com `enabled` `false`.
  - abrir **sem** `mode`: os quadros são os da 005 e **nenhum** quadro `control` aparece, com ou sem controle ligado.
  - `mode` com outro valor (`"x"`, `""`) ou outro tipo (`1`, `null`, `true`): fecha com 4400.
  - com `mode: "view"` e controle ligado, depois do `ready`: `{"type":"input","data":"ls\r"}` fecha com 1008. Com `mode: "control"` e controle **desligado**: o mesmo, 1008. Sem `mode`: 1008.
  - com `mode: "control"` e controle ligado, sem token, token errado, `Origin` de outro site, `Host` que não é local, projeto desconhecido, sessão desconhecida e sessão de outro projeto: as mesmas recusas que a 005 já tem para a visualização (4401, 403 no aperto de mão, 400, 4404…), sem nenhum quadro `control`.
  Rodar e ver falhar (ainda não existe `mode`).
- [X] T013 [P] [US2] Em `tests/js/terminal-socket.test.js`, **acrescentar** testes (os de hoje não mudam): `openTerminalSocket` com `mode: "control"` manda a abertura `{type:"open", token, project, session, mode:"control"}`, com `mode: "view"` manda `mode:"view"`, e **sem** `mode` manda a abertura de sempre, sem o campo; um quadro `{"type":"control","enabled":true}` chama `onControl(true)` e `{"enabled":false}` chama `onControl(false)`; o `onControl` não é chamado antes do `ready`. Usar o `createSocket` falso que o arquivo já usa. Rodar e ver falhar.
- [X] T014 [P] [US2] Em `tests/test_terminal_files.py`, **acrescentar**: `terminal.html` tem `id="keyboard-state"` com `role="status"` e `tabindex="-1"`, e tem `id="embed-hint"` com `hidden`; continua sem `<textarea`, `<select`, `<a `, `<iframe` e **sem nenhum `<button>`, `<input>` ou `<form>` além dos que o teste de hoje já permite**. Rodar e ver falhar.

### Implementation for User Story 2

- [X] T015 [US2] Em `src/cidadolandia/terminals.py`, acrescentar a `TerminalAccess` o campo `control: bool = False` (como `enabled`, fora do `repr`), `__post_init__` que levanta `ValueError("o controle precisa da visualização")` se `control` e não `enabled`, e `enabled_for(port, control=False)`. `disabled()` e o resto não mudam. Fazer T010 passar e `.venv/bin/pytest tests/test_terminal_access.py`.
- [X] T016 [US2] Em `src/cidadolandia/__main__.py`: `--control-terminals` (`store_true`, ajuda: `deixa digitar, pela aba do terminal, nas sessões que --view-terminals mostra`). `access = TerminalAccess.enabled_for(config.port, control=args.control_terminals)` só se `--view-terminals`. `build_notice` ganha a linha `Controle ligado: quem tiver o token pode digitar nas sessões.` quando `access.control`. Com `--control-terminals` e sem `--view-terminals`, o `notice` é `O controle não tem efeito sem --view-terminals.` e o acesso fica `disabled()`. `build_server_config(config, app, control=False)` com `WEBSOCKET_MAX_BYTES = 2048` e `CONTROL_WEBSOCKET_MAX_BYTES = 131072` (128 KiB: cabe uma colagem de 20.100 caracteres), e `main` passa `control=access.control`. Fazer T011 passar. Em seguida, tirar de `control_access` (T006) o import dentro da fixture, agora que `control` existe. Commitar: `feat: opção --control-terminals e aviso na tela do servidor` (com `terminals.py`, `__main__.py` e os testes T010 e T011).
- [X] T017 [US2] Em `src/cidadolandia/terminal_api.py`: `parse_open_message` passa a aceitar o campo **opcional** `mode`, que se existir tem de ser o texto `"view"` ou `"control"` (qualquer outra coisa devolve `None`, que já fecha com 4400); `OPEN_FIELDS` continua sendo os quatro obrigatórios e o conjunto aceito é "os quatro" ou "os quatro e `mode`". Devolver os campos com `mode` presente (valor ou `None`). Em `stream_terminal`, depois de achar a sessão, passar a `serve_viewer` se a conexão pediu `mode` (`announce`) e se o controle está ligado (`access.control`). Em `serve_viewer`, logo depois de mandar o **primeiro** `ready` (o primeiro `message_kind == "ready"`), se `announce`, mandar `{"type": "control", "enabled": <access.control>}` uma vez. **Ainda não existe leitura de `input`**: continua `browser_spoke`, então qualquer mensagem do navegador fecha com 1008. Manter as assinaturas de `serve_viewer` e `keep_streaming` compatíveis (parâmetros novos opcionais, com padrão que mantém o comportamento da 005), porque os testes de hoje as exercitam pela rota. Fazer T012 passar e rodar `.venv/bin/pytest tests/test_terminal_stream.py tests/test_terminal_access.py` (todos os de hoje seguem verdes). Commitar: `feat: campo mode e quadro control no websocket`.
- [X] T018 [US2] Em `src/cidadolandia/web/terminal-socket.js`, `openTerminalSocket` ganha o parâmetro opcional `mode` (só entra na mensagem de abertura se vier) e `onControl`. No `handleMessage`, `message.type === "control"` chama `onControl(message.enabled === true)`. **Não** acrescentar nenhum `.send(` (o segundo envio é da T029). Fazer T013 passar e rodar `node --test "tests/js/*.test.js"`. Commitar: `feat: o socket pede o modo e ouve o quadro control`.
- [X] T019 [US2] Em `src/cidadolandia/web/terminal.html`, acrescentar à barra, depois de `#terminal-state`, `<span id="keyboard-state" role="status" tabindex="-1"></span>`, e, logo depois da barra, `<p id="embed-hint" hidden></p>`. Não tirar o `readonly-tag` nem o `aria-label` de hoje, e não acrescentar controles. Em `src/cidadolandia/web/terminal.js`: ler `link.embed` (já existe) e passar `mode: link.embed ? "view" : "control"` ao `openTerminalSocket`, mais `onControl`, que guarda o resultado em `keyboardModel.setControl(enabled ? "on" : "off")` (`createKeyboardModel` importado de `terminal-keyboard.js`, com `onChange` que por enquanto só grava o texto de `keyboardText(...)` em `#keyboard-state` e o estado em `document.body.dataset.keyboard`). Em `embed` com o controle ligado: mostrar `#embed-hint` com o texto `O controle está ligado: clique no terminal para abrir em tela cheia e digitar.`. Em tela cheia com o controle desligado: o estado `view-only` aparece em `#keyboard-state` e a `.readonly-tag` continua visível. Em `setState`, repassar o estado da conexão a `keyboardModel.setConnection(state)`. **Manter** no `terminal.js` tudo o que os testes de hoje conferem (`onTokenRejected`, `onRefused`, `banner.hidden`, `terminal.reset()`, `terminal.resize(columns, rows)`, `document.title = windowTitle(`, `window.opener = null` uma vez, `forgetOpener();` duas vezes, `disableStdin: true`). Fazer T014 passar e `.venv/bin/pytest tests/test_web_files.py tests/test_terminal_files.py` (os de hoje seguem verdes). Commitar: `feat: a aba mostra o estado do controle`.

**Checkpoint**: sem `--control-terminals` nada muda para quem usa a 005. Com ela, o servidor responde `control`, nenhuma tecla é aceita (todas fecham com 1008) e a aba mostra o estado certo. `pytest` e `node --test` verdes. Validar à mão com `curl` (quickstart, história 2) antes de seguir.

---

## Phase 4: User Story 1 - Digitar direto no terminal da aba (Priority: P1) 🎯 o objetivo

**Goal**: com as duas opções e o token aceito, o que se digita com o terminal em foco na aba de tela cheia vai à sessão, na ordem, e aparece no terminal. Sem caixa de comandos. O painel da pasta continua mudo.

**Independent Test**: com a visualização e o controle ligados, abrir a aba de uma sessão com um shell e outra com `vim`, clicar no terminal e digitar um comando, Enter, setas, Tab, Esc e Ctrl+C, e conferir que cada tecla tem o efeito de um terminal normal em até 1 s, e que o tamanho da sessão não muda.

### Tests for User Story 1 (escrever antes, ver falhar)

- [X] T020 [P] [US1] Em `tests/test_keyboard.py`, **acrescentar** os testes da entrega (`send_literal`, `KeyDelivery`, `PendingFull`), todos com o tmux falso e um relógio injetado (`FakeClock` do `conftest.py`) e o `asyncio.run`:
  - `send_literal(tmux, "api-dev", "ls\r")` chama o tmux com o argv **exatamente** `["-u", "send-keys", "-t", "=api-dev:", "-l", "--", "ls\r"]` (conferir pelo `fake_tmux_scenario.calls()`), devolve `True`, e o `typed()` é `["ls\r"]`. O mesmo com nome com espaço e acento (`"ação 1"`), e com texto que começa com `-`, com aspas, `$(x)`, crases, `;`, `Enter`, `C-c`, `kill-session` e quebra de linha: **um único argumento**, igual ao original. Sessão inexistente, código de saída diferente de 0, tempo esgotado (`send_delay` maior que o limite) e executável ausente devolvem `False`, **sem exceção**.
  - `KeyDelivery` entrega na ordem: três `put` seguidos antes de a tarefa rodar viram **um** envio com o texto junto; um texto de 20.000 `"🙂"` vira vários envios, cada um com no máximo 8.000 bytes, e a união é o original.
  - `put` que passaria de 200.000 caracteres pendentes levanta `PendingFull` e não guarda o texto.
  - a conferência da sessão (`still_listed`, uma função assíncrona injetada que conta as chamadas): duas entregas dentro de 1 s do relógio injetado chamam `still_listed` **uma** vez, e uma entrega 1,5 s depois chama de novo. Se `still_listed` devolve `False`, o lote **não** é enviado (`typed() == []`) e `on_failure` é chamado **uma** vez. Uma conferência `False` não é guardada: a próxima entrega confere de novo.
  - um pedaço que falha no meio de um lote: o resto do lote é descartado, `on_failure` é chamado uma vez, e o lote seguinte (outro `put`) é entregue normalmente. **Nada é reenviado.**
  - `caplog` em `DEBUG` depois de um sucesso e de uma falha: o texto entregue e o `stderr` do falso **não** aparecem em nenhum registro, e a falha registra só `tmux send-keys failed with exit code N` (ou o nome do tipo da exceção).
  - `test_only_keyboard_py_has_the_send_keys_verb`: nenhum arquivo de `src/cidadolandia/*.py` além de `keyboard.py` contém `send-keys`, e `keyboard.py` não contém `shell=True`, `os.system`, `subprocess.run`, `subprocess.Popen`, `kill-session`, `load-buffer`, `paste-buffer` nem `run-shell`.
  Rodar e ver falhar.
- [X] T021 [US1] Em `tests/test_terminal_control.py`, **acrescentar** os testes de entrega pelo WebSocket (`control_client`, `mode: "control"`, depois do `ready` e do quadro `control`):
  - `{"type":"input","data":"echo oi\r"}` chega à sessão: `typed()` termina com `["echo oi\r"]` (esperar com um laço curto de até 2 s, sem `sleep` fixo grande), e o servidor **não responde** nenhum quadro de eco ou de confirmação.
  - várias mensagens seguidas chegam **na ordem** (`"a"`, `"b"`, `"\x1b[A"`, `"\r"`, `"\x03"`): `"".join(typed())` é `"ab\x1b[A\r\x03"`.
  - texto com caracteres especiais, hífen no começo, `Enter`, `C-c`, acentos e emoji chega **igual** (um caso por linha).
  - duas conexões `control` na mesma sessão entregam as duas, e nada digitado numa chega à sessão de outro projeto.
  - mensagem inválida (`{"type":"input"}`, `{"type":"input","data":""}`, `data` com `\x00`, campo extra, `data` com 20.101 caracteres, texto que não é JSON, e uma mensagem **binária**): fecha com 1008, e `typed() == []`.
  - mais de 200.000 caracteres pendentes (uma sessão com `send_delay` de 5 s e 11 mensagens de 20.000): fecha com 1008.
  - o cliente de ver (`fake_tmux_scenario.attached()`) continua com `stdin == b""` e `-r` no argv, **mesmo com digitação**, e `ATTACH_ARGUMENTS` (copiar a lista do `test_terminal_stream.py`) continua sendo exatamente o argv do `attach`.
  - os verbos que o servidor pede ao tmux, depois de uma sessão de digitação, são só `-V`, `list-sessions`, `show-options`, `attach-session` e `send-keys`. Nenhum `kill-*`, `resize-*`, `select-*`, `detach-client`, `new-session`, `run-shell`, `load-buffer` nem `paste-buffer`. A lista de sessões do cenário não mudou.
  - com a digitação em andamento, um `POST /events` no mesmo servidor responde 204 e `GET /state` reflete o estado novo em até 2 s.
  - **a sessão sai do projeto** entre duas conferências (mudar o `path` da sessão no cenário para uma pasta de fora, esperar mais de 1 s com o relógio real e a fixture de `check_seconds` curto que o `test_terminal_stream.py` usa, copiando o padrão da fixture `watching_client`): as teclas seguintes **não** chegam (`typed()` não cresce) e a página recebe `input_failed`.
  Rodar e ver falhar.
- [X] T022 [P] [US1] Em `tests/test_real_tmux.py`, **acrescentar** testes que usam o tmux de verdade num servidor isolado (a fixture `real_server` de hoje, e `pytest.mark.skipif` que já está no módulo). Cada sessão roda `cat -v` ou `sleep` num painel, e o teste lê o resultado com `tmux capture-pane -p`. Chamar `cidadolandia.keyboard.send_literal(Tmux.find(), nome, texto)` com `asyncio.run`:
  - texto cheio de caracteres especiais e de nome de tecla (`-n Enter C-c kill-session $(x) \`y\` ;&|>"'\`) aparece igual no painel, e `ação ñ 🙂` também (a fixture já remove `LANG`/`LC_ALL`, e o `-u` é que garante isso);
  - `\x1b[A\x1b[B\x1b[C\x1b[D` e `\x1b[Z` chegam como `^[[A…` no `cat -v`;
  - `\x02d` (Ctrl+B, d) **não** solta nada: a sessão continua em `list-sessions` e o painel recebeu os dois bytes;
  - `\x03` (Ctrl+C) interrompe um `sleep 100` (o painel volta ao shell) numa sessão de shell;
  - a largura e a altura da janela são as mesmas antes e depois, e o `#{window_index}` e o `#{pane_index}` da sessão também;
  - uma entrega de 20.000 `"a"` (dois ou três pedaços) chega inteira ao painel (`cat > arquivo` e comparar o tamanho do arquivo depois de `\r\x04`; linha longa: use `stty -icanon` antes, ou leia pelo `capture-pane -J`);
  - sessão que não existe devolve `False`.
  Rodar e ver passar no que já dá (a função não existe: ver falhar na importação).
- [X] T023 [P] [US1] Em `tests/js/terminal-socket.test.js`, **acrescentar**: `sendInput(texto)` manda `{"type":"input","data":texto}` e devolve `true` **só se** o socket está aberto, o `ready` já chegou, o quadro `control` chegou com `enabled: true` **e** `mode` é `"control"`. Devolve `false` e **não envia** nada: antes do `ready`, antes do `control`, com `control` `false`, com `mode: "view"`, sem `mode`, depois do `stop()`, com o socket fechado, e **depois de uma queda** (`onclose` com 1006) até o novo `ready` mais o novo `control`. Depois da reconexão, `sendInput` volta a funcionar. Nada digitado durante a queda é enviado na reconexão (contar os `send` do socket falso). O `send` da abertura continua sendo um só por tentativa. Rodar e ver falhar.
- [X] T024 [US1] Em `tests/js/terminal-keyboard.test.js`, **acrescentar** (com um xterm falso que guarda os callbacks de `onData`, `attachCustomWheelEventHandler` e `attachCustomKeyEventHandler`, um `textarea` falso com `addEventListener`, uma janela falsa e um `send` falso) os testes de `bindKeyboard({ terminal, container, model, send, notify, win, doc })`, que devolve uma função `dispose`:
  - só o estado `typing` envia: com `model.setControl("on")`, `setConnection("live")` e `setFocused(true)`, `onData("ls\r")` chama `send("ls\r")`. Em **qualquer** outro estado (`unfocused`, `view-only`, `offline`, `ended`, `left`, `waiting`) `onData` não chama `send`, e ao voltar a `typing` o que foi digitado antes **não** é enviado (nenhuma fila).
  - `send` que devolve `false` chama `notify("input-failed")` uma vez.
  - `isTerminalReport(data)` (exportada) devolve `true` para um relatório de mouse **inteiro**: SGR (`\x1b[<0;10;5M` e `…m`), urxvt (`\x1b[32;10;5M`), X10 (`\x1b[M` mais 3 caracteres) e de foco (`\x1b[I`, `\x1b[O`); e `false` para `a`, `\r`, `\x1b[A`, `\x1b[1;5C`, `\x1b[Z`, `\x03`, `\x1b` e um texto como `ls \x1b[<0;10;5M` (junto de outra coisa). `onData` com um relatório inteiro não chama `send`.
  - o `bindKeyboard` registra `attachCustomWheelEventHandler` com uma função que devolve `false`.
  - **foco**: o evento `focus` do `textarea` faz `model.setFocused(true)` e `blur` faz `setFocused(false)`. **Nada é focado ao ligar** (o `focus()` do terminal falso não é chamado).
  - `dispose()` remove todos os ouvintes que o `bindKeyboard` registrou (contar `addEventListener` e `removeEventListener` iguais).
  Rodar e ver falhar.
- [X] T025 [US1] **(depende da T003: só com a aprovação do `test-changes.md`)** Em `tests/test_web_files.py`, aplicar as três mudanças de [test-changes.md](./test-changes.md), cada uma igual ou mais estrita que a de hoje:
  1. `test_the_socket_script_has_one_send_and_it_is_the_open_message` vira `test_the_socket_script_has_two_sends_the_open_message_and_the_input`: exatamente dois `.send(` em `terminal-socket.js`; o primeiro continua dentro de `socket.onopen = () => {` e com `type: "open"`; o segundo está dentro de uma função `sendInput`, com `type: "input"`, **depois** de conferir `controlEnabled` e o socket aberto; as funções exportadas continuam `eventForClose`, `nextTerminalState`, `openTerminalSocket` e `socketUrl`; o objeto devolvido por `openTerminalSocket` tem exatamente `stop` e `sendInput` e nenhum devolve o socket.
  2. `test_no_script_listens_to_what_the_user_types_or_pastes` mantém as 11 palavras proibidas em todos os scripts, com **uma** exceção nomeada: em `terminal-keyboard.js` são permitidas só `onData`, `keydown`, `paste` e `wheel` (o `onBinary`, `onKey`, `keypress`, `keyup`, `contenteditable`, `beforeinput` e `execCommand` seguem proibidos nele). A exceção do `main.js` (`keydown`, Enter e Espaço) continua. Acrescentar: `terminal-keyboard.js` é o **único** arquivo que cita `.paste(`, `attachCustomWheelEventHandler` e `attachCustomKeyEventHandler`.
  3. `test_the_terminal_script_makes_the_terminal_read_only`: em vez de `disableStdin: true`, exigir `disableStdin: !` (a página só deixa o xterm emitir dados quando o controle está ligado); `scrollback: 0`, `cursorBlink: false`, `cursorInactiveStyle: "block"` continuam exigidos. Acrescentar: o `terminal.js` não contém `onData`, não chama `sendInput` e só liga o teclado quando `document.body.dataset.mode === "full"`.
  Rodar e ver **falhar** (o código ainda é o de hoje). Não commitar sozinho: vai junto com a T028.

### Implementation for User Story 1

- [X] T026 [US1] Em `src/cidadolandia/keyboard.py`, acrescentar `PendingFull` (exceção), `send_literal(tmux, session_name, text)` e `KeyDelivery`:
  - `send_literal` chama `await tmux.run("-u", "send-keys", "-t", f"={session_name}:", "-l", "--", text)` e devolve `True` se o código for 0. `TimeoutError`, `OSError` ou código diferente de 0 registram com `logger.error("tmux send-keys failed with %s", ...)` **só** o tipo da exceção ou o `exit code N`, e devolvem `False`. Nunca registrar o texto nem o `stderr`. Não importar nada novo do projeto além do que já existe (o `Tmux` chega por parâmetro).
  - `KeyDelivery(tmux, session_name, still_listed, on_failure, clock=time.monotonic)` com `put(text)` (levanta `PendingFull` se passar de `MAX_PENDING_CHARS` e não guarda), e `async run()` (laço: espera o aviso de que há texto, junta tudo o que está pendente, esvazia a fila, entrega, e se a entrega devolve `False` chama `await on_failure()` uma vez). A entrega: confere a sessão (`still_listed()`, só se a última conferência verdadeira tem `VALIDATION_SECONDS` ou mais, usando o `clock`; `False` não é guardado), divide com `split_in_pieces` e envia **um pedaço por vez**, parando no primeiro que falhar.
  Fazer T020 passar. Commitar: `feat: entrega as teclas à sessão com send-keys`.
- [X] T027 [US1] Em `src/cidadolandia/terminal_api.py`:
  - `SessionWatch` ganha `still_listed()`: relê a lista e devolve `True` se a sessão ainda é do projeto (reaproveitar o que `read_size` já usa, sem a barra de status; `read_size` passa a usar o mesmo pedaço, sem mudar o que devolve).
  - em `stream_terminal`, com `access.control` e `fields["mode"] == "control"`, criar o `KeyDelivery(tmux, chosen.name, watch.still_listed, on_failure)` onde `on_failure` manda `{"type":"input_failed"}` (sem nenhum texto) pelo websocket, ignorando conexão já fechada (`close_quietly`-estilo, sem engolir outro erro). Passar o `delivery` a `serve_viewer` e a `keep_streaming` (parâmetro opcional `delivery=None`).
  - em `serve_viewer`, quando há `delivery`, iniciar a tarefa `delivery.run()` **uma vez**, antes do laço, e cancelá-la (e esperar o cancelamento) no `finally`, para valer pela conexão toda e não ser reiniciada quando a janela muda de tamanho. O que estiver na fila ao fechar **não** é entregue.
  - em `keep_streaming`, com `delivery`, trocar a tarefa `browser_spoke` por `read_keys(websocket, delivery)`: laço de `websocket.receive()`; desconexão devolve `False`; mensagem que não é texto, ou que `parse_input_message` recusa, ou `put` que levanta `PendingFull`, devolve `True` (o que já leva ao fechamento com 1008). Mensagem válida: `delivery.put(data)` e segue. Sem `delivery` (conexão `view`, sem `mode`, ou controle desligado), continua `browser_spoke`, e **qualquer** mensagem fecha com 1008, como hoje.
  Fazer T021 passar e rodar `.venv/bin/pytest tests/test_terminal_stream.py` (todos os de hoje verdes). Commitar: `feat: aceita input pelo websocket e entrega à sessão`.
- [X] T028 [US1] Em `src/cidadolandia/web/terminal-socket.js`, acrescentar `sendInput(text)` ao objeto devolvido por `openTerminalSocket` (que passa a ter exatamente `stop` e `sendInput`): usa uma variável `controlEnabled`, que é `true` só entre o quadro `control` com `enabled: true` e o próximo `onclose`/`stop()`, e só se `mode === "control"`; o `ready` precisa ter chegado (`state === "live"`). Se qualquer condição falha, devolve `false` sem enviar. Senão, `current.send(JSON.stringify({ type: "input", data: text }))` e devolve `true`. Esse é o **segundo e último** `.send(` do arquivo. Em `onclose` e em `stop()`, `controlEnabled = false`. Fazer T023 passar. Em `src/cidadolandia/web/terminal-keyboard.js`, acrescentar `isTerminalReport(data)` e `bindKeyboard` (T024), que registra: `terminal.onData` (descarta relatório inteiro; senão `send` só se `model.canSend()`; `send` falso chama `notify("input-failed")`), `terminal.attachCustomWheelEventHandler(() => false)`, `focus` e `blur` do `terminal.textarea` (`model.setFocused`), e devolve `dispose`. **Não** assinar `onBinary`. Nenhuma variável de módulo guarda texto digitado. Fazer T024 passar. Em `src/cidadolandia/web/terminal.js`: `createTerminal` passa `disableStdin: !keyboardModel.isControlOn()` (acrescentar `isControlOn()` ao modelo: `control === "on"`); `onControl` também atualiza `terminal.options.disableStdin = !(enabled)` e, só em `data-mode="full"` e com o controle ligado, chama `bindKeyboard` (guardando o `dispose`, e chamando-o em `disposeTerminal` e antes de religar), com `send: (text) => socket.sendInput(text)`; `terminal.textarea.tabIndex = -1` só quando o controle **não** está ligado (com ele, volta a `0`). O `ready` cria um terminal novo e o `control` chega logo depois, então o `bindKeyboard` também roda depois de cada novo `ready` que já tenha `control` ligado. **Manter** tudo o que os testes de hoje exigem do `terminal.js` (ver T019). Fazer a T025 passar. Rodar `.venv/bin/pytest`, `node --test "tests/js/*.test.js"`, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .`. Commitar: `feat: o terminal da aba envia o que se digita` (inclui os testes da T025).
- [X] T029 [US1] Executar a primeira conferência de verdade, com o tmux desta máquina: subir `.venv/bin/python -m cidadolandia --config cidadolandia.toml --view-terminals --control-terminals` num terminal à parte (por `run_in_background`, e **parar só esse processo** depois), abrir duas sessões do tmux numa pasta de projeto cadastrada, e conferir, **sem navegador**, com um cliente de WebSocket em Python (o pacote `websockets`, em `.venv`) que abre com `mode: "control"`, manda `{"type":"input","data":"echo oi\r"}` e lê a saída em até **1 s**: o texto `oi` aparece na saída do terminal e na sessão (`tmux capture-pane -p -t =<nome>:`). Não gravar esse script no projeto. Dizer ao usuário o que foi visto e o que **falta** conferir num navegador (quickstart, história 1).

**Checkpoint**: digitar funciona de ponta a ponta com teclado simulado. Falta a tela dizer onde se digita (US3) e a conferência de privacidade (US4) antes de ser usado.

---

## Phase 5: User Story 3 - Saber com clareza onde estou digitando (Priority: P1)

**Goal**: a aba mostra, num lugar fixo, o projeto e a sessão, e um estado do teclado com texto próprio e destaque que não depende de cor.

**Independent Test**: abrir duas abas de sessões diferentes, conferir que cada uma mostra o seu `projeto · sessão` na barra e no título, que só a que está em foco diz `Digitando`, e que o destaque contínuo aparece só nesse estado.

### Tests for User Story 3 (escrever antes, ver falhar)

- [X] T030 [P] [US3] Em `tests/test_terminal_files.py` e em `tests/test_web_files.py`, **acrescentar** (sem mudar os de hoje): `terminal.css` tem a regra `body[data-keyboard="typing"] #terminal` com `outline` contendo `solid` e `4px`, e **nenhuma** das cores de `FOUR_STATE_COLORS` em nenhuma regra `data-keyboard`; as regras de `data-keyboard` não usam `animation`, `transition` nem `@keyframes`; `terminal.css` tem uma regra para `body[data-keyboard="typing"] #keyboard-state` com `font-weight: 700`; `#keyboard-state` e `#terminal-name` estão na barra (`#terminal-bar`), e `body[data-mode="full"]` continua `display: flex` com `flex-direction: column` (a barra não rola, só o terminal); `terminal.css` tem a regra `body[data-mode="embed"] #keyboard-state` com `display: none`; os textos de `keyboardText` estão todos em português e nenhum tem `/Users/`, `/home/` nem `~`. Rodar e ver falhar.
- [X] T031 [US3] Em `tests/js/terminal-keyboard.test.js`, **acrescentar**: `renderKeyboard({ state, project, session, elements })` (exportada) escreve em `elements.keyboardState.textContent` o `keyboardText(...)`, põe `body.dataset.keyboard = state`, esconde a `.readonly-tag` (`hidden = true`) em todos os estados **exceto** `view-only` (onde ela fica visível) e `waiting`, e troca o `aria-label` do terminal para `Terminal da sessão <sessão> do projeto <projeto>` e, em `typing` e `unfocused`, acrescenta ` Aperte Shift+Esc para sair.` Para dois projetos e duas sessões diferentes, o texto muda de acordo, e em **qualquer** estado o texto gravado contém o projeto e a sessão. Usar elementos falsos. Rodar e ver falhar.
- [X] T032 [US3] **(depende da T003)** Em `tests/test_web_files.py`, acrescentar `"terminal-keyboard.js"` à lista `SCRIPTS` e, em `tests/test_privacy.py`, `"/terminal-keyboard.js"` à lista de caminhos, sem tirar nada. Rodar `.venv/bin/pytest tests/test_web_files.py tests/test_privacy.py` (verdes: o arquivo já existe e cumpre as regras). Commitar junto com a T034.

### Implementation for User Story 3

- [X] T033 [US3] Em `src/cidadolandia/web/terminal-keyboard.js`, acrescentar `renderKeyboard` (T031). Em `src/cidadolandia/web/terminal.js`, usá-la no `onChange` do modelo (trocando o que a T019 fez de provisório), e chamar de novo quando o projeto ou a sessão mudam (`start`). Em `src/cidadolandia/web/terminal.html`, o `#terminal` continua com `role="region"` e `aria-label="Terminal, somente leitura"` (o texto estático que o teste de hoje exige) e o script o troca. Fazer T031 passar.
- [X] T034 [US3] Em `src/cidadolandia/web/terminal.css`, acrescentar (comentários em minúsculas): `body[data-keyboard="typing"] #terminal { outline: 4px solid #ffffff; outline-offset: -4px; }`, `body[data-keyboard="typing"] #keyboard-state { font-weight: 700; }`, e para `#keyboard-state` um estilo de base (`padding: 0.125rem 0.5rem; border: 1px solid #111827; border-radius: 0.375rem; overflow-wrap: anywhere;`), sem cor de estado de projeto e sem animação. Acrescentar também `body[data-mode="embed"] #keyboard-state { display: none; }`, junto da regra que já esconde `#terminal-name` no quadro. Os estados `offline`, `ended` e `left` reaproveitam o tracejado e o contorno duplo que `body[data-state="stale"]` e `body[data-state="ended"]` já dão (o `left` também põe `data-state="ended"`, na T049; por enquanto só `offline` e `ended`). Fazer T030 passar. Rodar `.venv/bin/pytest`, `node --test "tests/js/*.test.js"`, `ruff`. Commitar: `feat: a aba mostra onde se digita` (com a T032).

**Checkpoint**: a aba diz, em texto e em contorno, onde o teclado está indo. Conferir à mão com duas abas (quickstart, história 3).

---

## Phase 6: User Story 4 - O que digito não é gravado (Priority: P1)

**Goal**: provar que o que se digita e cola, e o token, não vão a disco, log, navegador, resposta nem aviso, nem com falhas no meio.

**Independent Test**: digitar e colar um marcador conhecido, com falhas provocadas, e procurá-lo em todo lugar.

### Tests for User Story 4 (escrever antes; se algum falhar, o código vaza e deve ser corrigido)

- [X] T035 [P] [US4] Em `tests/test_terminal_privacy.py`, **acrescentar** (seguir o padrão do teste de hoje do marcador, com `caplog` em `DEBUG`, `capsys`, `tmp_path` e a pasta de trabalho varridos, e `repr` do estado do servidor), com o `control_client` e o marcador `MARCADOR-DIGITADO-NAO-GRAVAR` mais um token falso: digitar e colar o marcador (em mensagens separadas e numa só), com **uma sessão que falha** (`send_failure`), com **uma sessão que some** no meio, e fechando a conexão com texto ainda na fila. O marcador e o token **não** aparecem em: nenhum arquivo gravado, `caplog`, `capsys`, nenhuma resposta HTTP, nenhum quadro de texto nem binário que o servidor mandou (o `input_failed` não tem texto), nem no `repr` do `TerminalAccess` e do `KeyDelivery`. A única exceção é a linha do token da tela do servidor, lida pelo `write` que o teste injeta. Acrescentar `test_the_typed_text_is_never_sent_back`: nenhum quadro do servidor, depois de um `input`, contém o texto enviado.
- [X] T036 [P] [US4] Em `tests/test_web_files.py`, **acrescentar** `test_the_keyboard_script_keeps_nothing`: `terminal-keyboard.js` não contém `localStorage`, `sessionStorage`, `document.cookie`, `history.`, `console.`, `innerHTML`, `location`, nem `JSON.stringify` (quem serializa é o socket); nenhuma variável no escopo do módulo (`let` ou `var` fora de função) guarda texto digitado (conferir que não há `let`/`var` no nível do arquivo, só `const` de constantes). Rodar. Em `tests/js/terminal-keyboard.test.js`, acrescentar: depois de uma sequência de `onData` em estados diferentes, o único chamado a `send` é o dos de `typing`, e nenhum texto fica em nenhum campo do modelo (`Object.values` do modelo e do estado não contêm o texto).

### Implementation for User Story 4

- [X] T037 [US4] Rodar `.venv/bin/pytest tests/test_terminal_privacy.py tests/test_web_files.py` e `node --test "tests/js/*.test.js"`. **Se algo falhar, corrigir o código** (um log, um `repr`, uma mensagem que repete o texto), nunca o teste, e dizer ao usuário o que vazava. Se tudo passar de primeira, dizer isso (a privacidade vem do desenho: `keyboard.py` não registra texto). Commitar: `test: confere que o que se digita nunca é gravado`.

**Checkpoint (fim do MVP técnico)**: as quatro P1 prontas e verdes. Antes de entregar, fazer a conferência manual do quickstart (histórias 1 a 4) num navegador, **e** a US6 abaixo (sem ela não se sai do terminal pelo teclado).

---

## Phase 7: User Story 5 - Colar e digitar qualquer texto sem surpresa (Priority: P2)

**Goal**: colar texto de uma ou várias linhas chega inteiro e na ordem, sem ser interpretado; acima do limite é recusado inteiro; caracteres de controle invisíveis são descartados.

**Independent Test**: colar um texto de várias linhas, um cheio de caracteres especiais, um de 20.000 caracteres e um de 20.001, e um com `Esc` escondido.

### Tests for User Story 5 (escrever antes, ver falhar)

- [X] T038 [P] [US5] Em `tests/js/terminal-keyboard.test.js`, **acrescentar**: `cleanPaste(text)` (exportada) remove os caracteres das faixas `U+0000–0008`, `U+000B`, `U+000C`, `U+000E–001F` e `U+007F–009F` e **mantém** `\t`, `\n`, `\r`, acentos, emoji e todo o resto (testar `"ls\x1b[201~; echo X"` → `"ls[201~; echo X"`, `"a\tb\nc\r\nd"` igual, e `"\x00\x07\x7f\x9f"` → `""`); `PASTE_MAX_CHARS === 20000`; o `bindKeyboard` registra um ouvinte de `paste` no `container` (fase de captura) que: chama `preventDefault` e `stopPropagation`; com texto de mais de 20.000 caracteres chama `notify("paste-too-large")` e **não** chama `terminal.paste`; com texto dentro do limite chama `terminal.paste(cleanPaste(texto))` uma vez; só age em `typing` (nos outros estados cancela o evento e **não** cola nem avisa); e com 20.000 caracteres exatos cola. `onData` com o texto colado (já com `\r` no lugar de `\n`, e as marcas `\x1b[200~` e `\x1b[201~` de colagem protegida em volta) é enviado inteiro por `send`, e **não** é tomado por relatório (`isTerminalReport` falso). Rodar e ver falhar.
- [X] T039 [P] [US5] Em `tests/test_terminal_control.py`, **acrescentar**: uma mensagem `input` de 20.100 caracteres (`"a"` e também `"🙂"`) chega inteira (`"".join(typed())` igual ao original) e **em vários envios** de até 8.000 bytes cada (`len(typed()) >= 2`, cada um com `len(x.encode()) <= 8000`); texto de várias linhas (`"a\rb\rc\r"`) chega igual; texto com `$(…)`, aspas, crase, `;`, `&&`, `|`, `>`, barras invertidas, hífen no começo e as palavras `Enter`, `C-c` e `kill-session` chega **igual**, sem nenhum outro verbo no log do tmux falso além dos esperados. Rodar (devem passar com o código da US1: se falhar, corrigir o código).
- [X] T040 [P] [US5] Em `tests/test_web_files.py`, **acrescentar** o texto do aviso de colagem grande em português exatamente como em [contracts/control-screen.md](./contracts/control-screen.md): `Texto grande demais para colar (mais de 20.000 caracteres). Nada foi enviado.` e o de falha de envio `Não foi possível enviar o que você digitou à sessão. Nada foi reenviado.` em `terminal-keyboard.js`. Rodar e ver falhar.

### Implementation for User Story 5

- [X] T041 [US5] Em `src/cidadolandia/web/terminal-keyboard.js`: exportar `PASTE_MAX_CHARS = 20000`, `cleanPaste` e `KEYBOARD_NOTICES` (os dois textos de T040, indexados por `"paste-too-large"` e `"input-failed"`). No `bindKeyboard`, registrar o ouvinte de `paste` no `container` na fase de captura (`{ capture: true }`) como descrito na T038, e removê-lo no `dispose`. Em `src/cidadolandia/web/terminal.js`, `notify` mostra o texto de `KEYBOARD_NOTICES[tipo]` em `#terminal-message` (que já é `role="status"`) e o esconde no próximo envio bem-sucedido. Fazer T038 e T040 passarem; `.venv/bin/pytest`, `node --test`, `ruff`. Commitar: `feat: colar texto no terminal da aba`.

**Checkpoint**: colar funciona e é limitado. Conferir à mão (quickstart, história 5 e seção 4, item 3).

---

## Phase 8: User Story 6 - Entrar e sair do terminal sem ficar preso (Priority: P2)

**Goal**: digitar só começa com o terminal em foco, Shift+Esc o tira, Tab e Esc vão à sessão, e a janela ou aba que perde o foco também o tira.

**Independent Test**: abrir a aba, digitar sem clicar (nada chega), clicar e digitar (chega), Shift+Esc (sai, nada chega), Tab e Esc (chegam), trocar de aba e voltar (sem foco).

### Tests for User Story 6 (escrever antes, ver falhar)

- [X] T042 [US6] Em `tests/js/terminal-keyboard.test.js`, **acrescentar**: `EXIT_KEY` (exportada) descreve Shift+Esc e `isExitKey(event)` é verdadeira só para `{ key: "Escape", shiftKey: true, ctrlKey: false, altKey: false, metaKey: false }` num `keydown`; é falsa para Esc sozinho, Shift+Tab, Ctrl+Shift+Esc e `keyup`. O manipulador de `attachCustomKeyEventHandler` registrado pelo `bindKeyboard`: para Shift+Esc em `keydown`, chama `terminal.blur()` (o terminal falso conta), move o foco para `elements.keyboardState` (uma função `focusStatus` recebida por parâmetro), `model.setFocused(false)`, **não** chama `send` e devolve `false`; para Tab, Esc, Enter, setas, Ctrl+C e qualquer outra tecla devolve `true` (o xterm segue, e a tecla vai por `onData`) e **não** tira o foco. `win` com `blur` (a janela perdeu o foco) e `doc` com `visibilitychange` e `visibilityState === "hidden"` chamam `terminal.blur()` e `model.setFocused(false)`; ao voltar (`focus` da janela, `visible`), o estado continua `unfocused` e **nada** é enviado até um novo `focus` do `textarea`. Clique fora (o `blur` do `textarea`) tira o foco. Digitar no campo do token (um `input` fora do terminal: o `onData` do xterm não é chamado, porque o evento não vem do `textarea`) nunca chama `send`: testar que `bindKeyboard` só ouve `terminal.onData` e o `textarea` do terminal. Rodar e ver falhar.
- [X] T043 [P] [US6] Em `tests/test_terminal_files.py`, **acrescentar**: `terminal.html` continua com o `form#token-form` e o `input#token-input` **fora** de `#terminal`, e `#keyboard-state` tem `tabindex="-1"` (já da T014). Em `tests/test_web_files.py`, acrescentar: o texto `Shift+Esc` aparece em `terminal-keyboard.js` nos textos de `typing` e `unfocused`. Rodar e ver falhar o que depende da T044.

### Implementation for User Story 6

- [X] T044 [US6] Em `src/cidadolandia/web/terminal-keyboard.js`: exportar `EXIT_KEY` e `isExitKey`. No `bindKeyboard`, registrar `terminal.attachCustomKeyEventHandler` (T042), `win.addEventListener("blur", …)` e `doc.addEventListener("visibilitychange", …)`, e remover tudo no `dispose`. O foco do estado vai para `#keyboard-state` por `focusStatus`, que o `terminal.js` passa (`() => keyboardStateElement.focus()`). Em `terminal.js`, passar `win: window`, `doc: document` e `focusStatus`. Fazer T042 e T043 passarem. Rodar `.venv/bin/pytest`, `node --test`, `ruff`. Commitar: `feat: sair do terminal da aba com Shift+Esc`.

**Checkpoint**: com US1 a US6, o MVP pode ser usado. Rodar a conferência manual do quickstart (histórias 1 a 6 e a seção 4) com um navegador, e **registrar o resultado** na T055.

---

## Phase 9: User Story 7 - Sem sessão e sem conexão, nada é digitado às cegas (Priority: P2)

**Goal**: sessão encerrada, sessão fora do projeto, conexão perdida, token trocado e falha de envio param o envio, avisam, e nada é guardado nem reenviado.

**Independent Test**: com o terminal em foco, encerrar a sessão, mudá-la de pasta, derrubar e religar o servidor, e trocar o token; em cada caso, digitar e conferir o aviso e que nada chega depois.

### Tests for User Story 7 (escrever antes, ver falhar)

- [X] T045 [P] [US7] Em `tests/test_terminal_control.py`, **acrescentar** (com a fixture de `check_seconds` curto do padrão `watching_client`, adaptada para o controle: `add_terminal_routes(app, config, control_access, Tmux(str(fake_tmux)), check_seconds=0.2)`):
  - a sessão **some** do tmux (`remove_session`): chega `{"type":"ended"}` e a conexão fecha com 1000, em até 2 s, como na 005; teclas enviadas depois não chegam (`typed()` não cresce).
  - a sessão **sai da pasta do projeto** mas ainda existe (`update_session(name, path=<pasta de fora>)`): com `mode`, chega `{"type":"left"}` e fecha com 1000. **Sem** `mode`, chega `{"type":"ended"}` (a 005 não muda).
  - `input_failed` por sessão que falha (`send_failure`): chega uma vez por lote perdido, **sem texto**, a conexão continua aberta e o próximo `input` (depois de tirar a falha do cenário) é entregue; o lote que falhou **não** é reenviado (`typed()` não o tem).
  - **fechar a conexão com teclas na fila** (uma sessão com `send_delay` de 1 s, três `input`, fechar logo depois): as que ainda não saíram **não** são entregues depois (esperar 2 s e conferir `typed()`).
  - uma conexão que reabre (nova conexão para a mesma sessão) **não** recebe nada do que a anterior digitou.
  - o servidor é reiniciado com outro token (nova `TerminalAccess`): a reconexão do cliente antigo fecha com 4401, e `input` vindo de uma conexão que não abriu com o token novo nunca chega (`typed()` vazio).
  - o estado das pastas continua atualizando em até 2 s durante tudo isso.
  Rodar e ver falhar (`left` ainda não existe; o resto deve passar com a US1).
- [X] T046 [P] [US7] Em `tests/js/terminal-socket.test.js`, **acrescentar**: `{"type":"left"}` chama `onLeft()` e leva o estado a `"left"`, que é **final** (nenhum `dropped`, `retry` nem `ready` o tira de lá, como `ended` e `refused`), e um `onclose` com 1000 depois **não** chama `onEnded` (o fim certo é `left`); `nextTerminalState("left", …)` devolve `"left"` para todo evento; `{"type":"input_failed"}` chama `onInputFailed()` e **não** muda o estado; nenhum dos dois chama `send`. Os testes de `ended` de hoje continuam como estão. Rodar e ver falhar.
- [X] T047 [P] [US7] Em `tests/js/terminal-keyboard.test.js`, **acrescentar**: com o modelo em `setConnection("left")` o estado é `"left"` e `onData` não envia; `setConnection("stale")` → `"offline"`: o que se digita não é enviado, **e depois de `setConnection("live")` + `setControl("on")` + `setFocused(true)` nada do que foi digitado durante a queda sai** (contar `send`). Com `setConnection("needs-token")` e depois `setConnection("refused")` o estado é `"waiting"` e `onData` não envia; depois de `setConnection("live")` com o token novo, `setControl("on")` e `setFocused(true)`, só o que for digitado **depois** é enviado, e nada do digitado enquanto o token estava inválido. Rodar. Em `tests/test_terminal_files.py`, acrescentar: a regra de `terminal.css` para `body[data-state="ended"]` também cobre `left` (o `terminal.js` põe `data-state` em `ended` quando o estado da conexão é `left`; testar o texto `left: ` em `STATE_TEXTS` do `terminal.js` com o valor `"Fora do projeto"`). Rodar e ver falhar.

### Implementation for User Story 7

- [X] T048 [US7] Em `src/cidadolandia/terminal_api.py`: `SessionWatch.wait_for_a_change` continua devolvendo `None` quando a sessão acabou (duas leituras sem ela), e ganha `end_reason()`: relê **uma** vez a lista do tmux e devolve `"left"` se o nome da sessão ainda existe na lista **inteira** (não só do projeto), senão `"ended"`. `end_the_session(websocket, reason)` manda `{"type": reason}` e fecha com 1000, mas **só** manda `"left"` se a conexão abriu com `mode` (senão manda `"ended"`, como hoje). Passar o `announce` (T017) até lá. Se a leitura de `end_reason` falhar, vale `"ended"`. Fazer T045 passar e rodar `.venv/bin/pytest tests/test_terminal_stream.py` (os de hoje verdes). Commitar: `feat: distingue sessão encerrada de fora do projeto`.
- [X] T049 [US7] Em `src/cidadolandia/web/terminal-socket.js`: `nextTerminalState` trata `"left"` como estado final (junto de `ended` e `refused`), acrescentar o evento `"left"` e `onLeft`, `onInputFailed`; `handleMessage` trata `left` (`moveTo("left")`, `onLeft()`) e `input_failed` (`onInputFailed()`); `finish()` não chama `onEnded` quando o estado é `left`. Em `src/cidadolandia/web/terminal.js`: `STATE_TEXTS.left = "Fora do projeto"`, `setState("left")` põe `document.body.dataset.state = "ended"` (para o contorno duplo de hoje valer), mas o modelo do teclado recebe `"left"`; `onInputFailed` chama `notify("input-failed")`. Fazer T046 e T047 passarem. Rodar `.venv/bin/pytest`, `node --test`, `ruff`. Commitar: `feat: a aba mostra sessão fora do projeto e envio que falhou`.

**Checkpoint**: todas as histórias prontas e verdes.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: regras do projeto, specs que esta feature substitui, a conferência de verdade e a lista final

- [X] T050 [P] Em `CLAUDE.md`, atualizar **só** o que a feature muda (sem reescrever o resto): na seção `Comandos`, depois de "Rodar com os terminais", acrescentar `- Rodar com o controle (digitar na aba do terminal): acrescente \`--control-terminals\` a \`--view-terminals\`. Sozinha, ela não faz nada`; em `Regras do projeto`, trocar "Ver os painéis do tmux e controlá-los são opções separadas, e as duas vêm desligadas por padrão. Ver liga só com `--view-terminals`, e a visualização é somente leitura (`tmux attach -r`)." por o mesmo texto mais: "Controlar liga só com `--control-terminals` (e exige `--view-terminals`). Só a aba de tela cheia digita, com o terminal em foco: o texto vai ao tmux por `send-keys -l`, em `keyboard.py`, e a visualização continua somente leitura (`tmux attach -r`). O painel da pasta nunca envia nada."; e em "Todo pedido de terminal leva token…" acrescentar "(o controle usa o mesmo token)". Acrescentar "o que se digita" à regra "Conteúdo de terminal e o token nunca são gravados em disco nem em log". Comentários nos arquivos em minúsculas. Conferir com `git diff CLAUDE.md`. Commitar: `docs: regras do projeto sobre o controle do terminal`.
- [X] T051 [P] Em `specs/005-terminal-ao-vivo/spec.md`, logo depois da linha `**Input**`, acrescentar o parágrafo `**Atualização (feature 006)**: a feature 006 (\`specs/006-digitar-no-terminal\`) substitui, só para a aba de tela cheia com a visualização e o controle ligados e o token aceito, a história 4 e os requisitos FR-010, FR-018, FR-019, FR-020 e FR-035 e o SC-004 desta spec. O painel da pasta continua só para ver, e o mouse nunca chega à sessão.` Em `specs/004-tela-pastas/spec.md`, no mesmo ponto onde a 005 já anota o que substitui da 004, acrescentar uma linha apontando para a 006. Conferir com `git diff`. Commitar: `docs: marca o que a 006 substitui na 005 e na 004`.
- [X] T052 Em `tests/test_terminal_uvicorn.py`, **acrescentar** (sem mudar os de hoje; usar a mesma fixture `running_server`, adaptada para subir com `build_server_config(config, app, control=True)` e um `TerminalAccess` com `control=True`) os testes do controle com o Uvicorn e a biblioteca `websockets` de verdade, porque o `TestClient` ignora `ws_max_size`: (1) um `input` de 20.100 caracteres chega à sessão inteiro (`typed()`); (2) uma mensagem de mais de 131072 bytes fecha com 1009 e nada é entregue; (3) com o controle **desligado**, a mesma conexão continua fechando com 1009 acima de 2048 bytes (o limite de hoje); (4) uma digitação com `send_failure` no cenário recebe `input_failed` sem derrubar o fluxo da tela (continuam chegando quadros binários); (5) fechar a conexão com teclas na fila não as entrega depois. Rodar e ver passar (o código das fases 3 a 9 já existe). Se (1) falhar, o `ws_max_size` não está chegando ao Uvicorn: corrigir `build_server_config`, nunca o teste. Commitar: `test: confere o controle com o Uvicorn de verdade`.
- [X] T053 Rodar tudo e **mostrar o resultado ao usuário**: `.venv/bin/pytest` (484 mais os novos, todos verdes), `node --test "tests/js/*.test.js"` (243 mais os novos), `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .`. Conferir `git diff main --stat -- tests/` e que **só** `tests/test_web_files.py`, `tests/test_privacy.py` (1 caminho) e os arquivos de testes novos ou só acrescidos (`test_main.py`, `test_terminal_access.py`, `test_terminal_privacy.py`, `test_terminal_files.py`, `test_real_tmux.py`, `fake_tmux.py`, `conftest.py`, `tests/js/terminal-socket.test.js`) mudaram, e que nenhuma linha de asserção de teste existente foi apagada fora das três trocas de [test-changes.md](./test-changes.md) (`git diff main -- tests/ | grep '^-' | grep -v '^---'` e explicar cada linha). Conferir o `test_package_data.py` (o arquivo novo de `web/` entra no pacote).
- [ ] T054 Conferência com tmux de verdade e navegador, **quickstart seções 2 a 4**, nesta máquina (tmux 3.8a). A parte de servidor, de `curl` e de tmux o assistente faz e anota; a parte de navegador (roda do mouse, mouse do tmux, colagem protegida, Shift+Esc, foco ao voltar à aba, Cmd+T) **pede ao usuário**, que roda o servidor e confere. Só marcar como feito o que foi visto. O SC-002 (o que se digita aparece no terminal em até 1 s) só se confirma aqui, com o tmux real e o navegador: medir e anotar o tempo. Se algo contradisser o plano (por exemplo, o Shift+Esc ser tomado por um navegador), ajustar a função pequena responsável (`EXIT_KEY`, o filtro de `isTerminalReport`), atualizar o contrato e os testes juntos, e dizer ao usuário.
- [X] T055 Em `specs/006-digitar-no-terminal/checklists/requirements.md`, acrescentar a seção `## Cobertura` com uma tabela (história, o que foi conferido, como: teste automático, tmux real ou navegador, e o resultado), como a da 005, **só** com o que foi realmente conferido e, abaixo, o que **falta** conferir (Chrome, Safari, Firefox, leitor de tela, Windows e Linux, um tmux entre 3.2 e 3.7). Marcar todas as tarefas desta lista como feitas. Commitar: `docs: registra a cobertura da feature 006`.
- [ ] T056 Dizer ao usuário o que foi feito e o que falta, e que o próximo passo é rodar `/speckit-analyze` e abrir o pull request para revisão do mantenedor (constituição, princípio V). **Não** mesclar nem abrir o pull request sem ele pedir.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Fase 1)**: sem dependências. T003 (aprovação) libera T025 e T032.
- **Foundational (Fase 2)**: depende de T001. **Bloqueia todas as histórias.**
- **US2 (Fase 3)** → **US1 (Fase 4)** → **US3 (Fase 5)** → **US4 (Fase 6)**. US1 precisa do `mode`, do `control` e do `TerminalAccess.control` da US2. US3 precisa do `sendInput`/modelo da US1 para ter estado real. US4 só confere o que US1 e US3 fizeram.
- **US5 (Fase 7)** depende da US1 (o `bindKeyboard` e a entrega). **US6 (Fase 8)** depende da US1 e da US3 (o `focusStatus` e o estado). **US7 (Fase 9)** depende da US1 (entrega) e da US2 (`announce`).
- **Polish (Fase 10)** depende de tudo que for entregue.

### Dentro de cada história

- Os testes são escritos e **vistos falhando** antes do código. Os commits vão junto com o código que os faz passar, e um commit por mudança lógica.
- Servidor antes da página só quando a página depende do quadro novo (T017 antes de T019).

### Parallel Opportunities

```text
Fase 2:  T004 [P] + T006 [P] + T007 [P] + T008 [P]   (T005 depois de T004; T009 depois de T008)
Fase 3:  T010 [P] + T011 [P] + T013 [P] + T014 [P]   (testes; depois T015 → T016, T017, T018 → T019; T012 espera T007)
Fase 4:  T020 [P] + T022 [P] + T023 [P]               (T021 espera T007; T024 e T025 em arquivos diferentes dos outros)
Fase 7:  T038 [P] + T039 [P] + T040 [P]
Fase 9:  T045 [P] + T046 [P] + T047 [P]
Fase 10: T050 [P] + T051 [P]
```

Dois blocos independentes dentro das fases 3, 4 e 9: **servidor** (`terminals.py`, `__main__.py`, `terminal_api.py`, `keyboard.py`) e **página** (`terminal-socket.js`, `terminal-keyboard.js`, `terminal.js`, `terminal.css`). Eles só se encontram no protocolo de [contracts/control-api.md](./contracts/control-api.md).

---

## Implementation Strategy

### MVP primeiro

1. Fases 1 e 2 (Setup e Foundational).
2. Fase 3 (US2): a base de segurança. Parar e validar com `curl` (quickstart, história 2).
3. Fase 4 (US1): digitar. Parar e validar com o cliente de WebSocket da T029 e com o tmux real.
4. Fases 5 e 6 (US3 e US4): onde se digita e nada gravado.
5. Fase 8 (US6): sair do terminal. **Só aqui o MVP pode ser usado**, depois da conferência manual do quickstart.

### Entrega incremental

Depois do MVP: US5 (colar), US7 (sem sessão e sem conexão), e o Polish. Cada fase deixa os testes verdes e tem commits de uma linha.

### O que pode dar errado, e o que fazer

- **Um comportamento do tmux real contraria o plano** (por exemplo, um limite de tamanho diferente do medido, ou `send-keys -l` tratando um byte de controle de outro jeito num tmux entre 3.2 e 3.7): ajustar a função pequena responsável (`PIECE_BYTES`, `split_in_pieces`, os argumentos de `send_literal`), atualizar o contrato e o tmux falso juntos, e dizer ao usuário. Nunca enfraquecer um teste.
- **O xterm.js se comportar no navegador de modo diferente do lido em `xterm.mjs`** (roda, mouse, colagem): corrigir o `bindKeyboard`, com teste, e dizer ao usuário. Os pontos que só o navegador mostra estão na seção 4 do quickstart.
- **Shift+Esc tomado por um navegador ou sistema**: trocar a constante `EXIT_KEY` e o texto, com teste, e dizer ao usuário.
- **Um teste de hoje não couber na lista de [test-changes.md](./test-changes.md)**: parar e perguntar, sem mexer nele. Se `test_terminal_stream.py`, `test_tmux.py` ou `terminal-link.test.js` falharem, é defeito do código novo.
- **Uma conferência da sessão a cada segundo atrasar a digitação**: medir antes de mudar `VALIDATION_SECONDS`, e dizer ao usuário.

---

## Notes

- `[P]` = arquivos diferentes, sem dependência de tarefa incompleta.
- `[Story]` liga a tarefa à história da spec. Setup, Foundational e Polish não têm.
- Cada história é verificável sozinha, com o tmux falso nos testes e o tmux de verdade no quickstart.
- Esta lista **não altera nenhum teste existente** antes da aprovação (T003). As únicas mudanças em testes de hoje são as da T025 (3 testes) e da T032 (2 listas), conforme [test-changes.md](./test-changes.md).
