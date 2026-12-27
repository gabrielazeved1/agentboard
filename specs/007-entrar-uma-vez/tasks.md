---

description: "Lista de tarefas: entrar uma vez com o token"
---

# Tasks: Entrar uma vez com o token

**Input**: documentos de design em `specs/007-entrar-uma-vez/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md),
[contracts/access-api.md](./contracts/access-api.md), [contracts/access-screen.md](./contracts/access-screen.md),
[test-changes.md](./test-changes.md), [quickstart.md](./quickstart.md)

**Tests**: obrigatórios. A constituição (princípio I) exige teste em toda feature. Em cada história, os testes são escritos antes da
implementação e DEVEM ser vistos falhando primeiro. Python: `.venv/bin/pytest`. Tela: `node --test "tests/js/*.test.js"`. Ponto de partida
(branch `chore/renomear-agentboard`, 2026-12-27): `pytest` 672 passam, `node --test` 323 passam, `ruff check` e `ruff format --check` limpos.

**Organization**: tarefas por história da spec, na ordem de dependência: **US1** (entrar uma vez, que é a troca de credencial) → **US2**
(o acesso continua seguro) → **US3** (Sair) → **US4** (vencido ou reiniciado). **O MVP é as fases 1 a 4 (US1 e US2)**: a US1 sozinha já
troca a credencial, mas só com a US2 a trava, o limite e a origem de outra porta estão provados.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência de tarefa incompleta)
- **[Story]**: história da spec (US1 a US4). Setup, Foundational e Polish não têm
- Todos os caminhos são relativos à raiz do repositório. Comandos usam `.venv/bin/pytest` e `.venv/bin/ruff`
- **Nenhuma dependência nova.** Nada de `package.json`. Só Starlette/FastAPI (`Response.set_cookie`), `hashlib`, `secrets` e o
  `BroadcastChannel` do navegador.
- Comentários em código, CSS, HTML e Python só com letras minúsculas, e só o porquê do que não for óbvio. Código em inglês, textos da tela em
  português, com os textos **exatos** de [contracts/access-screen.md](./contracts/access-screen.md).
- **Regra dos testes trocados** ([test-changes.md](./test-changes.md), grupos A a D aprovados em 2026-12-27): nenhum teste sai sem o
  equivalente, e nenhuma verificação fica mais fraca. O item **pendente** daquele arquivo (exceção de `POST` para `access.js`) só pode ser
  aplicado depois da aprovação do usuário (T002 confere). Um teste de hoje que quebre e não esteja na lista: **parar e perguntar**, sem mexer
  nele. Se um limite de teste não passar, muda-se o código, nunca o limite.
- **Os testes de hoje leem o texto dos scripts, comentários incluídos.** Em `access.js` e em todo script mexido: nenhuma das 11 palavras de
  `EVERYTHING_THE_USER_DOES` (`onData`, `onBinary`, `onKey`, `keydown`, `keypress`, `keyup`, `paste`, `wheel`, `contenteditable`, `beforeinput`,
  `execCommand`), nem `console.`, `document.cookie`, `sessionStorage`, `localStorage`, `innerHTML` ou atribuição a `style`. Fora do `access.js`,
  nem `POST`. O JavaScript escreve só texto, atributos e classes.
- **Regras de segurança** (valem em toda tarefa): o token, o valor do cookie, a impressão dele e o conteúdo de terminal nunca vão a `logging`,
  `print` (exceto a linha do token e os avisos na tela do servidor), disco, armazenamento do navegador, endereço (o token sai do endereço na hora)
  ou `console.`. O servidor continua só em 127.0.0.1. Nenhum comando por shell.
- Commits: uma linha de até uns 50 caracteres, um por mudança lógica, prefixo `feat`, `fix`, `test`, `refactor`, `docs` ou `chore`, sem
  `Co-Authored-By` nem link de sessão. Cada commit deixa os testes verdes. Não adicionar `ROTEIRO.md` (é do usuário e vai ser apagado) nem `.vscode/`.
- Parar só processos que o assistente iniciou, pelo PID. Não mesclar nem abrir pull request sem o usuário pedir.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: partir de um ponto conhecido e com o aval para tocar nos testes existentes

- [X] T001 Conferir o ponto de partida: `git branch --show-current` mostra `feature/entrar-uma-vez` e `git status --short` só mostra
  `?? ROTEIRO.md`. Rodar `.venv/bin/pytest` (esperado 672 passam), `node --test "tests/js/*.test.js"` (323), `.venv/bin/ruff check .` e
  `.venv/bin/ruff format --check .`, e anotar os números. Se algo falhar, parar e avisar, sem consertar nesta feature.
- [X] T002 **Conferir as aprovações**: os grupos A a D de [test-changes.md](./test-changes.md) e o PATCH 2.0.2 da constituição foram aprovados
  pelo usuário em 2026-12-27 (anotado no arquivo). Perguntar ao usuário sobre o item **"Pendente de aprovação"** (exceção de `POST` só em
  `access.js`). Sem a resposta, **não executar T015** (a única tarefa que mexe naquele teste) nem T016 (o `access.js` quebraria o teste) e seguir
  com o resto do servidor.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: o registro de acessos, sem HTTP. Todas as histórias dependem dele.

- [X] T003 [P] Escrever `tests/test_logins.py` (novo), com `FakeClock` de `tests/conftest.py` para os dois relógios (`clock` e `wall_clock`
  separados), e vê-lo falhar (o módulo não existe):
  - `Logins.open(token_digitado, token_certo)` com o token certo devolve um valor de cookie de 43 caracteres url-safe e `expires_in == 28800`.
    Dois `open` dão valores diferentes.
  - **O valor nunca é guardado**: depois de `open`, o valor não aparece em `repr(logins)`, `vars(logins)`, `repr` de nenhum `Login` nem nas chaves
    do registro. A chave é `hashlib.sha256(valor.encode()).hexdigest()`.
  - `find(valor)` acha o acesso, `find("inventado")` e `find(None)` devolvem `None`.
  - Prazo, com `LOGIN_SECONDS = 28_800`: válido com 28.799 s nos dois relógios. Vencido com 28.800 s no `monotonic`. Vencido com 2 h de `monotonic`
    e 8 h de `wall` (a máquina dormiu). Vencido com 8 h de `monotonic` e o `wall` voltando 3 h (relógio atrasado). Vencido com 5 h de `monotonic`
    e 8 h de `wall` (relógio adiantado). `find` de um vencido devolve `None` e o tira do registro. `expires_in` = `28800 - max(decorridos)`,
    arredondado para baixo, nunca negativo.
  - Tentativas erradas, com `MAX_WRONG = 5`, `WRONG_WINDOW_SECONDS = 60` e `LOCK_SECONDS = 60`: as 4 primeiras devolvem `WrongToken`. A 5ª em 60 s
    devolve `Locked(retry_after=60)`. Durante a trava, até o token certo devolve `Locked` com o `retry_after` que falta, arredondado para cima. 60 s
    depois, o certo abre. Erradas com mais de 60 s não contam (4 erradas, 61 s, mais 4 erradas: nenhuma trava). Token com espaço ou quebra de linha
    em volta conta como certo.
  - Limite, com `MAX_LOGINS = 32`: o 33º `open` devolve `Full` e os 32 continuam achados. Com 1 vencido entre os 32, o próximo `open` abre.
  - `open(..., replacing=valor_antigo)` abre o novo, tira o antigo e devolve as conexões dele. `close(valor)` tira e devolve as conexões. `close`
    de um desconhecido devolve lista vazia. `attach(login, conexão)` e `detach(...)` mudam o que `close` devolve.
- [X] T004 Criar `src/agentboard/logins.py` (novo) até a T003 passar, como em [data-model.md](./data-model.md): constantes `LOGIN_SECONDS = 28_800`,
  `MAX_LOGINS = 32`, `MAX_WRONG = 5`, `WRONG_WINDOW_SECONDS = 60` e `LOCK_SECONDS = 60`. Classes `Login` (`repr` sem impressão nem conexões) e
  `Logins(clock=time.monotonic, wall_clock=time.time)`, mais os motivos de recusa `WrongToken`, `Locked(retry_after)` e `Full`. O token é conferido
  com `secrets.compare_digest` sobre bytes, como em `TerminalAccess.accepts_token`, depois de `strip()`. Rodar a suíte inteira (nada mais muda).
  Commit: `feat: registro de acessos em memória`.

**Checkpoint**: `logins.py` pronto e testado sozinho.

---

## Phase 3: User Story 1 - Entrar uma vez e não ser perguntado de novo (Priority: P1) 🎯 MVP

**Goal**: o token só serve para entrar. Daí em diante, recarregar, abrir outra pasta, a tela cheia ou uma aba nova não pede nada.

**Independent Test**: entrar uma vez e, sem pedir o token de novo, listar sessões, abrir o WebSocket, recarregar e abrir a tela cheia
(automático: `test_terminal_login.py` e `access.test.js`. Manual: quickstart seção 3, passos 1 a 5).

### Testes da US1 (escrever antes e ver falhar)

- [X] T005 [P] [US1] Escrever `tests/test_terminal_login.py` (novo), com a fixture `signed_out_client` da T006 (ou um `TestClient` próprio
  até ela existir):
  - `POST /terminals/login` com `{"token": TERMINAL_TOKEN}`, `Origin: http://127.0.0.1:8765` e `Content-Type: application/json`: 200,
    `{"expires_in": 28800}`, `Cache-Control: no-store` e um `Set-Cookie` com `agentboard_access=`, `Max-Age=28800`, `Path=/terminals`,
    `HttpOnly` e `SameSite=strict` (sem diferenciar maiúsculas), **sem** `Domain` e **sem** `Secure`. O corpo não contém o token nem o valor do cookie.
  - O token com `"  \n"` em volta também abre. Token errado: 401 `{"detail": "token inválido"}` e nenhum `Set-Cookie`.
  - Corpo que não é JSON, `{}`, `{"token": 1}`, `{"token": "x", "a": 1}` e corpo acima de 1 KiB: 400 `{"detail": "pedido inválido"}`.
    `Content-Type: text/plain` com JSON válido: 415.
  - `POST` sem `Origin` ou com `Origin: https://exemplo.com`: 403 `{"detail": "origem não permitida"}`, sem cookie. Visualização desligada: 403.
  - `GET /terminals/access` com o cookie: 200 `{"expires_in": 28800}`. Sem cookie ou com `agentboard_access=inventado`: 401 `{"detail": "sem acesso"}`.
  - `GET /terminals/sessions?project=api` com o cookie: 200, a lista de sempre. Só com `Authorization: Bearer <TERMINAL_TOKEN>` e sem cookie: 401.
  - WebSocket com o cabeçalho `Cookie` do acesso e `{"type":"open","project":"api","session":"api-dev"}`: recebe `ready`. Sem cookie: fecha
    com 4401 e o tmux falso não abre cliente. Com o campo `token` a mais na mensagem: fecha com 4400.
- [X] T006 [US1] Aplicar o **grupo A** de [test-changes.md](./test-changes.md):
  - Em `tests/conftest.py`: função `sign_in(client)`, que faz o `POST /terminals/login` com o token e a origem local e confere 200.
    `make_terminal_client` a chama antes de devolver o cliente. Nova fixture `signed_out_client`, que não entra.
  - Os clientes montados à mão com `add_terminal_routes` (`tests/test_terminal_control.py::make_watching_control_client`, `tests/test_terminal_stream.py`
    nas linhas que montam app próprio) também chamam `sign_in`.
  - `open_message` sem `token` em `tests/terminal_ws.py`, `tests/test_terminal_stream.py` e `tests/test_terminal_privacy.py`, e `open_text` em
    `tests/test_terminal_access.py`.
  - `connect` em `tests/terminal_ws.py` e `tests/test_terminal_stream.py` manda também `cookie: agentboard_access=<client.cookies[...]>`, porque o
    `websocket_connect` do `TestClient` não manda (research.md, item 9).
  - Tirar o uso de `BEARER` em `tests/test_terminal_access.py` e `tests/test_terminal_privacy.py`.
  - `tests/test_terminal_uvicorn.py`: `OPEN` sem token. `open_for_typing` e os outros que abrem WebSocket entram antes por `urllib` (com
    `Origin` local) e mandam `additional_headers={"Cookie": ...}` ao `websockets.sync.client.connect`.
- [X] T007 [US1] Aplicar o **grupo B** de [test-changes.md](./test-changes.md), cada teste exatamente como a tabela diz (nomes novos, casos novos
  e o caso do token antigo **recusado**), e o `CONTROL_LINE` de `tests/test_main.py` com o texto de [contracts/access-api.md](./contracts/access-api.md).
  Rodar: os testes de terminal falham (esperado, o servidor ainda pede o token).

### Implementação da US1 (servidor)

- [X] T008 [US1] Em `src/agentboard/terminal_api.py`, até T005, T006 e T007 passarem:
  - Constantes `ACCESS_COOKIE = "agentboard_access"`, `LOGIN_MAX_BYTES = 1024`. Tirar `bearer_token` e `BEARER_PREFIX`.
  - `add_terminal_routes(app, config, access, tmux, logins, ...)`, com `logins` vindo de `create_app` em `src/agentboard/api.py`, que ganha o
    parâmetro `logins=None` e cria `Logins()` quando vier `None`.
  - `POST /terminals/login`, `GET /terminals/access` e `GET /terminals/sessions` pelo cookie, com a ordem e as respostas de
    [contracts/access-api.md](./contracts/access-api.md) (nesta tarefa, a trava e o limite só repassam o que `Logins` devolve como 429 e 503. A
    US2 prova os detalhes). O cookie sai por `response.set_cookie(ACCESS_COOKIE, valor, max_age=28800, path="/terminals", httponly=True, samesite="strict")`.
  - WebSocket: `OPEN_FIELDS = {"type", "project", "session"}`, com `mode` opcional como hoje. Depois da primeira mensagem, `logins.find(websocket.cookies.get(ACCESS_COOKIE))`.
    Sem acesso, fecha com `CLOSE_BAD_TOKEN` (4401, comentário: "sem acesso válido"). Com acesso, `logins.attach(login, conexão)` antes de servir,
    e `detach` no `finally`.
  - Nada de `logging` com o corpo, o token ou o cookie.
- [X] T009 [US1] Em `src/agentboard/__main__.py`: `CONTROL_NOTICE = "Controle ligado: quem tiver o token pode digitar nas sessões. Quem entrar fica com acesso por 8 horas."`.
  Rodar a suíte Python inteira. Commit: `feat: entra com o token e guarda o acesso`.

### Testes da US1 (página)

- [X] T010 [P] [US1] Escrever `tests/js/access.test.js` (novo), com `fetch`, canal, relógio e endereço falsos, e vê-lo falhar:
  - `createAccess({ fetch, channel, now, readHash, replaceUrl })`. `check()`: `GET /terminals/access` com `{ cache: "no-store" }`. 200 dá
    `state() === "signed-in"` e `expiresAt() === now() + expires_in * 1000`. 401 dá `"signed-out"`.
  - `enter(texto)`: aceita o token puro ou o link inteiro (`parseTokenInput`). Faz **um** `fetch("/terminals/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token }) })`.
    Com 200, fica `signed-in` e posta `"entered"` no canal. Com 401, devolve o motivo `"wrong"`. Com 429, `"locked"` e `retryAfter` do corpo. Com 503,
    `"full"`. Com o `fetch` lançando, `"offline"`. Texto que não é token: `"wrong"`, sem `fetch`.
  - `takeTokenFromAddress()`: com `#token=…`, chama `replaceUrl(stripToken(hash))` **antes** do `fetch` (ordem conferida) e entra. Sem token, não
    chama nada.
  - `untilText(now, expiresAt)`: `"Acesso até 18:30"`, e `"Acesso até amanhã, 08:15"` quando vence no dia seguinte.
  - `REASON_TEXTS` com os 7 textos exatos de [contracts/access-screen.md](./contracts/access-screen.md), e nenhum contém o token passado.
  - Nada do objeto devolvido guarda o token: depois de `enter`, `JSON.stringify` das chaves e dos estados não contém o token.
- [X] T011 [P] [US1] Aplicar o **grupo D** de [test-changes.md](./test-changes.md) em `tests/js/terminals.test.js`, `tests/js/terminal-link.test.js`,
  `tests/js/main.test.js`, `tests/js/terminal-socket.test.js` e `tests/js/terminal-keyboard.test.js`, cada teste como a tabela diz. Rodar e ver falhar.
- [X] T012 [P] [US1] Aplicar o **grupo C** de [test-changes.md](./test-changes.md) em `tests/test_web_files.py`, `tests/test_terminal_files.py` e
  `tests/test_privacy.py` (`access-leave` nas listas de controles, `history.replaceState` em `access.js`, abertura sem `token`, `onAccessRefused`,
  `access.js` em `SCRIPTS` e `/access.js` nos caminhos de privacidade). Acrescentar em `tests/test_terminal_files.py`:
  - `terminal.html` e `index.html` têm `#access` com `hidden`, `#access-until` e `<button id="access-leave" type="button">Sair</button>`.
  - O botão do `#token-form` diz `Entrar`, e a ajuda termina com `O acesso vale 8 horas neste navegador.`.
  - `body[data-mode="embed"] #access` está no grupo de `display: none` do `terminal.css`.
- [X] T013 [US1] Teste novo em `tests/test_web_files.py`: `access.js` é o único script com `BroadcastChannel` e com `/terminals/login`. Nenhum
  script tem `Authorization` nem `Bearer`. `terminal-link.js` e `terminals.js` não montam endereço com `token`.

### Implementação da US1 (página)

- [X] T014 [US1] Criar `src/agentboard/web/access.js` (novo) até a T010 passar. Exporta `createAccess`, `untilText` e `REASON_TEXTS`, e importa
  `parseTokenInput` de `terminals.js` e `parseLink`/`stripToken` de `terminal-link.js` (ou move `parseTokenInput` para cá, se o import criar
  ciclo, ajustando o teste do grupo D). Canal real: `new BroadcastChannel("agentboard-access")`, criado só por quem usa a página (o módulo recebe
  o canal por parâmetro, para o teste).
- [X] T015 [US1] **Só depois da aprovação da T002**: aplicar o item pendente de [test-changes.md](./test-changes.md) em
  `tests/test_web_files.py::test_the_scripts_use_no_other_way_to_talk_to_the_network_or_to_store_things` (exceção `POST` só em `access.js`,
  exatamente dois `method: "POST"`, para `/terminals/login` e `/terminals/logout`; `BroadcastChannel` só em `access.js`). Até lá, o `access.js`
  da T014 fica fora do commit.
- [X] T016 [US1] Ligar a página ao acesso, até T011, T012 e T013 passarem:
  - `src/agentboard/web/terminal-link.js`: `buildLink` e `openFullscreen` sem token. `applyHashChange` só decide a troca de sessão.
  - `src/agentboard/web/terminal-socket.js`: a abertura é `{ type: "open", project, session, ...modeField }`. 4401, 4402 e 4410 param as tentativas
    e chamam `onAccessRefused(motivo)` (`"refused"`, `"expired"`, `"ended"`). Some `token` do arquivo.
  - `src/agentboard/web/terminals.js`: sem a variável `token`. `createTerminalPanel` recebe `access`. `fetchTerminalSessions(project, signal)` sem
    `Authorization`. 401 nas sessões mostra o formulário. O formulário chama `access.enter` e mostra o texto do motivo. `MESSAGES.tokenButton = "Entrar"`
    e a ajuda nova. O quadro abre `terminal.html#project=…&session=…&embed=1` sem token.
  - `src/agentboard/web/terminal.js`: sem a variável `token`. `start` pergunta `access.check()`: com acesso conecta, sem acesso mostra o formulário.
    `onAccessRefused` mostra o formulário com o texto do motivo. Entrar reconecta sem recarregar.
  - `src/agentboard/web/main.js`: cria o acesso (com o canal real), chama `takeTokenFromAddress()` ao abrir e passa o acesso ao painel.
- [X] T017 [US1] HTML e CSS, até a T012 passar: `#access` (com `#access-until` e o botão `Sair`) no `header` de `src/agentboard/web/index.html` e
  no fim do `#terminal-bar` de `src/agentboard/web/terminal.html`. Botão `Entrar`, ajuda com as 8 horas. Estilo em `src/agentboard/web/screen.css`
  e `src/agentboard/web/terminal.css`, com `body[data-mode="embed"] #access` escondido. A barra mostra a hora com `untilText` e fica `hidden`
  sem acesso. Rodar tudo (pytest, node, ruff). Commits: `feat: a página entra uma vez e usa o acesso` e, se for separado,
  `test: troca o token pelo acesso nos testes`.

**Checkpoint**: entrar uma vez basta. Validar com o quickstart, seção 2, as linhas de `login`, `access` e `sessions`.

---

## Phase 4: User Story 2 - O acesso guardado continua seguro (Priority: P1)

**Goal**: outro site, outra porta, outra máquina e um script da página não usam nem leem o acesso. Tentativas erradas travam, e nada vaza.

**Independent Test**: as recusas e o marcador de privacidade (automático: `test_terminal_login.py`, `test_terminal_privacy.py` e
`test_terminal_uvicorn.py`. Manual: quickstart seção 2, linhas de origem, trava e `grep`, e seção 3, passo 6).

### Testes da US2

- [X] T018 [P] [US2] Em `tests/test_terminal_login.py`:
  - `GET /terminals/sessions` e `GET /terminals/access` com o cookie e `Origin: http://127.0.0.1:3000` (outra porta): 403. Com `Sec-Fetch-Site: same-site`
    e sem `Origin`: 403. Com `Sec-Fetch-Site: same-origin`: 200. Sem nenhum dos dois: 200.
  - `POST /terminals/login` com `Origin: http://127.0.0.1:3000`: 403 sem cookie. Com `Content-Type: application/x-www-form-urlencoded`, como um
    formulário de outro site: 415 sem cookie.
  - Trava, com relógios falsos passados a `create_app(..., logins=Logins(clock=…, wall_clock=…))`: 4 erradas dão 401, a 5ª dá 429 com
    `Retry-After: 60` e `{"detail": "muitas tentativas", "retry_after": 60}`. O token certo durante a trava dá 429. Avançar 60 s: o certo dá 200.
    Uma errada com corpo malformado (400) não conta.
  - Limite: 32 entradas abertas, a 33ª dá 503 `{"detail": "muitos acessos abertos"}`, e o cookie da 1ª continua dando 200 em `access`.
  - Em nenhuma resposta de nenhuma rota (corpo e cabeçalhos, exceto o `Set-Cookie` do próprio `login`) aparece o valor do cookie ou o token.
- [X] T019 [P] [US2] Em `tests/test_terminal_privacy.py`, como o grupo B diz: os dois fluxos ganham entrar, uma tentativa errada, a trava e sair. Os
  segredos procurados em log (`caplog` DEBUG), `capsys`, arquivos alterados, respostas, quadros, `repr(vars(app.state))`, `repr` de `Logins` e de
  `Login` passam a ser o marcador, o token **e o valor do cookie**.
- [X] T020 [P] [US2] Em `tests/test_terminal_uvicorn.py`: com o Uvicorn de verdade, o `login` por `urllib` devolve o `Set-Cookie`. O
  `websockets.sync.client.connect` com `additional_headers={"Cookie": "agentboard_access=<valor>"}` recebe `ready`. Sem o cabeçalho, fecha com 4401.
  Com o cookie e a mensagem antiga (com `token`), fecha com 4400.

### Implementação da US2

- [X] T021 [US2] Em `src/agentboard/terminal_api.py`, até T018, T019 e T020 passarem: a regra de origem dos `GET` com `Sec-Fetch-Site`
  ([contracts/access-api.md](./contracts/access-api.md), "Regras comuns"), o `Origin` obrigatório nos `POST`, o 415, e o 429 com `Retry-After` e
  `retry_after` no corpo. Nenhuma tentativa é registrada com o texto. Rodar tudo. Commit: `feat: protege o acesso de outra porta e de tentativas`.

**Checkpoint**: MVP completo (US1 e US2). Validar o quickstart, seção 2, inteira.

---

## Phase 5: User Story 3 - Sair (Priority: P2)

**Goal**: Sair encerra o acesso deste navegador na hora, em todas as abas, e só ele.

**Independent Test**: com terminais em duas abas, Sair numa delas: as duas param em até 5 s e pedem o token, e o cookie antigo é recusado
(automático: `test_terminal_login.py` e `access.test.js`. Manual: quickstart seção 3, passos 7 e 8).

### Testes da US3

- [X] T022 [P] [US3] Em `tests/test_terminal_login.py`:
  - `POST /terminals/logout` com o cookie: 204 e um `Set-Cookie` com `agentboard_access=`, `Max-Age=0` e `Path=/terminals`. Depois, `access` e
    `sessions` dão 401 e o WebSocket com o cookie antigo fecha com 4401.
  - `logout` sem cookie: 204. `logout` com `Origin` de fora: 403, e o acesso continua.
  - Um WebSocket `view` e um `control` abertos com o acesso fecham com **4410** em até 1 s depois do `logout`. Uma tecla enviada logo antes não chega
    ao tmux falso depois do fechamento (`fake_tmux_scenario.typed()`).
  - Um `login` novo trazendo o cookie válido anterior fecha as conexões do anterior com 4410, e o cookie anterior passa a dar 401.
  - Dois clientes com acessos diferentes: `logout` de um não afeta o outro (`access` 200 e o WebSocket dele continua recebendo).
- [X] T023 [P] [US3] Em `tests/js/access.test.js`, `tests/js/terminals.test.js` e `tests/js/terminal-socket.test.js`:
  - `leave()` faz `fetch("/terminals/logout", { method: "POST" })`, posta `"left"` no canal e fica `signed-out`.
  - Ouvir `"left"` ou `"entered"` no canal chama `check()` e avisa quem assina (`onChange`).
  - No painel, Sair (ou `"left"` de outra aba) põe o iframe em `about:blank`, mostra o formulário com o texto "encerrado" e põe o foco no campo.
  - No socket, 4410 chama `onAccessRefused("ended")`, sem nova tentativa.
  - Na página do terminal, `"entered"` de outra aba reconecta sem recarregar, e nada digitado antes sai (o modelo de teclado da 006 continua em `waiting`).

### Implementação da US3

- [X] T024 [US3] Servidor, até a T022 passar: `POST /terminals/logout` em `src/agentboard/terminal_api.py`. Cada conexão registra no acesso um
  fim (um `asyncio.Future` resolvido com o código). `logout` e a troca no `login` resolvem com `CLOSE_ACCESS_ENDED = 4410`. `keep_streaming` espera
  esse fim junto das outras tarefas e, quando ele resolve, fecha a conexão com o código e cancela a entrega de teclas (a fila não sai, regra da 006).
  Commit: `feat: sair encerra o acesso e os terminais`.
- [X] T025 [US3] Página, até a T023 passar: `leave` e o canal em `src/agentboard/web/access.js`, o botão `#access-leave` em `main.js` e `terminal.js`,
  e a reação a `"left"`/`"entered"` em `terminals.js` e `terminal.js`. Rodar tudo. Commit: `feat: botão Sair e aviso entre abas`.

**Checkpoint**: Sair funciona em todas as abas.

---

## Phase 6: User Story 4 - Acesso vencido ou servidor reiniciado, sem surpresa (Priority: P2)

**Goal**: depois de 8 horas, ou de reiniciar o servidor, a tela diz o motivo e pede o token. Os terminais param, e entrar de novo os traz de volta.

**Independent Test**: com relógios falsos, o WebSocket aberto fecha com 4402 ao vencer. Um servidor novo recusa o cookie antigo com 4401. A página
mostra o texto certo para cada caso (automático. Manual: quickstart seção 3, passo 9).

### Testes da US4

- [X] T026 [P] [US4] Em `tests/test_terminal_login.py`, com `Logins` de relógios falsos e `add_terminal_routes(..., expiry_check_seconds=0.05)`:
  - Um WebSocket aberto fecha com **4402** depois de avançar o `monotonic` 28.800 s, e também depois de avançar só o `wall` 28.800 s (a máquina
    dormiu), em até 1 s de espera real. Uma tecla na fila não chega ao tmux falso depois.
  - Depois de vencer: `access` 401 e `sessions` 401. Um `login` novo dá `expires_in == 28800` contado a partir dele.
  - Servidor reiniciado (app novo com `Logins` novo e outro token): o cookie antigo dá 401 em `access` e 4401 no WebSocket.
- [X] T027 [P] [US4] Em `tests/js/terminal-socket.test.js` e `tests/js/terminals.test.js` (ou o teste da página do terminal que já existe):
  - 4402 chama `onAccessRefused("expired")` e não tenta de novo.
  - A página mostra `O acesso venceu. Entre de novo com o token.` para `"expired"`.
  - Para 4401 numa conexão que estava ao vivo e caiu (`stale`), mostra `O servidor foi reiniciado. Entre com o token novo, que aparece no terminal onde ele foi iniciado.`
  - Para 4401 na primeira conexão, mostra o formulário sem esse texto.
  - Entrar de novo reconecta sem recarregar.

### Implementação da US4

- [X] T028 [US4] Servidor: em `src/agentboard/terminal_api.py`, uma tarefa por conexão confere `login.expired(...)` a cada
  `EXPIRY_CHECK_SECONDS = 1` (parâmetro `expiry_check_seconds` de `add_terminal_routes`, para o teste) e resolve o fim da T024 com
  `CLOSE_ACCESS_EXPIRED = 4402`. Página: o motivo `"restarted"` em `terminal.js` e `terminals.js` (4401 depois de `stale`). Rodar tudo. Commit:
  `feat: avisa acesso vencido e servidor reiniciado`.

**Checkpoint**: as quatro histórias funcionam.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T029 [P] Em `CLAUDE.md`, trocar a regra do token pelo texto de [research.md](./research.md), item 10. Na seção Comandos, a linha de
  `--view-terminals` acrescenta: "Abra o link uma vez: o acesso vale 8 horas neste navegador (botão Sair para encerrar antes)". Commit:
  `docs: regra do projeto sobre o acesso`.
- [X] T030 [P] Em `.specify/memory/constitution.md` (aprovado em 2026-12-27): princípio II com "DEVE levar um token ou um acesso aberto com ele,
  e o servidor DEVE recusar o pedido sem eles, com um deles errado, ou com um acesso vencido ou encerrado", e
  `**Version**: 2.0.2 | **Ratified**: 2026-12-25 | **Last Amended**: 2026-12-27`. Commit: `docs: constituição aceita o acesso aberto com token`.
- [X] T031 [P] Notas "Atualização (feature 007)" logo depois do `**Input**` de `specs/005-terminal-ao-vivo/spec.md` e de
  `specs/006-digitar-no-terminal/spec.md`, listando o que o FR-024 da 007 substitui em cada uma. Commit: `docs: marca o que a 007 substitui`.
- [X] T032 Rodar tudo e **mostrar o resultado ao usuário**: `.venv/bin/pytest`, `node --test "tests/js/*.test.js"`, `.venv/bin/ruff check .` e
  `.venv/bin/ruff format --check .`. Conferir `git diff chore/renomear-agentboard --stat -- tests/` e
  `git diff chore/renomear-agentboard -- tests/ | grep '^-' | grep -v '^---'`, explicando cada linha removida por um item de test-changes.md.
  Conferir `tests/test_package_data.py` (o `access.js` entra no pacote).
- [X] T033 Conferência manual: o quickstart, seção 2 (`curl`), o assistente faz com um servidor numa porta livre e uma configuração no
  scratchpad, e anota. A seção 3 (navegador) **pede ao usuário**. Só marcar como feito o que foi visto. O servidor é parado pelo PID e o pote de
  cookies do `curl` é apagado.
- [X] T034 Acrescentar `## Cobertura` em `specs/007-entrar-uma-vez/checklists/requirements.md` (história, o que foi conferido, como, resultado),
  **só** com o que foi conferido, e a lista do que falta (Chrome, Safari, Firefox, o navegador fechado e reaberto, Linux). Marcar as tarefas feitas.
  Commit: `docs: registra a cobertura da feature 007`.
- [X] T035 Dizer ao usuário o que foi feito e o que falta, e que o próximo passo é `/speckit-analyze` e o pull request para revisão
  (constituição, princípio V). **Não** mesclar nem abrir o pull request sem ele pedir.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Fase 1)**: sem dependências. T002 (aprovação do item pendente) libera T015 e o commit do `access.js` (T014, T016).
- **Foundational (Fase 2)**: depende de T001. **Bloqueia todas as histórias.**
- **US1 (Fase 3)** → **US2 (Fase 4)**: a US2 endurece as rotas que a US1 criou.
- **US3 (Fase 5)** depende da US1 (rotas e conexões registradas). **US4 (Fase 6)** depende da US3 (o fim por conexão que a T024 cria).
- **Polish (Fase 7)** depende de tudo que for entregue.

### Dentro de cada história

- Os testes são escritos e **vistos falhando** antes do código. Cada commit leva o código e os testes que ele faz passar.
- Na US1, o servidor (T005 a T009) vem antes da página (T010 a T017). T006 e T007 mexem em testes existentes e só passam junto com a T008, então
  T006, T007 e T008 vão no mesmo commit.

### Parallel Opportunities

```text
Fase 2:  T003 [P]                              (T004 depois)
Fase 3:  T005 [P] + T010 [P] + T011 [P] + T012 [P]   (T006 → T007 → T008 → T009; T014 → T016 → T017)
Fase 4:  T018 [P] + T019 [P] + T020 [P]        (T021 depois)
Fase 5:  T022 [P] + T023 [P]                   (T024 e T025 em arquivos diferentes)
Fase 6:  T026 [P] + T027 [P]                   (T028 depois)
Fase 7:  T029 [P] + T030 [P] + T031 [P]
```

Dois blocos independentes nas fases 3, 5 e 6: **servidor** (`logins.py`, `terminal_api.py`, `api.py`, `__main__.py`) e **página** (`access.js`,
`terminals.js`, `terminal.js`, `terminal-socket.js`, `terminal-link.js`, `main.js`, HTML e CSS). Eles só se encontram no contrato de
[contracts/access-api.md](./contracts/access-api.md).

---

## Implementation Strategy

### MVP primeiro

1. Fases 1 e 2.
2. Fase 3 (US1): parar e validar com `curl` (quickstart, seção 2, `login`/`access`/`sessions`).
3. Fase 4 (US2): parar e validar o resto da seção 2. **Só aqui o MVP pode ser usado.**

### Entrega incremental

Depois do MVP: US3 (Sair), US4 (vencido e reiniciado) e o Polish. Cada fase deixa os testes verdes e tem commits de uma linha.

### O que pode dar errado, e o que fazer

- **Um navegador não manda o cookie no aperto de mão do WebSocket** (por exemplo, por `SameSite` numa situação não prevista): a T020 pega com o
  Uvicorn de verdade só a parte do servidor. O quickstart (seção 3) confere no navegador. Se falhar, parar e avisar o usuário antes de mudar o desenho.
- **O `Sec-Fetch-Site` recusar a própria página** num navegador: conferir o cabeçalho que ele manda e dizer ao usuário. Não afrouxar sem perguntar.
- **Um teste de hoje não couber na lista de [test-changes.md](./test-changes.md)**: parar e perguntar, sem mexer nele.
- **Import circular entre `access.js` e `terminals.js`** (`parseTokenInput`): mover a função para `access.js` e ajustar o import do teste, que é uma
  mudança de lugar, não de asserção.

---

## Notes

- `[P]` = arquivos diferentes, sem dependência de tarefa incompleta.
- `[Story]` liga a tarefa à história da spec. Setup, Foundational e Polish não têm.
- Cada história é verificável sozinha com o `TestClient`, relógios falsos e o tmux falso. O navegador fica para o quickstart.
- Esta lista não altera nenhum teste existente fora de [test-changes.md](./test-changes.md). O item pendente daquele arquivo depende da T002.
