---

description: "Lista de tarefas: tela de estado no navegador"
---

# Tasks: Tela de estado no navegador

**Input**: documentos de design em `specs/002-browser-state-screen/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: obrigatórios. A constituição (princípio I) exige teste em toda feature. Em cada história, os testes são escritos antes da implementação e DEVEM falhar primeiro. Testes de Python rodam com `.venv/bin/pytest` e os da lógica da tela com `node --test "tests/js/*.test.js"`.

**Organization**: tarefas agrupadas por história de usuário, para cada uma ser implementada e testada sozinha.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência de tarefa incompleta)
- **[Story]**: história da spec (US1 a US4)
- Todos os caminhos são relativos à raiz do repositório
- Comandos usam o ambiente virtual: `.venv/bin/pytest`, `.venv/bin/ruff`
- Nenhuma dependência nova (Python nem npm). Não criar `package.json`.
- Comentários em código, CSS e HTML só com letras minúsculas, e só o porquê do que não for óbvio. Código em inglês, textos da tela em português.
- Commits: uma linha de até uns 50 caracteres, um por mudança lógica, com prefixo `feat`, `fix`, `test`, `refactor`, `docs` ou `chore`, sem `Co-Authored-By`. Os pontos de commit sugeridos aparecem em cada checkpoint.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: partir de um ponto conhecido e deixar o pacote pronto para carregar a pasta `web/`

- [X] T001 Conferir o ponto de partida: `git branch --show-current` deve mostrar `feature/tela-cidade`, e `git log --oneline -1` deve mostrar o merge do PR #2 (`dafddc1`). Rodar `.venv/bin/pytest`, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .` e anotar que passam antes de qualquer mudança. Rodar `node --version` e conferir que é 22.7 ou mais novo. Se algo falhar, parar e avisar, sem tentar consertar nesta feature.
- [X] T002 Commitar os documentos da feature: `git add specs/002-browser-state-screen` e `git commit -m "docs: especifica e planeja a tela no navegador"`. Não adicionar `.vscode/`.
- [X] T003 Em `pyproject.toml`, acrescentar `[tool.setuptools.package-data]` com `cidadolandia = ["web/*"]`, para a pasta `src/cidadolandia/web/` entrar no pacote (research.md, item 4). Não mudar dependências. Rodar `.venv/bin/pytest` e conferir que nada quebrou. Commit: `chore: inclui a pasta web nos dados do pacote`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: o que o servidor devolve (`GET /state`) e os cabeçalhos de segurança. Todas as histórias dependem disso.

**⚠️ CRITICAL**: nenhuma história começa antes desta fase terminar.

- [X] T004 Refatorar `tests/test_api.py` e `tests/conftest.py`: mover para o `conftest.py`, sem mudar o código, as fixtures `api_dir`, `tracker`, `config` e `client` e a função `post_event(client, fixture_name, **overrides)`, para os testes novos reaproveitarem. Em `test_api.py` fica só o que for específico (`MARCADOR` e os testes). Não apagar nem enfraquecer nenhum teste: o número de testes de `test_api.py` e o resultado de `.venv/bin/pytest` devem ser os mesmos de antes. Commit: `refactor: move fixtures da api para o conftest`.
- [X] T005 [P] Escrever `tests/test_snapshot.py` (deve falhar antes de T007) para `build_snapshot(states)`, seguindo [contracts/state-endpoint.md](./contracts/state-endpoint.md): recebe o dicionário de `Tracker.project_states()` e devolve `{"projects": [{"name", "state", "label"}, ...]}`; `state` é o valor do `ProjectState` (`working`, `waiting`, `stopped`, `no_signal`) e `label` é o `LABELS` de `display.py` (`trabalhando`, `esperando você`, `parado`, `sem sinal`), testando os quatro estados; a ordem dos projetos é a do dicionário; dicionário vazio dá `{"projects": []}`; cada item tem exatamente as chaves `name`, `state` e `label` e nada mais.
- [X] T006 [P] Escrever `tests/test_state_endpoint.py` (deve falhar antes de T008), usando as fixtures do `conftest.py`: `GET /state` responde `200` com `Content-Type` `application/json`, `Cache-Control: no-store` e o corpo do contrato, com um item por projeto cadastrado na ordem da configuração, todos `stopped` quando não há eventos; depois de um `POST /events` de `user_prompt_submit`, o `/state` mostra o projeto como `working`; o estado do `/state` é igual a `tracker.project_states()` em cada momento (SC-006), inclusive `no_signal` depois de avançar o relógio além de `silence_seconds`; `Host` `exemplo.com` responde `400`; `Host` `localhost` é aceito; `POST /state` responde `405`; as respostas de `/state` e de `POST /events` têm `Content-Security-Policy: default-src 'self'` e `X-Content-Type-Options: nosniff`; se `tracker.project_states` lançar uma exceção, `GET /state` responde `500` e um `POST /events` logo depois ainda responde `204` (FR-019).
- [X] T007 Implementar `src/cidadolandia/snapshot.py`: `build_snapshot(states)` conforme T005, importando `LABELS` de `cidadolandia.display` (não duplicar os textos). Sem I/O. Depende de T005.
- [X] T008 Em `src/cidadolandia/api.py`, adicionar `GET /state` (devolve `build_snapshot(tracker.project_states())` com `Cache-Control: no-store`) e um middleware que acrescenta `Content-Security-Policy: default-src 'self'` e `X-Content-Type-Options: nosniff` a todas as respostas. Não mexer em `POST /events`, no tratador de `422` nem no `TrustedHostMiddleware`. Não adicionar CORS. Não logar nada do que passa. Depende de T006 e T007.

**Checkpoint**: `.venv/bin/pytest` passa. Com o servidor rodando, `curl -s -i http://127.0.0.1:8765/state` mostra o contrato (quickstart, passo 3). Commits sugeridos: `feat: devolve o estado dos projetos em /state` (T005 a T008, com os testes) .

---

## Phase 3: User Story 1 - Ver todos os projetos num só lugar do navegador (Priority: P1) 🎯 MVP

**Goal**: abrir `http://127.0.0.1:<porta>/` e ver um bloco por projeto, com nome, estado em texto e a cor do estado.

**Independent Test**: com dois ou mais projetos cadastrados, abrir a página e conferir um bloco por projeto, na ordem do arquivo, com nome, rótulo e a cor certa (quickstart, passo 4, primeiras linhas). Mudanças de estado só aparecem ao recarregar a página: a atualização sozinha é da história 2.

### Tests for User Story 1 (escrever primeiro, devem falhar) ⚠️

- [X] T009 [P] [US1] Escrever `tests/js/state.test.js` com `node:test` e `node:assert/strict`, importando `../../src/cidadolandia/web/state.js` (módulo ES, sem `package.json`). Casos para `parseSnapshot(json)`: aceita `{"projects": [...]}` válido e devolve a lista; lança erro para corpo que não é objeto, sem `projects`, com `projects` que não é lista, e para item sem `name`, `state` ou `label` em texto; campos extras no item são ignorados. Casos para `planUpdate(shown, received)`, onde `shown` é a lista de `{name, state, label}` já na tela e `received` é a lista nova: devolve `{create, update, remove, order}`; blocos iguais aos mostrados NÃO aparecem em `update` nem em `create` (FR-008); mudança só de `state` ou só de `label` entra em `update`; nome novo entra em `create`; nome que sumiu entra em `remove`; `order` é a lista dos nomes na ordem recebida (a ordem não muda quando só o estado muda); lista recebida vazia remove todos; "Um bloco por `name`"; `state` fora de `working`, `waiting`, `stopped` e `no_signal` vira `unknown` com o texto `desconhecido`; nome com `<`, `&` e aspas passa intacto, como texto.
- [X] T010 [P] [US1] Escrever `tests/test_web_files.py` (deve falhar antes de T015), com o `client` do `conftest.py`: `GET /` responde `200` com `text/html` e a página tem `lang="pt-BR"`, `<title>Cidadolândia</title>`, o ícone `<link rel="icon" href="data:,">`, uma lista `<ul` para os blocos, um elemento com `role="alert"` e um `<script type="module" src="main.js">`; `GET /screen.css` responde `text/css`; `/state.js`, `/watcher.js` e `/main.js` respondem `text/javascript`; `GET /nao-existe` responde `404`; `POST /` responde `405`; `GET /` com `Host` `exemplo.com` responde `400`; o CSS tem as quatro cores de fundo de [contracts/screen.md](./contracts/screen.md) (`#1d4ed8`, `#f59e0b`, `#15803d`, `#4b5563`) ligadas aos seletores `[data-state="working"]`, `[data-state="waiting"]`, `[data-state="stopped"]` e `[data-state="no_signal"]`, e a cor do estado `unknown` (`#374151`); o HTML não tem atributo `style=` nem `<script>` sem `src`, e o `main.js` não usa `.style.` nem `innerHTML` (a página só muda classe, atributo e `textContent`).

### Implementation for User Story 1

- [X] T011 [US1] Implementar `src/cidadolandia/web/state.js` (módulo ES, funções puras, sem DOM nem `fetch`): `parseSnapshot(json)` e `planUpdate(shown, received)` conforme T009. Estados válidos: `working`, `waiting`, `stopped` e `no_signal`; qualquer outro vira `unknown` com o texto `desconhecido`. Depende de T009.
- [X] T012 [P] [US1] Criar `src/cidadolandia/web/index.html` conforme [contracts/screen.md](./contracts/screen.md): `lang="pt-BR"`, `<title>Cidadolândia</title>`, `<link rel="icon" href="data:,">`, `<link rel="stylesheet" href="screen.css">`, um `<h1>Cidadolândia</h1>`, a faixa `<p id="connection-banner" role="alert" hidden>` com o texto `Sem conexão com o servidor. Tentando reconectar…`, um `<p id="status-message">` com o texto inicial `Conectando ao servidor…`, a lista `<ul id="blocks">` e `<script type="module" src="main.js"></script>`. Sem `style=`, sem script dentro do HTML, sem botão, campo, formulário nem link.
- [X] T013 [P] [US1] Criar `src/cidadolandia/web/screen.css` com as cores e o desenho de [contracts/screen.md](./contracts/screen.md): grade de blocos que quebra em linhas e rola na vertical, bloco com tamanho mínimo fixo e `overflow-wrap: anywhere` no nome (nome longo não estica nem empurra os outros), texto de pelo menos 16 px, sem animação; fundo e texto de cada estado por `[data-state="..."]`: `working` `#1d4ed8` com `#ffffff`, `waiting` `#f59e0b` com `#1a1a1a`, `stopped` `#15803d` com `#ffffff`, `no_signal` `#4b5563` com `#ffffff`, `unknown` `#374151` com `#ffffff`. O estilo da faixa e do bloco desatualizado fica para a história 3.
- [X] T014 [US1] Criar `src/cidadolandia/web/main.js` (versão da história 1): ao carregar, faz um `fetch("/state", { cache: "no-store" })`, converte com `parseSnapshot` e aplica o resultado de `planUpdate` ao `<ul id="blocks">`. Cada bloco é um `<li class="block" data-state="...">` com `data-name`, uma linha de nome e uma de rótulo, preenchidas só com `textContent`. Mexe só nos blocos de `create`, `update` e `remove`, e reordena segundo `order`. Esconde o `#status-message` quando há projetos; com lista vazia, mostra `Nenhum projeto cadastrado.`. Sem `innerHTML`, sem `console`, sem `localStorage` nem `cookie`. Tratar a falha da consulta fica para a história 3, mas o erro não pode ser engolido: deixar a promessa rejeitar. Depende de T011 e T012.
- [X] T015 [US1] Em `src/cidadolandia/api.py`, montar `StaticFiles(directory=<pasta web ao lado do módulo>, html=True)` em `/`, DEPOIS das rotas `POST /events` e `GET /state`, para elas terem prioridade. Depende de T012, T013 e T014 (a pasta e os arquivos precisam existir).

**Checkpoint**: `.venv/bin/pytest` e `node --test "tests/js/*.test.js"` passam. Abrir a página e conferir os blocos (quickstart, passo 4). Commits sugeridos: `feat: lógica pura dos blocos da tela` (T009, T011), `feat: página com um bloco por projeto` (T010, T012 a T015).

---

## Phase 4: User Story 2 - A tela atualiza sozinha (Priority: P1)

**Goal**: o estado de um projeto muda e só o bloco dele muda, sem recarregar a página.

**Independent Test**: com a página aberta, enviar eventos de exemplo e ver o bloco mudar de estado e de cor em até 2 s, sem tocar na página (quickstart, passo 4). Com a aba em segundo plano, voltar a ela e ver o estado atual (quickstart, passo 6, item 2).

### Tests for User Story 2 (escrever primeiro, devem falhar) ⚠️

- [X] T016 [P] [US2] Escrever `tests/js/watcher.test.js` para `startWatcher({ fetchSnapshot, onSnapshot, onFailure, setTimer, clearTimer, intervalMs = 1000, timeoutMs = 2000 })` de `web/watcher.js`, com `fetchSnapshot` falso (devolve o JSON bruto) e temporizadores falsos controlados pelo teste. Casos desta história: a primeira consulta acontece logo ao iniciar, sem esperar `intervalMs`; depois de cada consulta, a seguinte é agendada `intervalMs` (1000 ms) depois do FIM da anterior; nunca há duas consultas ao mesmo tempo, nem com `fetchSnapshot` lento nem com `pollNow()` chamado durante uma consulta em andamento; cada resposta válida chama `onSnapshot` com a lista de projetos já convertida por `parseSnapshot`; `pollNow()` consulta na hora quando não há consulta em andamento e cancela o agendamento pendente (a aba voltou a ficar à vista); `stop()` cancela o agendamento e nenhuma consulta nova começa; uma falha de `fetchSnapshot` chama `onFailure` com o erro (nunca é engolida) e o laço continua.

### Implementation for User Story 2

- [X] T017 [US2] Implementar `src/cidadolandia/web/watcher.js` (módulo ES): `startWatcher(options)` conforme T016, devolvendo `{ pollNow, stop }`. Recebe `fetchSnapshot`, `setTimer`, `clearTimer` por parâmetro (não usa `fetch`, `setTimeout` nem DOM direto), para ser testado sem navegador. O limite de 2 s por consulta fica para a história 3. Depende de T016 e T011.
- [X] T018 [US2] Em `src/cidadolandia/web/main.js`, trocar o `fetch` único por `startWatcher`: `fetchSnapshot` faz `fetch("/state", { cache: "no-store", signal })` e devolve o JSON (lançando erro se `response.ok` for falso); `onSnapshot` aplica o `planUpdate` ao DOM como na T014, comparando com o que está na tela, de modo que blocos sem mudança não são tocados (FR-008); `onFailure` por enquanto não faz nada além de deixar o laço seguir (a história 3 trata). `setTimer` e `clearTimer` vêm de `setTimeout` e `clearTimeout`. Chamar `pollNow()` no evento `visibilitychange` quando `document.visibilityState === "visible"`. Depende de T017.

**Checkpoint**: `node --test "tests/js/*.test.js"` e `.venv/bin/pytest` passam. Quickstart, passos 4 e 6. Commit sugerido: `feat: tela consulta o estado a cada segundo` (T016 a T018).

---

## Phase 5: User Story 3 - Saber quando a tela perdeu a conexão (Priority: P2)

**Goal**: com o servidor fora do ar ou lento, a tela mostra um aviso claro e marca os blocos como desatualizados, e volta ao normal sozinha quando o servidor volta.

**Independent Test**: com a página aberta, parar o servidor e ver a faixa vermelha e os blocos desatualizados em até 5 s; subir o servidor de novo e ver tudo voltar em até 10 s, sem recarregar (quickstart, passo 5).

### Tests for User Story 3 (escrever primeiro, devem falhar) ⚠️

- [X] T019 [P] [US3] Acrescentar a `tests/js/watcher.test.js` os casos de falha: erro de rede (`fetchSnapshot` rejeita) chama `onFailure` e a consulta seguinte vem `intervalMs` depois; corpo fora do formato do contrato (sem `projects`, item incompleto) chama `onFailure` com o erro de `parseSnapshot` e NÃO chama `onSnapshot`; consulta que passa de `timeoutMs` (2000 ms) chama `onFailure`, aborta o `signal` recebido por `fetchSnapshot(signal)` e agenda a seguinte; resposta que chega depois do limite é ignorada (não chama `onSnapshot` nem muda nada); depois de falhas seguidas, a primeira resposta boa chama `onSnapshot` (recuperação, FR-013) e o laço segue com `intervalMs`; falhas repetidas não acumulam consultas penduradas (no máximo uma em andamento).
- [X] T020 [P] [US3] Acrescentar a `tests/js/state.test.js` os casos de `nextConnection(current, outcome)`, com `outcome` igual a `"ok"` ou `"failed"`, seguindo a tabela de transições do [data-model.md](./data-model.md): `connecting` + `ok` dá `connected`; `connecting` + `failed` dá `lost`; `connected` + `failed` dá `lost`; `connected` + `ok` continua `connected`; `lost` + `ok` dá `connected`; `lost` + `failed` continua `lost`. Os valores são `connecting`, `connected` e `lost`. Valor desconhecido de `current` ou `outcome` lança erro.
- [X] T021 [P] [US3] Acrescentar a `tests/test_web_files.py`: o `index.html` tem a faixa `role="alert"` com o atributo `hidden` e o texto exato `Sem conexão com o servidor. Tentando reconectar…`, e o texto `Conectando ao servidor…`; o CSS tem regras para `[data-connection="lost"]` e para a faixa (`#991b1b` com `#ffffff`), e para o bloco desatualizado (`#e5e7eb` com `#374151`, borda tracejada `dashed`); o CSS do bloco desatualizado não reaproveita as cores dos quatro estados; o `main.js` contém os textos `desatualizado` e `Nenhum projeto cadastrado.`.

### Implementation for User Story 3

- [X] T022 [P] [US3] Em `src/cidadolandia/web/watcher.js`, acrescentar o limite de tempo: cada consulta recebe um `AbortSignal` (de um `AbortController` próprio), e se passar de `timeoutMs` o watcher aborta, chama `onFailure` e ignora qualquer resultado tardio daquela consulta. Qualquer erro de `fetchSnapshot` ou de `parseSnapshot` chama `onFailure`. A recuperação não precisa de código à parte: a próxima resposta boa chama `onSnapshot`. Depende de T019.
- [X] T023 [P] [US3] Em `src/cidadolandia/web/state.js`, implementar `nextConnection(current, outcome)` conforme T020. Depende de T020.
- [X] T024 [P] [US3] Em `src/cidadolandia/web/screen.css`, acrescentar: faixa `#connection-banner` no topo, visível sem rolar a página, `#991b1b` com `#ffffff`; com `body[data-connection="lost"]`, cada `.block` fica `#e5e7eb` com texto `#374151`, listrado e com borda tracejada, sobrepondo as cores dos estados; a marca `.stale-tag` (texto `desatualizado`) escondida por padrão e visível só com `body[data-connection="lost"]`. Em `src/cidadolandia/web/index.html`, nada muda além do que a T012 já tem. Depende de T021.
- [X] T025 [US3] Em `src/cidadolandia/web/main.js`: guardar a conexão (começa em `connecting`) e atualizá-la com `nextConnection` a cada `onSnapshot` (`"ok"`) e `onFailure` (`"failed"`); refletir o valor em `document.body.dataset.connection`; mostrar e esconder a faixa pelo atributo `hidden`; incluir em cada bloco o `<span class="stale-tag">desatualizado</span>`; enquanto estiver em `connecting`, mostrar `Conectando ao servidor…`; com a conexão perdida, manter os blocos como estavam (agora marcados como desatualizados) e, se nunca houve resposta, não inventar blocos (a lista fica vazia e a faixa aparece); ao voltar a `connected`, aplicar o estado completo recebido (inclusive o que mudou durante a queda). O JavaScript não escreve estilo no elemento nem registra o erro no console. Depende de T022, T023 e T024.

**Checkpoint**: `node --test "tests/js/*.test.js"` e `.venv/bin/pytest` passam. Quickstart, passo 5. Commit sugerido: `feat: avisa quando a tela perde a conexão` (T019 a T025).

---

## Phase 6: User Story 4 - Só observar e só neste computador (Priority: P2)

**Goal**: garantir, com testes, que a tela só lê, que só abre da própria máquina e que nada sensível aparece. As regras já são cumpridas pelas fases anteriores. Esta fase fixa isso em teste.

**Independent Test**: abrir a página do próprio computador e ver que funciona, tentar de outra máquina e ver a conexão recusada, e procurar na página um controle que dê ordem a um agente, sem achar nenhum (quickstart, passo 7).

### Tests for User Story 4 (escrever primeiro; podem passar de imediato se as fases anteriores cumpriram) ⚠️

- [X] T026 [P] [US4] Acrescentar a `tests/test_web_files.py` a varredura de todos os arquivos de `src/cidadolandia/web/`: o HTML não tem `<button`, `<input`, `<form`, `<textarea`, `<select` nem `<a `; nenhum arquivo contém `http://` nem `https://` (FR-021); o CSS não tem `@import` nem `url(` com endereço externo; o JavaScript tem uma única chamada `fetch(` e o endereço dela é `/state`, sem `method:`, e não contém `POST`, `PUT`, `DELETE`, `PATCH`, `XMLHttpRequest`, `WebSocket`, `EventSource`, `sendBeacon`, `localStorage`, `sessionStorage`, `document.cookie` nem `console.` (FR-015, FR-017).
- [X] T027 [P] [US4] Acrescentar a `tests/test_privacy.py`, seguindo o padrão do teste existente: depois de enviar eventos cujo corpo traz o `MARCADOR` (de pasta cadastrada e de fora), `GET /state`, `GET /` e cada arquivo estático não contêm o `MARCADOR` nem a pasta do projeto (`str(api_dir)`) em corpo, cabeçalhos, log capturado (`caplog`) ou saída (`capsys`); o `/state` não tem nenhuma chave além de `projects`, `name`, `state` e `label` (FR-017, SC-009).
- [X] T028 [P] [US4] Acrescentar a `tests/test_state_endpoint.py`: um `GET /state` com o cabeçalho `Origin: http://exemplo.com` responde sem `access-control-allow-origin` (nada de CORS), e um pedido `OPTIONS /state` não libera nenhuma origem. Acrescentar a `tests/test_main.py`, se ainda não houver, a conferência de que `build_server_config(...).host == "127.0.0.1"` continua fixo mesmo com a tela (SC-008).

### Implementation for User Story 4

- [X] T029 [US4] Rodar `.venv/bin/pytest` e `node --test "tests/js/*.test.js"`. Se algum teste de T026 a T028 falhar, corrigir o código da causa (nunca enfraquecer o teste) e anotar qual regra estava furada. Depois conferir à mão o passo 7 do [quickstart.md](./quickstart.md): sem controles na página, só `GET /state` na aba Rede, conexão recusada de outra máquina. Depende de T026, T027 e T028.

**Checkpoint**: tudo passa. Commit sugerido: `test: garante que a tela só observa e é local` (T026 a T029).

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T030 [P] Atualizar `CLAUDE.md`: na lista de Comandos, acrescentar `Testar a tela: node --test "tests/js/*.test.js" (precisa do Node 22.7 ou mais novo)` e o endereço da tela (`http://127.0.0.1:8765/`, porta da configuração); na seção Stack, trocar "Por enquanto o estado aparece só no terminal" para dizer que aparece no terminal e numa página simples no navegador (HTML, CSS e JavaScript sem build), mantendo TypeScript e PixiJS como proposta da tela gráfica de outra feature. Commit: `docs: documenta a tela e o comando de teste js`.
- [X] T031 Seguir o [quickstart.md](./quickstart.md) inteiro num navegador de verdade (passos 3 a 8) e registrar o resultado de cada passo em `specs/002-browser-state-screen/research.md`, no item 11, no mesmo formato do que a feature 001 fez: o que foi confirmado, o que não foi exercitado e qualquer achado que mude o plano. Conferir em especial os três pontos do item 11 (o ícone `data:,` com a política de segurança, a aba em segundo plano e o cancelamento da consulta com `AbortSignal`). Se o `data:,` for bloqueado, trocar por um ícone servido pelo próprio servidor e acrescentar o teste. Commit: `docs: registra a verificação da tela no navegador`.
- [X] T032 [P] Rodar a checagem final e mostrar a saída completa: `.venv/bin/pytest`, `node --test "tests/js/*.test.js"`, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .`. Tudo deve passar, sem avisos. Corrigir só o que a feature quebrou.
- [X] T033 Avisar que a feature está pronta para a sua revisão (constituição, princípio V): resumir o que mudou por história e o que ficou sem teste automático (o `main.js`, só coberto pelo quickstart). Não abrir PR nem mesclar sem você pedir.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: sem dependências. T002 e T003 vêm depois de T001.
- **Foundational (Phase 2)**: depende da Setup. Bloqueia todas as histórias.
- **US1 (Phase 3)**: depende da Foundational.
- **US2 (Phase 4)**: depende da US1 (`main.js` e `state.js`).
- **US3 (Phase 5)**: depende da US2 (`watcher.js` e `main.js`).
- **US4 (Phase 6)**: depende da US3 para a varredura incluir todos os arquivos finais. Os testes podem ser escritos antes.
- **Polish (Phase 7)**: depende das histórias terminadas.

### User Story Dependencies

- **US1 (P1)**: MVP. Mostra os blocos ao abrir a página, sem atualizar sozinha.
- **US2 (P1)**: usa a página da US1 e acrescenta o laço de consulta.
- **US3 (P2)**: usa o laço da US2 e acrescenta limite de tempo, aviso e blocos desatualizados.
- **US4 (P2)**: fixa em teste regras que as outras já cumprem.

### Within Each Story

- Os testes vêm antes e DEVEM falhar antes da implementação (exceto os da US4, que podem passar de imediato).
- Funções puras (`state.js`, `watcher.js`) antes do `main.js`. O `main.js` antes de montar a pasta no `api.py`.

### Parallel Opportunities

- Foundational: T005 e T006 em paralelo (T004 antes, porque T006 usa as fixtures movidas).
- US1: T009 e T010 em paralelo; depois T012 e T013 em paralelo, enquanto T011 segue.
- US3: T019, T020 e T021 em paralelo; depois T022, T023 e T024 em paralelo.
- US4: T026, T027 e T028 em paralelo.
- Polish: T030 e T032 em paralelo.

### Parallel Example: User Story 1

```text
Juntas:   T009 tests/js/state.test.js   |   T010 tests/test_web_files.py
Depois:   T011 web/state.js             (depende de T009)
Juntas:   T012 web/index.html           |   T013 web/screen.css      (independem de T011)
Depois:   T014 web/main.js              (depende de T011 e T012)
Por fim:  T015 montar a pasta web em api.py
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Setup e Foundational (T001 a T008). `/state` já responde e dá para conferir com `curl`.
2. US1 (T009 a T015). Parar e validar: abrir a página e ver os blocos com as cores certas.
3. Mostrar o resultado antes de seguir.

### Incremental Delivery

1. US1: a tela existe, mas é preciso recarregar a página.
2. US2: a tela atualiza sozinha (o que a torna útil ao lado do trabalho).
3. US3: a tela avisa quando não dá para confiar nela.
4. US4: as regras de só observar e só local ficam presas em teste.
5. Polish: documentação, verificação no navegador de verdade e checagem final.

### Notes

- Total: 33 tarefas. Setup 3, Foundational 5, US1 7, US2 3, US3 7, US4 4, Polish 4.
- O único trecho sem teste automático é o `main.js` (ligação com o DOM e o `fetch`). Os passos 4 a 7 do quickstart o cobrem (research.md, item 9).
- Nunca apagar nem enfraquecer um teste para ele passar. Se um teste falha, o código é o que muda.
- Antes de dizer que está pronto, rodar os testes e mostrar o resultado.

---

## Phase 8: Convergence

**Purpose**: o que a avaliação do código contra a spec, o plano e as tarefas encontrou ainda aberto. Nenhuma violação da constituição.

- [X] T034 Fazer as respostas 500 levarem os cabeçalhos de segurança. Primeiro, em `tests/test_state_endpoint.py`, escrever o teste de que um `GET /state` que falha (como o teste do 500 que já existe, com `raise_server_exceptions=False`) responde `500` com `Content-Security-Policy: default-src 'self'` e `X-Content-Type-Options: nosniff` e com corpo genérico, e ver o teste falhar. Depois, em `src/cidadolandia/api.py`, tratar o erro inesperado (por exemplo com um `exception_handler(Exception)` que devolve o 500 genérico com `SECURITY_HEADERS`), sem mexer no `POST /events`, sem logar nada do evento e conferindo que o servidor continua registrando o erro. Hoje o 500 sai sem nenhum cabeçalho (conferido com o `TestClient`), porque o erro passa pelo `ServerErrorMiddleware`, que fica fora do middleware. Commit: `fix: cabeçalhos de segurança também no 500`. per contracts/state-endpoint.md, "Cabeçalhos de todas as respostas" (partial)
- [X] T035 Fechar o FR-014 (lista vazia). (a) Em `tests/test_state_endpoint.py`, testar que uma aplicação com `Tracker([])` e `Config` sem projetos responde `GET /state` com `200` e `{"projects": []}`. (b) Subir um servidor de teste fora do repositório (script no scratchpad que chama `create_app` com um `Tracker` vazio, porque `config.py` recusa zero projetos) e conferir no navegador que a página mostra `Nenhum projeto cadastrado.` e não uma tela em branco; registrar o resultado no `research.md`, item 11. (c) Corrigir o passo 6.3 do `quickstart.md`: ele manda tirar todos os projetos do arquivo e subir o servidor, mas o servidor recusa essa configuração com "nenhum projeto cadastrado" e nunca abre a página. Commits: `test: cobre /state sem projetos` e `docs: corrige o passo da lista vazia`. per FR-014, US1/AC5 (partial)
- [X] T036 Rodar à mão, num navegador de verdade, o que ficou sem verificação, e registrar no `research.md`, item 11: o ícone `data:,` sob a política `default-src 'self'` (console sem bloqueio; se bloquear, trocar por um ícone servido pelo próprio servidor e acrescentar o teste); voltar a uma aba que estava em segundo plano e ver o estado atual em até 2 s (quickstart 6.2); duas abas ao mesmo tempo (6.1); a aba Rede com só `GET /state` depois da página (7.2); a conexão recusada a partir de outra máquina (7.3); e o passo 8, com o Claude Code de verdade. Medir também os tempos: mudança de estado na tela (SC-002, até 2 s), aviso de queda (SC-004, até 5 s) e recuperação (SC-005, até 10 s). Depende de você, porque precisa de abas e de outra máquina. per US2/AC4, SC-002, SC-004, SC-005, research.md item 11 (partial)
- [X] T037 Confirmar que a pasta `web/` entra no pacote instalado, e não só na instalação editável. Numa cópia temporária fora do repositório, construir uma wheel (`pip wheel . --no-deps`) e conferir que `cidadolandia/web/` tem `index.html`, `screen.css`, `state.js`, `watcher.js` e `main.js`. Se faltar algum, corrigir o `package-data` do `pyproject.toml` e acrescentar um teste. A construção precisa baixar o `setuptools` (já é o `build-backend` declarado, mas o `.venv` não o tem), então pedir a sua aprovação antes de rodar. Não foi possível conferir nesta avaliação por falta de rede. per plan: research.md item 4 / T003 (partial)
