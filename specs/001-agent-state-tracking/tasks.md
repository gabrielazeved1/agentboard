---

description: "Lista de tarefas: estado dos agentes por projeto"
---

# Tasks: Estado dos agentes por projeto

**Input**: documentos de design em `specs/001-agent-state-tracking/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: obrigatórios. A constituição (princípio I) exige teste em toda feature. Em cada história, os testes são escritos antes da implementação e DEVEM falhar primeiro.

**Organization**: tarefas agrupadas por história de usuário, para cada uma ser implementada e testada sozinha.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência de tarefa incompleta)
- **[Story]**: história da spec (US1 a US4)
- Todos os caminhos são relativos à raiz do repositório
- Comandos usam o ambiente virtual: `.venv/bin/pytest`, `.venv/bin/ruff`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: projeto Python instalável, com lint, formato e testes funcionando

- [ ] T001 Criar a branch `001-agent-state-tracking` a partir da `main` (`git switch -c 001-agent-state-tracking`). Todo o trabalho desta lista é commitado nela. Nada vai para a `main` sem a sua revisão (constituição, princípio V).
- [ ] T002 Criar `pyproject.toml` na raiz: `requires-python = ">=3.12"`, layout `src/`, dependências de execução `fastapi` e `uvicorn` (sem extras), extra `dev` com `pytest`, `ruff` e `httpx` (todas aprovadas, ver research.md item 10), `setuptools` como backend de build (só de build; aprovação pendente, ver research.md item 10), `[tool.pytest.ini_options]` com `testpaths = ["tests"]` e `pythonpath = ["src"]`, `[tool.ruff]` com `line-length = 100` e `select = ["E", "F", "I", "B"]`
- [ ] T003 [P] Criar `.gitignore` na raiz com `.venv/`, `__pycache__/`, `*.egg-info/`, `.pytest_cache/`, `.ruff_cache/` e `cidadolandia.toml` (a configuração real tem caminhos da máquina)
- [ ] T004 [P] Criar `cidadolandia.example.toml` na raiz, igual ao exemplo de [contracts/config-file.md](./contracts/config-file.md) (seções `[server]`, `[tracking]` e dois `[[project]]`)
- [ ] T005 [P] Criar o pacote vazio `src/cidadolandia/__init__.py`
- [ ] T006 [P] Criar os exemplos de eventos em `tests/fixtures/events/`: `session_start.json`, `user_prompt_submit.json`, `pre_tool_use.json`, `post_tool_use.json`, `permission_request.json`, `notification_permission_prompt.json`, `notification_idle_prompt.json`, `stop.json`, `session_end.json`. Use os campos reais do hook (`session_id`, `cwd`, `hook_event_name`, `transcript_path` e os do evento: `prompt`, `tool_name`, `tool_input`, `notification_type`, `last_assistant_message`, `reason`), com `cwd` igual a `"/caminho/do/projeto"` e `session_id` igual a `"sessao-a"`. Nos campos de texto (`prompt`, `tool_input.command`, `last_assistant_message`) use só o marcador inerte `"MARCADOR-NAO-GRAVAR"`. Nenhum código nem segredo de verdade.
- [ ] T007 Criar o ambiente e conferir a ferramenta: `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`, depois `.venv/bin/ruff check .` (sem erros) e `.venv/bin/pytest` (nenhum teste coletado, sem erro de importação). Depende de T002 e T005.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: leitura e validação da configuração e utilitários de teste. Todas as histórias dependem dos projetos cadastrados.

**⚠️ CRITICAL**: nenhuma história começa antes desta fase terminar.

- [ ] T008 [P] Criar `tests/conftest.py` com: a função `load_event(name, **overrides)`, que lê `tests/fixtures/events/<name>.json` e troca campos de primeiro nível (por exemplo `cwd`, `session_id`); a classe `FakeClock`, com `__call__()` devolvendo o tempo atual e `advance(seconds)`; e a fixture `projects_dir(tmp_path)`, que cria pastas reais de projeto sob `tmp_path` para os testes
- [ ] T009 [P] Escrever `tests/test_config.py` (deve falhar antes de T010). Casos: arquivo válido com `[[project]]` retorna projetos com `path` já resolvido (`~` expandido, caminho absoluto); padrões `port = 8765` e `silence_seconds = 300` quando ausentes; `ConfigError` com mensagem em português para cada violação: nenhum projeto, `name` ausente ou vazio, `path` ausente, `name` repetido, `path` repetido (inclusive quando só difere por `~` ou barra final), `path` que não é uma pasta existente, `port` fora de 1 a 65535, `silence_seconds` menor ou igual a 0, TOML inválido, arquivo inexistente. Cada mensagem cita o valor ou o número do projeto com problema e não imprime o conteúdo do arquivo.
- [ ] T010 Implementar `src/cidadolandia/config.py`: `@dataclass(frozen=True) Project(name, path)`, `Config(projects, port, silence_seconds)`, `ConfigError(Exception)` e `load_config(path)` com `tomllib`, seguindo [contracts/config-file.md](./contracts/config-file.md). Regras do [data-model.md](./data-model.md): `name`: "texto não vazio, único entre os projetos"; `path`: "pasta existente, única entre os projetos, guardada já resolvida (`~` expandido, caminho absoluto)". Valida `port` entre 1 e 65535 e `silence_seconds` maior que 0. Não aceita `host` (o endereço é fixo). Depende de T009.

**Checkpoint**: `.venv/bin/pytest tests/test_config.py` passa. Dá para começar as histórias.

---

## Phase 3: User Story 1 - Ver o estado de cada projeto no terminal (Priority: P1) 🎯 MVP

**Goal**: eventos dos hooks chegam por HTTP, mudam o estado do projeto (trabalhando, esperando você, parado) e a tabela aparece no terminal.

**Independent Test**: com um projeto cadastrado, enviar `user_prompt_submit`, `permission_request` e `stop` de uma sessão e conferir `trabalhando`, `esperando você` e `parado` na tabela e na resposta `204`.

### Tests for User Story 1 (escrever primeiro, devem falhar) ⚠️

- [ ] T011 [P] [US1] Escrever `tests/test_tracker.py` para `Tracker`. Casos, conforme a tabela de transições do [data-model.md](./data-model.md): `SessionStart` cria a sessão como parado; `UserPromptSubmit`, `PreToolUse` e `PostToolUse` levam a trabalhando; `PermissionRequest` leva a esperando; `Notification` com `notification_type` `permission_prompt` ou `elicitation_dialog` leva a esperando, e `idle_prompt` ou outro tipo não tem efeito; `Stop` leva a parado; `SessionEnd` remove a sessão; evento de estado de sessão desconhecida cria a sessão; evento ignorado não muda nem o `last_event_at`; projeto sem sessões é parado; `Session` guarda só `session_id`, `project`, `state` e `last_event_at` (conferir `dataclasses.fields`); prioridade do projeto `esperando > trabalhando > parado` com sessões diferentes (FR-005); eventos fora de ordem: o estado final é o do último evento recebido da sessão; sessão conhecida que manda evento com `project=None` ou com outro projeto continua no projeto onde começou (spec, Edge Cases); sessão desconhecida com `project=None` é ignorada e nada é guardado.
- [ ] T012 [P] [US1] Escrever `tests/test_projects.py` para `find_project(cwd, projects)`: `cwd` igual à pasta do projeto, subpasta dele, projetos aninhados (vence o de caminho mais longo), pasta não cadastrada devolve `None`, `cwd` vazio ou relativo devolve `None`.
- [ ] T013 [P] [US1] Escrever `tests/test_display.py` para `render(...)`: mostra todos os projetos de uma vez, na ordem da configuração, cada um com nome e rótulo em português (`trabalhando`, `esperando você`, `parado`, `sem sinal`); e para `run_display(...)` (via `asyncio.run`, sem pytest-asyncio): uma exceção ao montar o estado é registrada sem derrubar o laço, que continua e desenha na iteração seguinte; um estado novo é desenhado na iteração seguinte (`interval` pequeno); um `write` que bloqueia (preso em um `threading.Event`) não impede outra corrotina de rodar no mesmo laço de eventos, o que prova que a escrita não o bloqueia (FR-015).
- [ ] T014 [P] [US1] Escrever `tests/test_api.py` com `TestClient(app, base_url="http://127.0.0.1")` (o `TrustedHostMiddleware` rejeita o `Host` padrão `testserver`), seguindo [contracts/events-endpoint.md](./contracts/events-endpoint.md): evento válido de projeto cadastrado responde `204` com corpo vazio e muda o estado; campos extras do corpo são ignorados; tipo de evento desconhecido responde `204` sem efeito; corpo sem `session_id`, `cwd` ou `hook_event_name` e JSON inválido respondem `422` com exatamente `{"detail": "evento inválido"}` e sem repetir nada do que foi enviado (testar com o marcador); `Host` `exemplo.com` responde `400`; `Host` `localhost` é aceito; evento malformado (`422`) não muda nenhum estado; evento de sessão já conhecida com `cwd` fora de qualquer projeto cadastrado continua atualizando o projeto dela.
- [ ] T015 [P] [US1] Escrever `tests/test_main.py`: `main(["--config", <arquivo inválido>])` retorna código diferente de 0 e escreve a mensagem de erro em português em `stderr`, sem subir servidor; `build_server_config(config, app)` devolve `uvicorn.Config` com `host == "127.0.0.1"` (fixo), `port` igual ao da configuração, `access_log` falso e `log_level == "warning"`.

### Implementation for User Story 1

- [ ] T016 [P] [US1] Implementar `src/cidadolandia/tracker.py`: enum `SessionState` (`WORKING`, `WAITING`, `STOPPED`) e enum `ProjectState` (esses três mais `NO_SIGNAL`, que só passa a ser calculado em US3); `Session` com `session_id`, `project`, `state`, `last_event_at`; `Tracker(project_names, silence_seconds, clock=time.monotonic)` com `apply(project, session_id, hook_event_name, notification_type=None)` (`project` é o projeto resolvido pela pasta do evento, ou `None`; se a sessão já existe, o evento vale para o projeto dela e `project` é ignorado; se a sessão é desconhecida e `project` é `None`, o evento é ignorado e nada é guardado) e `project_states()` devolvendo o estado de cada projeto na ordem recebida. Estado do projeto com a prioridade `waiting > working > no_signal > stopped`, e `stopped` se não houver sessões. Nunca guarda `cwd`, prompt nem outro campo do evento.
- [ ] T017 [P] [US1] Implementar `src/cidadolandia/projects.py`: `find_project(cwd, projects)` devolve o `Project` cadastrado de caminho mais longo que contém `cwd`, ou `None`. Sem cache (FR-010: nada sobre pastas não cadastradas é guardado).
- [ ] T018 [US1] Implementar `src/cidadolandia/display.py` (usa `ProjectState`; depende de T016): `render(states, now)` devolve o texto da tabela, com cor ANSI por estado e rótulos em português; `run_display(get_states, write, interval=1.0)` laço assíncrono que limpa a tela e redesenha a cada `interval`, escrevendo com `asyncio.to_thread(write, texto)` para uma saída travada não parar o servidor (FR-015); uma exceção em uma iteração é registrada (só o tipo do erro, nunca dados de evento) e o laço segue.
- [ ] T019 [US1] Implementar `src/cidadolandia/api.py`: `create_app(config, tracker)` com `POST /events` (modelo Pydantic lendo só `session_id`, `cwd`, `hook_event_name` e `notification_type`; resolve o projeto com `find_project` (pode dar `None`); chama `tracker.apply` com ele; responde `204` sem corpo), tratador de `RequestValidationError` com a resposta fixa `422 {"detail": "evento inválido"}`, `TrustedHostMiddleware` com `allowed_hosts=["127.0.0.1", "localhost"]` e `lifespan` que inicia e cancela a tarefa `run_display`. Nenhum log do corpo. Depende de T016, T017 e T018.
- [ ] T020 [US1] Implementar `src/cidadolandia/__main__.py`: `main(argv=None)` com `--config` (padrão `cidadolandia.toml`), que carrega a configuração (em `ConfigError`, escreve a mensagem em `stderr` e retorna 1), cria o `Tracker` e o app e sobe o Uvicorn; `build_server_config(config, app)` com `host="127.0.0.1"` escrito no código, `log_level="warning"` e `access_log=False`. Depende de T010 e T019.

**Checkpoint**: `.venv/bin/pytest` passa. O MVP funciona: subir o servidor e seguir a tabela do [quickstart.md](./quickstart.md), passo 4.

---

## Phase 4: User Story 2 - Várias sessões e worktrees no mesmo projeto (Priority: P2)

**Goal**: sessões de um mesmo projeto, inclusive em worktrees, se resumem num estado só, e "esperando você" vence.

**Independent Test**: duas sessões no mesmo projeto, uma delas com `cwd` de uma worktree, uma trabalhando e outra esperando: o projeto aparece como `esperando você`.

### Tests for User Story 2 (escrever primeiro) ⚠️

- [ ] T021 [P] [US2] Acrescentar a `tests/test_tracker.py` os casos de resumo (FR-005): uma sessão esperando e outra trabalhando dão esperando; quando a que esperava passa a parado, o projeto vira trabalhando; duas sessões paradas dão parado; sessão que termina (`SessionEnd`) deixa de contar. A prioridade básica já é testada em T011. Aqui entram os cenários com mais de uma sessão e com `SessionEnd`, que devem passar com o código de T016; se algum falhar, o erro é de T016.
- [ ] T022 [P] [US2] Acrescentar a `tests/test_projects.py` os casos de worktree, com repositórios falsos em `tmp_path`: repositório principal com pasta `.git`, worktree com arquivo `.git` contendo `gitdir: <principal>/.git/worktrees/<nome>`; worktree fora da pasta do projeto resolve para o projeto; subpasta da worktree resolve para o projeto; worktree de repositório não cadastrado devolve `None`; arquivo `.git` malformado (sem linha `gitdir:` ou sem `/worktrees/`) devolve `None` sem lançar erro; sem `.git` em nenhuma pasta acima cai na regra de contenção; nenhum subprocesso é executado (patch de `subprocess` que falha o teste se chamado).
- [ ] T023 [P] [US2] Acrescentar a `tests/test_api.py` o caso de ponta a ponta: eventos de duas sessões, uma com `cwd` da worktree, atualizam o mesmo projeto e a tabela não ganha projeto novo.

### Implementation for User Story 2

- [ ] T024 [US2] Em `src/cidadolandia/projects.py`, estender `find_project` conforme [research.md](./research.md) item 6: candidatos = `cwd` e, se `cwd` estiver numa worktree, a raiz do repositório principal. Achar a worktree subindo as pastas a partir de `cwd` até um `.git`; se for arquivo, ler a linha `gitdir:` e tomar como raiz a pasta que contém o `.git` do trecho antes de `/worktrees/`. Escolher o projeto cadastrado de caminho mais longo que contém algum candidato. Só ler arquivos, nunca executar `git`. Formato inesperado é ignorado. Depende de T022.

**Checkpoint**: US1 e US2 passam juntas. Quickstart passo 5.

---

## Phase 5: User Story 3 - Sessão que some vira sem sinal (Priority: P3)

**Goal**: uma sessão ativa sem eventos além do tempo limite aparece como `sem sinal`, e volta ao normal com um evento novo.

**Independent Test**: com `silence_seconds` pequeno e relógio de teste, deixar uma sessão trabalhando sem eventos além do limite e ver `sem sinal`; enviar um evento e ver o estado do evento.

### Tests for User Story 3 (escrever primeiro) ⚠️

- [ ] T025 [P] [US3] Acrescentar a `tests/test_tracker.py`, usando `FakeClock`: sessão trabalhando e sessão esperando passam a sem sinal quando `agora - last_event_at` é maior que `silence_seconds` (exatamente no limite ainda não); sessão parada nunca vira sem sinal; novo evento de sessão sem sinal volta ao estado que o evento indica; prioridade com várias sessões: trabalhando vence sem sinal, sem sinal vence parado, esperando vence todos.
- [ ] T026 [P] [US3] Acrescentar a `tests/test_display.py` que `render` mostra `sem sinal` para `ProjectState.NO_SIGNAL`, com cor própria. O rótulo já existe desde T018, então este teste deve passar de saída.

### Implementation for User Story 3

- [ ] T027 [US3] Em `src/cidadolandia/tracker.py`, fazer `project_states()` tratar como `NO_SIGNAL` a sessão em `WORKING` ou `WAITING` cujo `last_event_at` é mais velho que `silence_seconds` pelo `clock` recebido. O estado guardado não muda (`NO_SIGNAL` só é calculado ao mostrar, [data-model.md](./data-model.md)). Depende de T025.

**Checkpoint**: US1 a US3 passam. Quickstart passo 4, linha do tempo limite (use `silence_seconds = 10`).

---

## Phase 6: User Story 4 - Ignorar pastas não cadastradas (Priority: P3)

**Goal**: eventos de pastas não cadastradas não mudam a tela e não deixam registro.

**Independent Test**: enviar eventos de uma pasta não cadastrada e conferir `204`, tabela igual e nada guardado sobre eles.

Esta história já é atendida pela estrutura do US1: `find_project` devolve `None`, a API responde `204` e o `Tracker` ignora o evento de sessão desconhecida sem guardar nada. A tarefa abaixo só trava esse comportamento com um teste. Se o teste falhar, corrigir `src/cidadolandia/api.py`.

- [ ] T028 [P] [US4] Acrescentar a `tests/test_api.py`: evento de `cwd` não cadastrado (e com `session_id` novo) responde `204`; `Tracker.project_states()` é igual antes e depois; o `Tracker` não tem nenhuma sessão; o `cwd` e o `session_id` do evento não aparecem em `repr(tracker)` nem em `vars` do app. Cobre FR-010 e SC-005.

**Checkpoint**: as quatro histórias passam.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: o que vale para todas as histórias e a validação final

- [ ] T029 [P] Escrever `tests/test_privacy.py` (SC-007, princípio IV): enviar todos os exemplos de `tests/fixtures/events/` (cada um com `cwd` de projeto cadastrado, e uma rodada com `cwd` não cadastrado) e provar que o marcador `MARCADOR-NAO-GRAVAR` não aparece nas respostas, em `caplog`, em `capsys` (saída e erro), nem em `repr` do `Tracker` e dos objetos `Session`.
- [ ] T030 [P] Atualizar `CLAUDE.md`: na seção "Comandos", preencher instalar (`python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`), rodar (`.venv/bin/python -m cidadolandia --config cidadolandia.toml`), testar (`.venv/bin/pytest`) e lint (`.venv/bin/ruff check . && .venv/bin/ruff format --check .`); na seção "Stack", confirmar Python com FastAPI e Uvicorn no servidor e manter TypeScript e PixiJS como proposta para a tela, que é outra feature.
- [ ] T031 Rodar `.venv/bin/ruff format .`, `.venv/bin/ruff check .` e `.venv/bin/pytest` e mostrar a saída completa. Corrigir tudo o que aparecer, sem apagar nem enfraquecer teste.
- [ ] T032 Seguir o [quickstart.md](./quickstart.md) passos 1 a 5 com o servidor de verdade e `curl`, conferindo cada linha "Esperado".
- [ ] T033 Com o usuário, seguir o quickstart passo 6 com o Claude Code de verdade (configurar os hooks do [contrato](./contracts/events-endpoint.md), conferir servidor desligado e travado, vazamento e os dois pontos do [research.md](./research.md) item 11) e registrar o resultado nesse item. Se a pergunta do Claude ao usuário não aparecer como `esperando você`, abrir tarefa nova para o evento que faltar.
- [ ] T034 Mostrar o resultado de T031 e o diff da branch e parar para a sua revisão. Só abrir PR se você pedir. Nunca mesclar (constituição, princípio V).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: sem dependências
- **Foundational (Phase 2)**: depende do Setup e bloqueia todas as histórias
- **US1 (Phase 3)**: depende da Foundational. É o MVP.
- **US2 (Phase 4)**: depende de US1 (estende `projects.py` e `test_api.py`)
- **US3 (Phase 5)**: depende de US1 (estende `tracker.py`)
- **US4 (Phase 6)**: depende de US1 (só testa a API)
- **Polish (Phase 7)**: depende de todas as histórias

### User Story Dependencies

- US2, US3 e US4 não dependem uma da outra, só do US1. As três mexem em arquivos que já existem, então em equipe pequena é mais simples fazê-las em sequência, na ordem de prioridade.

### Within Each User Story

- Testes primeiro, vendo falhar, depois implementação
- `tracker.py`, `projects.py` e `display.py` antes de `api.py`; `api.py` antes de `__main__.py`

### Parallel Opportunities

- Setup: T003, T004, T005 e T006
- Foundational: T008 e T009
- US1, testes: T011 a T015. Implementação: T016 e T017 (T018 espera T016).
- US2, testes: T021, T022 e T023
- US3, testes: T025 e T026
- Polish: T029 e T030

---

## Parallel Example: User Story 1

```text
# Todos os testes do US1 juntos (arquivos diferentes):
Task: "Escrever tests/test_tracker.py"
Task: "Escrever tests/test_projects.py"
Task: "Escrever tests/test_display.py"
Task: "Escrever tests/test_api.py"
Task: "Escrever tests/test_main.py"

# Os dois módulos sem dependência entre si (display.py espera o tracker.py):
Task: "Implementar src/cidadolandia/tracker.py"
Task: "Implementar src/cidadolandia/projects.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup (T001 cria a branch; nada vai para a `main` sem a sua revisão)
2. Phase 2: Foundational
3. Phase 3: User Story 1
4. **PARAR e validar**: `.venv/bin/pytest` e quickstart passo 4
5. Mostrar o resultado antes de seguir

### Incremental Delivery

1. Setup + Foundational
2. US1 (MVP), validar
3. US2 (worktrees e várias sessões), validar
4. US3 (sem sinal), validar
5. US4 (pastas não cadastradas), validar
6. Polish e quickstart com o Claude Code de verdade

---

## Notes

- Commits: um por mudança lógica, uma linha de até uns 50 caracteres, prefixos `feat`, `fix`, `test`, `refactor`, `docs` ou `chore`, sem `Co-Authored-By`. Teste e implementação da mesma tarefa ficam em commits separados (`test:` e `feat:`).
- Teste que falha primeiro: rodar `.venv/bin/pytest <arquivo>` e ver a falha antes de implementar.
- Nunca apagar nem enfraquecer um teste para ele passar.
- Dependências: só as de [research.md](./research.md) item 10. Qualquer outra pede aprovação.
- Limite conhecido, fora desta lista: sessão que some sem `SessionEnd` fica sem sinal para sempre (research.md item 9).
