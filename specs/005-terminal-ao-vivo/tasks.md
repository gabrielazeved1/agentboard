---

description: "Lista de tarefas: terminal ao vivo (somente leitura)"
---

# Tasks: Terminal ao vivo (somente leitura)

**Input**: documentos de design em `specs/005-terminal-ao-vivo/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/terminal-api.md](./contracts/terminal-api.md), [contracts/terminal-screen.md](./contracts/terminal-screen.md), [test-changes.md](./test-changes.md), [quickstart.md](./quickstart.md)

**Tests**: obrigatórios. A constituição (princípio I) exige teste em toda feature. Em cada história, os testes são escritos antes da implementação e DEVEM falhar primeiro. Python: `.venv/bin/pytest`. Tela: `node --test "tests/js/*.test.js"`. Ponto de partida medido em 2026-12-26 no branch `feature/tela-pastas`: `pytest` 251 passam, `node --test` 110 passam, `ruff check` e `ruff format --check` limpos. O tmux de verdade **não** está instalado nesta máquina: todo teste automático usa o tmux falso (`tests/fake_tmux.py`), e o que depende do tmux real fica no [quickstart](./quickstart.md), seção 4.

**Organization**: tarefas agrupadas por história da spec (US1 a US7). As quatro primeiras são P1 e dependem umas das outras, por isso as fases seguem a ordem de dependência: **US3** (ligado e token) → **US1** (ver ao vivo) → **US4** (só leitura) → **US2** (tela cheia) → **US5** → **US6** → **US7**. Cada fase termina com os testes verdes e um checkpoint de commit. O MVP é as fases 1 a 6 (US3, US1, US4 e US2): sem US4 a feature **não** pode ser usada, porque é ela que garante que nada chega à sessão.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência de tarefa incompleta)
- **[Story]**: história da spec (US1 a US7). Setup, Foundational e Polish não têm
- Todos os caminhos são relativos à raiz do repositório
- Comandos usam o ambiente virtual: `.venv/bin/pytest`, `.venv/bin/ruff`
- **Dependências aprovadas por você em 2026-12-26** e só estas: `websockets>=13.0` (Python) e o xterm.js 6.0.0 copiado. Nada de `package.json`, `npm install` no projeto nem outra biblioteca.
- Comentários em código, CSS, HTML, TOML e Python só com letras minúsculas, e só o porquê do que não for óbvio. Código em inglês, textos da tela em português.
- **Regra dos testes trocados** ([test-changes.md](./test-changes.md), aprovada por você): nenhum teste sai sem o equivalente ao lado, e nenhuma verificação fica mais fraca. Só se libera o que a spec 005 liberou. Se um limite de teste não passar, muda-se o código, nunca o limite.
- **Regras de segurança** (valem em toda tarefa): nenhum comando por shell (`asyncio.create_subprocess_exec` com lista de argumentos, nunca `shell=True`, `os.system`, `subprocess.run(str)`); o servidor só escreve no PTY **nunca**; o token e o conteúdo de terminal nunca vão a `logging`, `print` (exceto a linha do token na tela do terminal), disco, `localStorage`, `sessionStorage`, cookie nem `history.state`; o JavaScript só escreve atributos, classes e texto (nunca `style`, `innerHTML`, `console.`).
- Commits: uma linha de até uns 50 caracteres, um por mudança lógica, prefixo `feat`, `fix`, `test`, `refactor`, `docs` ou `chore`, sem `Co-Authored-By` nem link de sessão. Cada commit deixa os testes verdes. Não adicionar `.vscode/`.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: partir de um ponto conhecido e instalar a dependência aprovada

- [X] T001 Conferir o ponto de partida: `git branch --show-current` mostra `feature/tela-pastas`. Rodar `.venv/bin/pytest` (esperado 251 passam), `node --test "tests/js/*.test.js"` (110), `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .`, e anotar que passam. Se algo falhar, parar e avisar, sem consertar nesta feature. Depois `git switch -c feature/terminal-ao-vivo`, porque esta feature depende da 004, ainda não mesclada.
- [X] T002 Commitar os documentos da feature: `git add specs/005-terminal-ao-vivo .specify/feature.json` e `git commit -m "docs: especifica e planeja o terminal ao vivo"`.
- [X] T003 Em `pyproject.toml`, acrescentar `"websockets>=13.0",` em `dependencies` (depois de `"uvicorn",`), sem mexer no resto. Rodar `.venv/bin/pip install -e ".[dev]"` e conferir com `.venv/bin/python -c "import websockets; print(websockets.__version__)"`. Rodar `.venv/bin/pytest` (251 passam). Commitar: `chore: adiciona a dependência websockets`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: o que todas as histórias usam: a regra de "sessão de qual projeto", o tmux falso, a chamada ao tmux e o módulo puro do fragmento. Nada aqui muda o que o usuário vê.

**⚠️ CRITICAL**: nenhuma história começa antes desta fase.

### Sessão de qual projeto

- [X] T004 [P] Em `tests/test_projects.py`, acrescentar testes de `deepest_containing(places, projects)` (função nova de `cidadolandia.projects`; recebe uma lista de pastas já resolvidas e a lista de `Project`; devolve o projeto de caminho mais fundo que contém alguma delas, ou `None`): pasta igual à do projeto; subpasta; dois projetos aninhados (vence o mais fundo, para qualquer ordem da lista); pasta de fora devolve `None`; pasta que só começa com o mesmo texto (`/p/api2` não é de `/p/api`); lista de pastas vazia devolve `None`. Os testes de `find_project` de hoje **não mudam**. Rodar e ver falhar (a função não existe).
- [X] T005 Em `src/cidadolandia/projects.py`, extrair `deepest_containing(places, projects)` do final de `find_project` (o `containing = [...]` e o `max(..., key=len(project.path.parts), default=None)`) e fazer `find_project` chamá-la. Sem mudar o comportamento de `find_project`. Rodar `.venv/bin/pytest tests/test_projects.py` (os antigos e os novos passam). Commitar: `refactor: extrai deepest_containing de find_project`.

### O tmux falso e a chamada ao tmux

- [X] T006 Criar `tests/fake_tmux.py`, um script Python executável (shebang `#!/usr/bin/env python3`, só biblioteca padrão) que imita o tmux **sem nunca tocar num tmux de verdade**. Lê o cenário do arquivo JSON apontado por `FAKE_TMUX_SCENARIO` (`{"version": "tmux 3.4", "server": true, "sessions": [{"name", "path", "columns", "rows", "status": "on"}]}`) e anota cada chamada, uma linha JSON com o `argv` e `"TMUX" in os.environ`, no arquivo de `FAKE_TMUX_LOG`. Comandos: `-V` imprime `version`; `list-sessions -F <formato>` com `server: false` escreve `no server running on /tmp/fake` no `stderr` e sai com 1, senão imprime uma linha por sessão trocando só `#{session_name}`, `#{window_width}`, `#{window_height}` e `#{pane_current_path}` no formato recebido; `show-options -v -A -t =<nome> status` imprime o `status` da sessão (ou sai com 1 se ela não existe); **qualquer outro argumento sai com código 2 e uma linha `fake tmux: argumento inesperado` no `stderr`**, assim um comando fora do contrato quebra o teste. O `attach-session` entra na T030 (US1), e por enquanto cai no "inesperado".
- [X] T007 Em `tests/conftest.py`, acrescentar fixtures: `fake_tmux_scenario` (grava o cenário padrão em `tmp_path/"cenario.json"` com duas sessões, `api-dev` e `api-testes`, na pasta `api_dir` e numa subpasta dela, `columns` 200 e `rows` 50, `status` `"on"`, e devolve um objeto com `.path`, `.update(**mudanças)` que relê e regrava o JSON, e `.calls()` que lê o log), e `fake_tmux` (cria `tmp_path/"bin"/"tmux"` como um script `#!<sys.executable>` que faz `runpy` de `tests/fake_tmux.py`, `chmod 0o755`, e devolve o caminho; ajusta `FAKE_TMUX_SCENARIO` e `FAKE_TMUX_LOG` com `monkeypatch.setenv`). Nenhuma fixture inicia processo sozinha.
- [X] T008 [P] Escrever `tests/test_tmux.py` (devem falhar: `cidadolandia.tmux` não existe) para a classe `Tmux(executable)` com métodos assíncronos `status()`, `list_sessions()` e `status_lines(name)`, e a função pura `parse_sessions(text)`:
  - `parse_sessions` lê `nome<TAB>colunas<TAB>linhas<TAB>caminho` dividindo em no máximo 4 partes (caminho com tabulação fica inteiro) e devolve `TmuxSession(name, columns, rows, path)`. **Descarta** a linha que não tem 4 partes, com `name` vazio, com colunas ou linhas que não são inteiros "maiores que 0 e até 500", e com caminho "vazio ou relativo". O `path` volta como `Path` resolvido.
  - `status()` devolve `ok`, `missing` (executável não existe), `old` (menor que 3.2) ou `no_server`. A versão lê `3.4`, `3.3a`, `next-3.5`, `3.2`, `3.1c`, `2.9`, `master` (este vale como novo) e lixo (`old`). Cache de 30 s da versão, com relógio injetável.
  - `list_sessions()`: executável ausente, código 1 com "no server running" ou "error connecting", e tempo de 2 s estourado (usar o falso com `sleep`) viram resultado `no_server`/`missing` sem exceção. Uma saída ruim com outro código vira `no_server` e registra com `logger.error` **só o tipo**, nunca o texto do tmux.
  - `status_lines(name)`: `off` → 0, `on` → 1, `2` a `5` → o número, qualquer outra coisa → 1.
  - Os argumentos exatos de cada chamada estão em [contracts/terminal-api.md](./contracts/terminal-api.md) ("O que o servidor pede ao tmux") e o teste os confere pelo log do falso: `-V`; `list-sessions -F "#{session_name}\t#{window_width}\t#{window_height}\t#{pane_current_path}"`; `show-options -v -A -t =<nome> status`. O ambiente do processo **não** tem `TMUX` (o teste define `TMUX=/x` no ambiente do teste e o falso registra que sumiu), mas tem `TERM=xterm-256color`.
  - `test_the_code_never_uses_a_shell_and_only_these_tmux_verbs`: lê `src/cidadolandia/tmux.py` e `src/cidadolandia/viewer.py` e confere que não aparecem `shell=True`, `os.system`, `os.popen`, `subprocess.run`, `subprocess.Popen`, nem os verbos `send-keys`, `kill-session`, `kill-server`, `new-session`, `resize-window`, `resize-pane`, `select-window`, `select-pane`, `detach-client`, `run-shell`, `pipe-pane`; e que os únicos verbos do tmux usados são `-V`, `list-sessions`, `show-options` e `attach-session`.
- [X] T009 Criar `src/cidadolandia/tmux.py` para T008 passar: `TmuxSession` (dataclass congelada), `parse_sessions`, `parse_version`, `Tmux` com `asyncio.create_subprocess_exec(executable, *args, env=clean_env(), stdout=PIPE, stderr=PIPE)` e `asyncio.wait_for(..., 2)`. `clean_env()` = só `PATH`, `HOME`, `LANG`, `LC_ALL`, `TMUX_TMPDIR` do ambiente atual, mais `TERM=xterm-256color` e `COLORTERM=truecolor`, **sem `TMUX`**. `Tmux.find()` usa `shutil.which("tmux")`, e sem ele o executável fica `None` e `status()` devolve `missing`. Nenhuma exceção sobe para quem chama. Rodar `.venv/bin/pytest tests/test_tmux.py tests/conftest.py`. Commitar: `test: cria o tmux falso` e `feat: chama o tmux sem shell`.

### Sessões de um projeto

- [X] T010 [P] Escrever `tests/test_terminal_sessions.py` (deve falhar) para `sessions_of_project(projects, project_name, tmux_sessions)` de `cidadolandia.terminals`: devolve, na ordem recebida, só as sessões cuja pasta pertence ao projeto pelo `deepest_containing`. Casos: sessão na pasta do projeto, em subpasta, em projeto aninhado (aparece só no mais fundo, e nunca nos dois), de fora do projeto, link simbólico para dentro do projeto (resolve), pasta que só começa com o mesmo nome (`api2`), projeto inexistente (lista vazia). Resultado: `ProjectSession(name, columns, rows)` **sem o caminho** (o teste confere que o `repr` não contém nenhuma pasta). **Não** segue worktrees do git (uma sessão numa worktree fora da pasta do projeto não é do projeto).
- [X] T011 Criar `src/cidadolandia/terminals.py` com `ProjectSession` e `sessions_of_project`, usando `deepest_containing` e `Project.path`. Só isto por enquanto (o `TerminalAccess` entra na US3). Fazer T010 passar e commitar: `feat: associa as sessões do tmux ao projeto`.

### O fragmento da página

- [X] T012 [P] Escrever `tests/js/terminal-link.test.js` (deve falhar: o módulo não existe) para `src/cidadolandia/web/terminal-link.js`, funções puras: `buildLink({project, session, token, embed})` devolve o fragmento `#project=…&session=…[&token=…][&embed=1]` com `encodeURIComponent`; `parseLink(hash)` devolve `{project, session, token, embed}` (campos ausentes viram `null`/`false`; fragmento vazio, sem `#`, com chaves repetidas ou com `%` quebrado não lança erro e vira tudo `null`); `stripToken(hash)` devolve o fragmento sem `token`, mantendo os outros campos e a ordem; `windowName(project, session)` = `cidadolandia:` + `encodeURIComponent(project)` + `/` + `encodeURIComponent(session)`; `windowTitle(project, session)` = `<projeto> · <sessão> — Cidadolândia`. Ida e volta (`buildLink` → `parseLink`) sem mudar nada com nomes com espaço, acento, `#`, `&`, `=`, `%`, `/` e emoji. O mesmo nome de projeto e sessão sempre dá o mesmo `windowName`. `applyHashChange({ current, hash })`, com `current = {project, session, state}`: devolve `{ token, switchTo, reconnect }`, onde `token` é o do fragmento (ou `null`), `switchTo` é `{project, session}` quando o fragmento traz um projeto e uma sessão **diferentes** dos atuais (senão `null`), e `reconnect` é verdadeiro só quando há `token` novo, `switchTo` é `null` e `current.state` é `stale`, `ended` ou `needs-token` (com `live` e os mesmos projeto e sessão, `reconnect` é falso); fragmento sem token e sem mudança devolve `{ token: null, switchTo: null, reconnect: false }`.
- [X] T013 Criar `src/cidadolandia/web/terminal-link.js` para T012 passar (inclui `applyHashChange`), só funções exportadas, sem tocar em `window` nem `document` (o navegador chega por parâmetro nas tarefas seguintes). Rodar `node --test "tests/js/*.test.js"` e `.venv/bin/ruff check .`. Commitar: `test: cobre o fragmento do terminal` e `feat: lê e monta o fragmento do terminal`.

**Checkpoint**: nada mudou na tela nem nas rotas. `pytest` e `node --test` verdes e acima do ponto de partida. A US3 pode começar.

---

## Phase 3: User Story 3 - Só funciona quando ligado e com o token (Priority: P1) 🎯 base de segurança

**Goal**: sem `--view-terminals` nada de terminal sai do servidor. Com ela, o servidor gera o token, mostra o link na tela do terminal, e a página pede o token antes de qualquer outra coisa. Pedidos sem token, com token errado ou de outro site são recusados.

**Independent Test**: subir sem a opção e ver "desligada" ao clicar numa pasta; subir com ela, ver o link na tela do terminal, abrir sem `#token` e ver o pedido do token, errar e acertar o token, e conferir com `curl` as recusas (sem token 401, `Origin` de outro site 403).

### Tests (escrever antes, devem falhar)

- [X] T014 [P] [US3] Escrever `tests/test_terminal_access.py` para `TerminalAccess` e para as rotas HTTP (a parte do WebSocket vem na US1). `TerminalAccess` (de `cidadolandia.terminals`): `enabled` "`False` por padrão"; com `enabled`, `token` é de `secrets.token_urlsafe(32)` (43 caracteres, só `A-Za-z0-9_-`) e muda a cada criação; sem `enabled`, `token` é `None`; `accepts_token` é falso para vazio, `None`, tipo errado (número, lista), token quase certo e maiúscula trocada, e verdadeiro só para o exato; `accepts_origin` aceita só `http://127.0.0.1:<porta>` e `http://localhost:<porta>` e recusa `https://`, outra porta, `http://127.0.0.1.evil.com`, `null` e vazio. Rotas (cliente de `conftest.py`, `base_url="http://127.0.0.1"`):
  - `GET /terminals/status` sem token responde 200 `{"enabled": false}` desligado e `{"enabled": true}` ligado, só esse campo, com `Cache-Control: no-store`.
  - `GET /terminals/sessions?project=api`, **desligado**, com o token e com qualquer `Origin`: 403 `{"detail":"visualização desligada"}`, e o falso **não** foi chamado.
  - Ligado: sem `Authorization`, com `Bearer` errado, com esquema errado (`Basic`) e com `Bearer ` vazio: 401 `{"detail":"token inválido"}`; com `Origin: https://exemplo.com` e token certo: 403 `{"detail":"origem não permitida"}`; com `Origin: http://127.0.0.1:8765`: segue; sem `Origin`: segue; `Host: evil.com`: 400 (o `TrustedHostMiddleware` de hoje); projeto que não existe, com o token certo: 404 `{"detail":"projeto não encontrado"}`; sem o parâmetro `project`: 404 (ou 422 fixo que não repete o valor).
  - Ordem das conferências: desligado + `Origin` ruim + sem token responde "desligada"; ligado + `Origin` ruim + sem token responde "origem não permitida"; ligado + `Origin` ok + sem token responde 401.
  - 200: `{"tmux": "ok", "sessions": [{"name": "api-dev", "columns": 200, "rows": 50}, ...]}` na ordem do falso, **só** as sessões do projeto `api`, **nenhum caminho** em nenhum lugar do corpo (o teste procura `str(api_dir)` e `tmp_path`), `Cache-Control: no-store`; falso com `server: false` → `{"tmux": "no_server", "sessions": []}`; com a versão `tmux 3.1` → `{"tmux": "old", "sessions": []}`; sem o executável → `{"tmux": "missing", "sessions": []}`.
  - Os corpos de erro não repetem nada do pedido (testar com `project=<script>alert(1)</script>` e `Authorization: Bearer SEGREDO-NAO-REPETIR`).
- [X] T015 [P] [US3] Em `tests/test_display.py`, acrescentar: `render(states, now, notice=None)`; sem `notice` a saída é **idêntica byte a byte** à de hoje (comparar com a chamada de dois argumentos); com `notice="Terminais ao vivo ligados. Abra: http://127.0.0.1:8765/#token=abc"`, a linha aparece uma vez, depois da lista de projetos, com uma linha em branco antes; `run_display(get_states, write, notice=...)` repete a linha em cada redesenho. Os testes de hoje **não mudam**.
- [X] T016 [P] [US3] Em `tests/test_main.py`, acrescentar (os quatro de hoje **não mudam**): `main([... "--view-terminals"])` cria o acesso ligado e a tela do terminal recebe o aviso `Terminais ao vivo ligados. Abra: http://127.0.0.1:<porta>/#token=<token>` com a porta da configuração; sem a opção o acesso fica desligado e **não há** aviso; o token muda de uma partida para outra; com tmux ausente ou antigo (injetar um `Tmux` falso) o aviso ganha uma segunda linha (`tmux não encontrado` ou `tmux 3.2 ou mais novo é necessário`) e o servidor sobe; o token **não** aparece em `caplog` (nível `DEBUG`) nem em `capsys`, exceto na linha entregue ao `write` da tela; `build_server_config(...)` tem `ws_max_size == 2048`.
- [X] T017 [P] [US3] Em `tests/test_state_endpoint.py` e `tests/test_web_files.py`, acrescentar `test_the_terminal_page_has_its_own_policy`: `GET /terminal.html` (a página ainda não existe, e o 404 também passa pelo middleware) tem `content-security-policy` exatamente `default-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self' ws://127.0.0.1:8765 ws://localhost:8765` (a porta da configuração do teste), `x-content-type-options: nosniff`, e **não** contém `script-src`. Um teste parametrizado confere que `/`, `/state`, `/events` (POST), `/favicon.ico`, `/main.js`, `/terminals/status` e um caminho que não existe continuam com `default-src 'self'` **exato**. As asserções de hoje **não mudam**.
- [X] T018 [P] [US3] Escrever `tests/js/terminals.test.js` (deve falhar: `terminals.js` não existe) para as funções puras de `src/cidadolandia/web/terminals.js`: `parseTokenInput(texto)` aceita o token puro, o link inteiro (`http://127.0.0.1:8765/#token=abc_-9`), `#token=abc` e `token=abc`, com espaços e quebras de linha em volta, e devolve `null` para vazio, para texto com espaço no meio e para `token=` sem valor; `nextPanelMode({enabled, token, response})` devolve `"disabled"` quando `enabled` é falso, `"needs-token"` quando ligado e sem token ou com resposta 401, e `"ready"` quando a resposta é 200; `MESSAGES` tem os textos exatos de [contracts/terminal-screen.md](./contracts/terminal-screen.md): desligada, token errado, pedir o token (rótulo, botão e ajuda).
- [X] T019 [US3] Em `tests/test_web_files.py`, trocar os testes que mudam por causa do quadro, conforme [test-changes.md](./test-changes.md), mantendo tudo o que não muda:
  - `test_the_page_has_no_controls_to_send_anything` vira `test_the_page_only_has_the_navigation_controls`: `<textarea`, `<select` e `<a ` continuam proibidos; `<button`, `<input`, `<form` e `<iframe` só podem ser os da lista do [contrato](./contracts/terminal-screen.md) (`#terminal-close`, `#terminal-fullscreen`, `#token-form`, `#token-input`, o botão de envio do formulário, os `<button>` dentro de `#session-buttons`, `#terminal-frame`), e qualquer outro falha. Mais: nenhum `style=` e nenhum `<script>` sem `src` no `index.html` (o teste de hoje já cobre, deixar como está).
  - `test_the_scripts_only_make_one_get_to_state` vira `test_the_scripts_only_fetch_the_known_get_calls`: exatamente três `fetch(` em todos os `.js`, cada um com o texto exato: `fetch("/state", { cache: "no-store", signal })` em `main.js`; `fetch("/terminals/status", { cache: "no-store", signal })` e `fetch(` com `/terminals/sessions?project=` e `headers: { Authorization:` em `terminals.js`. Nenhum `method:` e nenhum `body:`.
  - `test_root_serves_the_page` ganha: `id="terminal-panel"`, `id="terminal-frame"`, `id="token-form"`, `id="session-buttons"` e o atributo `hidden` no `#terminal-panel`.
  - `SCRIPTS` ganha `terminals.js` e `terminal-link.js`.
  - Novo `test_the_panel_texts_are_in_portuguese_and_show_no_folder_of_the_machine`: os textos de [contracts/terminal-screen.md](./contracts/terminal-screen.md) estão em `index.html` ou `terminals.js` (`Fechar terminal`, `Abrir em tela cheia`, `Token do servidor`, `Mostrar terminal`, `Somente leitura: o que você digita não chega à sessão.`, `O token não confere. Copie de novo do terminal onde o servidor foi iniciado.`, `A visualização de terminais está desligada. Para ligar, reinicie o servidor com --view-terminals.`).
  - Rodar e ver falhar o que for novo.

### Implementation

- [X] T020 [US3] Em `src/cidadolandia/terminals.py`, criar `TerminalAccess` (dataclass congelada: `enabled: bool = False`, `token: str | None = None`, `allowed_origins: frozenset[str] = frozenset()`), `TerminalAccess.disabled()` e `TerminalAccess.enabled_for(port)` (gera o token com `secrets.token_urlsafe(32)` e as duas origens), `accepts_token(candidate)` com `secrets.compare_digest` sobre bytes e `False` para qualquer tipo que não seja texto, e `accepts_origin(origin)`. O token nunca entra em `repr` (`field(repr=False)`) nem em exceção.
- [X] T021 [US3] Criar `src/cidadolandia/terminal_api.py` com `add_terminal_routes(app, config, access, tmux)`: `GET /terminals/status` e `GET /terminals/sessions` conforme [contracts/terminal-api.md](./contracts/terminal-api.md), na **ordem fixa** de conferências (desligada → origem → token → alvo; o `Host` já é do `TrustedHostMiddleware`), corpos fixos, `Cache-Control: no-store`, o `Authorization: Bearer` lido com comparação em tempo constante, e a resposta de sessões montada com `tmux.status()`, `tmux.list_sessions()` e `sessions_of_project` (só `name`, `columns`, `rows`). Nenhum `logging` com dados do pedido.
- [X] T022 [US3] Em `src/cidadolandia/api.py`: `create_app(config, tracker, write=write_to_terminal, access=None, tmux=None, notice=None)` (o `notice` é repassado ao `run_display`; com `access=None` usa `TerminalAccess.disabled()` e com `tmux=None` usa `Tmux.find()`); registrar as rotas do terminal **antes** do `app.mount("/", ...)`; trocar `SECURITY_HEADERS` fixo por uma função `security_headers_for(path, port)` que devolve a política especial só para `/terminal.html` e `default-src 'self'` para o resto, usada no middleware e no `answer_unexpected_error`. Fazer T014 e T017 passarem.
- [X] T023 [US3] Em `src/cidadolandia/display.py`, `render(states, now, notice=None)` e `run_display(get_states, write, interval=1.0, notice=None)`; sem `notice` a saída fica igual. Fazer T015 passar.
- [X] T024 [US3] Em `src/cidadolandia/__main__.py`: `--view-terminals` (`action="store_true"`, ajuda em português), `TerminalAccess.enabled_for(config.port)` só com a opção, o aviso `Terminais ao vivo ligados. Abra: http://127.0.0.1:<porta>/#token=<token>` (mais a linha do tmux quando ausente ou antigo, usando `Tmux.status()` uma vez na partida) entregue ao `run_display` por `create_app`, e `ws_max_size=2048` em `build_server_config`. O token não vai a nenhum `logging` nem `print` (só ao `notice`). Fazer T016 passar. Acrescentar em `tests/test_api.py` o teste de que, sem `notice`, o `write` recebe a mesma saída de hoje, e com `notice`, a linha aparece.
- [X] T025 [P] [US3] Criar `src/cidadolandia/web/terminals.js` com `parseTokenInput`, `nextPanelMode` e `MESSAGES` (T018) e, fora das funções puras, `createTerminalPanel({ elements, fetchJson, readHash, replaceUrl })`: sem nenhum parâmetro de armazenamento (o token nunca vai ao armazenamento). Lê `#token=` do endereço da própria página ao iniciar e chama `replaceUrl` para limpá-lo; guarda o token numa variável do módulo; `open(project)` consulta `/terminals/status` (com `cache: "no-store"` e `signal`), mostra `MESSAGES.disabled` em `#terminal-message`, ou `#token-form`, ou segue para `/terminals/sessions?project=…` com `Authorization: Bearer`; um 401 limpa o token e volta ao formulário com `#token-error` visível; o envio do formulário usa `parseTokenInput`. Mostrar as sessões fica para a US1: aqui, resposta 200 só marca o quadro como pronto. O JavaScript só escreve atributos, classes e texto. Fazer T018 passar.
- [X] T026 [US3] Em `src/cidadolandia/web/index.html`, acrescentar o `<section id="terminal-panel" … hidden>` exatamente como em [contracts/terminal-screen.md](./contracts/terminal-screen.md), depois de `<ul id="folders">` e do `<template>`, e antes do `<script>`: `#terminal-title`, `#terminal-project`, `#terminal-close`, `#terminal-message`, `#token-form` com `#token-input` (`type="password"`, `autocomplete="off"`, `spellcheck="false"`, `required`) e `#token-error`, e `#terminal-session` (`hidden`) com `#session-buttons`, `<p class="readonly-tag">`, `#terminal-fullscreen` e `<iframe id="terminal-frame" title="Terminal da sessão escolhida" src="about:blank">`. Sem `style=`.
- [X] T027 [US3] Em `src/cidadolandia/web/main.js`, ligar as pastas ao quadro: clique, Enter e Espaço (e só eles) numa `.folder` chamam `panel.open(nome)` e o foco **fica na pasta**; `#terminal-close` oculta o quadro e devolve o foco à pasta. As pastas nunca mudam de lugar, e a lógica de `render` e `arrange` não muda. Em `tests/js/main.test.js`, acrescentar os testes desse comportamento (ativar por clique, Enter e Espaço; outras teclas não ativam; o foco fica na pasta; as pastas não se movem) com o mesmo estilo dos testes de hoje, e conferir que os de hoje passam.
- [X] T028 [US3] Em `src/cidadolandia/web/screen.css`, estilizar o quadro (`#terminal-panel`, `.panel-bar`, `#terminal-message`, `#token-form`, `#token-error` com `#991b1b` sobre `#ffffff`, `.readonly-tag`, `#terminal-frame` com `width: 100%` e altura `min(70vh, 40rem)`, foco visível nos botões), sem `url()`, sem animação, sem `transition` e sem as cores dos estados em nada que seja de terminal. Contraste do texto ≥ 7, como nos testes de hoje.
- [X] T029 [US3] Rodar `.venv/bin/pytest`, `node --test "tests/js/*.test.js"`, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .` e mostrar o resultado. Tudo verde. Commits sugeridos: `test: cobre a opção que liga o terminal e o token`, `feat: liga os terminais por opção e token`, `feat: pede o token na tela`, `refactor: troca os testes dos controles pela lista fixa`.

**Checkpoint**: US3 funciona sozinha: sem a opção, "desligada"; com ela, o link, o pedido do token e as recusas. Ainda não há terminal.

---

## Phase 4: User Story 1 - Ver ao vivo o terminal das sessões de um projeto (Priority: P1) 🎯 MVP

**Goal**: com o token aceito, clicar na pasta mostra um botão por sessão do projeto e o terminal ao vivo de uma delas, com cores, estilos e cursor, no tamanho da janela da sessão.

**Independent Test**: com o tmux falso (ou o real, pelo quickstart), abrir duas sessões na pasta do projeto, clicar na pasta e ver dois botões e o terminal de uma; trocar de botão e ver o outro; uma saída nova da sessão aparece em até 1 s, com cores e cursor.

### Tests (escrever antes, devem falhar)

- [X] T030 [US1] Estender `tests/fake_tmux.py` com o `attach-session`: exige exatamente `["-u", "-T", "256,RGB", "attach-session", "-r", "-f", "ignore-size", "-t", "=<nome>"]` (qualquer outra forma sai com 2) e que a sessão exista no cenário (senão sai com 1); exige `os.isatty(0)`; lê o tamanho com `os.get_terminal_size(0)`; escreve no `stdout` as linhas de `attach_output` do cenário trocando `{columns}`, `{rows}` e `{marker}` (o cenário padrão ganha `attach_output` com texto acentuado, uma sequência `\x1b[38;2;255;100;0m` e uma de cursor `\x1b[5;10H`, e a linha `tamanho {columns}x{rows}`); anota no log o `argv`, o tamanho e **cada byte que chegar no `stdin`** (leitura sem bloqueio com `select`); a cada 50 ms confere se a sessão ainda existe no cenário e, se sumiu, sai com 0 ("a sessão acabou"); sai com `SIGTERM` e `SIGHUP` (e registra `terminated` no log). Acrescentar na fixture o `.attached()` que lê do log o que o cliente recebeu e fez. Não é teste de produção: roda só com o `tmux` falso.
- [X] T031 [P] [US1] Escrever `tests/test_terminal_stream.py` (deve falhar) com o `TestClient` e `client.websocket_connect("/terminals/ws", headers={"origin": "http://127.0.0.1:8765"})`. Cada teste termina em menos de 10 s e fecha tudo no `finally`/fixture; o `access` é ligado com um token conhecido. Casos:
  - `test_open_message_starts_the_stream`: primeira mensagem `{"type":"open","token":T,"project":"api","session":"api-dev"}` → o primeiro quadro é texto `{"type":"ready","columns":200,"rows":51}` (50 da janela + 1 da barra de status, que o falso devolve como `status` `on`), depois quadros binários cujo conteúdo, concatenado, contém o texto acentuado, a sequência de cor e a de cursor **na mesma ordem** em que o falso as escreveu, e a linha `tamanho 200x51`. Com `status` `off`, `rows` é 50; com `status` `2`, 52.
  - O cliente do tmux foi chamado com os argumentos exatos de `-u -T 256,RGB attach-session -r -f ignore-size -t =api-dev` (log do falso), e sem `TMUX` no ambiente.
  - Recusas (o `ready` nunca vem; o fechamento tem o código certo e **não** há quadro binário): token errado → 4401; projeto desconhecido → 4404; sessão que não está no projeto (a do outro projeto `site`) → 4404; sessão que não existe → 4404; prefixo do nome (`api` quando só existe `api-dev`) → 4404 e o falso **não** recebeu `attach-session`; `tmux` ausente ou antigo ou sem servidor → 4404; primeira mensagem que não é JSON, que tem campo a menos, a mais ou de tipo errado (`token` número), `type` diferente de `open`, ou binária → 4400; nenhuma mensagem em 5 s (o teste troca o prazo por um valor pequeno por parâmetro de `add_terminal_routes`) → 4400.
  - Nome de sessão com espaço e acento (`ação 1`) funciona e chega ao falso como **um** argumento `=ação 1`.
  - O token só é aceito na primeira mensagem: o mesmo token na query (`/terminals/ws?token=T`) ou em cabeçalho não vale.
- [X] T032 [P] [US1] Acrescentar a `tests/test_terminal_access.py` os testes do WebSocket (histórias US3 e US1): desligado, o aperto de mão termina em 403 (`websocket_connect` levanta `WebSocketDenialResponse` ou equivalente com status 403) e o falso **não** foi chamado; ligado e sem `Origin`, ou com `Origin: https://exemplo.com`, ou `http://127.0.0.1.evil.com`, ou `null`: 403 no aperto de mão, **mesmo com o token certo na mensagem seguinte** (o teste nem consegue enviá-la); `Host: evil.com`: recusado; `Origin: http://localhost:8765` e `http://127.0.0.1:8765` passam. O corpo da recusa não repete nada do pedido.
- [X] T033 [P] [US1] Escrever `tests/test_terminal_uvicorn.py`: sobe o Uvicorn de verdade (`uvicorn.Server(build_server_config(config, app))` numa thread com a porta livre escolhida pelo teste, esperando `server.started`, e `server.should_exit = True` mais `join` ao final) com o tmux falso e usa o cliente síncrono da própria biblioteca `websockets` (`websockets.sync.client.connect`). Casos: `Origin` certa + primeira mensagem válida recebe `ready`; `Origin` errada falha no aperto de mão com 403; primeira mensagem de mais de 2048 bytes fecha com 1009; sem `Origin` falha. Se a `websockets` não estiver instalada o teste **falha** (não pula), porque é ele que garante a dependência.
- [X] T034 [P] [US1] Escrever `tests/js/terminal-socket.test.js` (deve falhar) para `src/cidadolandia/web/terminal-socket.js`, com um `WebSocket` falso injetado: `openTerminalSocket({ createSocket, project, session, token, onReady, onData, onResize, onEnded, onState, setTimer, clearTimer })` envia, no `open` do socket, **uma** mensagem de texto `{"type":"open","token","project","session"}` e **nenhuma outra jamais** (o teste conta `send` depois de `ready`, de dados, de `resize` e de `ended`: continua 1); `binaryType` é `arraybuffer`; quadro binário chama `onData(Uint8Array)`; `ready` chama `onReady(columns, rows)` e o estado vai a `live`; o estado inicial é `connecting`. O módulo não exporta nenhuma função que envie e não guarda o token fora da closure.
- [X] T035 [P] [US1] Acrescentar a `tests/js/terminals.test.js`: `planSessionButtons(previous, sessions)` (puro) devolve a lista de botões `{name, state: "live"}` na ordem recebida; `chooseSession(sessions, current)` escolhe a primeira quando não há escolhida e **mantém** a escolhida quando entra uma sessão nova; `terminalUrl({project, session, token})` monta `terminal.html` + `buildLink({..., embed: true})`. E a `tests/js/watcher.test.js`: `startWatcher({ ..., parse })` usa o `parse` recebido no lugar de `parseSnapshot` (o padrão continua `parseSnapshot`, e os testes de hoje **não mudam**).
- [X] T036 [US1] Em `tests/test_web_files.py` e novo `tests/test_terminal_files.py`, conforme [test-changes.md](./test-changes.md) (a regra dos testes trocados vale):
  - `test_nothing_in_the_page_points_to_an_outside_address`: mesma checagem nos arquivos próprios; `xterm.css` sai desta varredura e ganha `test_the_copied_css_loads_nothing` (sem `@import` e sem `url(`) e `xterm.mjs` ganha `test_the_copied_module_does_not_fetch_or_import` (sem `fetch(`, `XMLHttpRequest`, `import(` nem `new WebSocket(`).
  - `test_the_scripts_use_no_other_way…`: `WebSocket` continua proibido em todo `.js` **exceto** `terminal-socket.js`; todos os outros nomes da lista continuam proibidos em todos, inclusive nos novos.
  - `SCRIPTS` ganha `terminal.js`, `terminal-socket.js` e `xterm.mjs` (servidos como `text/javascript`).
  - `test_the_copied_files_match_the_recorded_hashes`: o sha256 de `web/xterm.mjs`, `web/xterm.css` e `web/xterm.LICENSE` é o de [research.md](./research.md) item 4 e o que está em `THIRD_PARTY.md` (que cita origem, versão 6.0.0, licença MIT e cada hash).
  - `test_the_terminal_page_structure`: `terminal.html` tem `lang="pt-BR"`, `<link>` para `screen.css`, `xterm.css` e `terminal.css`, `<script type="module" src="terminal.js">`, os ids do [contrato](./contracts/terminal-screen.md) (`connection-banner` com `role="alert"` e `hidden`, `terminal-bar`, `terminal-name`, `terminal-state` com `role="status"`, `terminal-message`, `token-form`, `terminal` com `role="region"`), o texto `Somente leitura`, nenhum `style=` nem `<script>` sem `src`, nenhum `<a `, `<button`, `<textarea` e `<select`, e `<input`/`<form` só os do token.
  - `test_the_mjs_extension_is_served_as_javascript` (`GET /xterm.mjs` com `content-type` que começa por `text/javascript`).
  - `test_web_has_no_subfolder` continua passando (arquivos planos).
  - Rodar e ver falhar o que for novo.

### Implementation: servidor

- [X] T037 [US1] Criar `src/cidadolandia/viewer.py` com `open_viewer(tmux_executable, session, columns, rows)` (async context manager): `os.openpty()`, `fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", rows, columns, 0, 0))`, `asyncio.create_subprocess_exec(executable, "-u", "-T", "256,RGB", "attach-session", "-r", "-f", "ignore-size", "-t", f"={session}", stdin=slave, stdout=slave, stderr=slave, start_new_session=True, env=clean_env(), close_fds=True)`, fecha o lado escravo no pai, põe o mestre em modo sem bloqueio e expõe `read_chunks()` (iterador assíncrono que usa `loop.add_reader`, lê no máximo 64 KiB e **só lê de novo depois de quem consome terminar**) e `exited` (a espera do processo). Ao sair do contexto: fecha o mestre, espera até 1 s, `terminate()`, espera, `kill()`, `wait()`, e **nunca** mata outra coisa além do processo que ele abriu. Não há método que escreva no mestre (o teste da US4 confere). `clean_env` vem de `tmux.py`.
- [X] T038 [US1] Em `src/cidadolandia/terminal_api.py`, acrescentar `@app.websocket("/terminals/ws")` conforme [contracts/terminal-api.md](./contracts/terminal-api.md): desligada, `Origin` ausente ou fora da lista → fecha **antes** de `accept` (aperto de mão 403); depois do `accept`, espera a primeira mensagem de texto por até 5 s (prazo por parâmetro de `add_terminal_routes`, padrão 5), valida `{"type":"open","token","project","session"}` ("os quatro campos são obrigatórios e de tipo texto, e não pode haver outros"; senão 4400); token errado → 4401; lê `tmux.status()` e `tmux.list_sessions()` **de novo**, confere o projeto e que a sessão é uma das do projeto por **igualdade de nome** (senão 4404); lê `tmux.status_lines(nome)`; abre o `Viewer` com `columns` e `rows + status_lines`; manda `{"type":"ready","columns":C,"rows":R}` e depois cada pedaço como quadro binário; quando o cliente do tmux sai, manda `{"type":"ended"}` e fecha 1000; falha ao iniciar o cliente → manda `{"type":"error","code":"tmux"}` e fecha 4500. Nenhum `logging` com dado do pedido, do token ou do conteúdo. Fazer T031, T032 e T033 passarem.
- [X] T039 [US1] Rodar `.venv/bin/pytest tests/test_terminal_stream.py tests/test_terminal_access.py tests/test_terminal_uvicorn.py tests/test_tmux.py` e mostrar o resultado. Corrigir o código (nunca o teste) até passar. Commits: `test: cobre o terminal ao vivo com o tmux falso`, `feat: mostra o terminal da sessão por websocket`.

### Implementation: a tela

- [X] T040 [US1] Copiar o xterm.js, sem alterar nenhum byte: numa pasta nova e vazia (por exemplo `mkdir -p /private/tmp/claude-501/s/501533613664/scratchpad/xterm-copia` e **nunca** dentro do repositório), rodar `npm pack @xterm/xterm@6.0.0` (não instala nem roda script) e extrair o `.tgz` com `tar -xzf`, passando caminhos por argumento. Conferir com `shasum -a 256` os três hashes de [research.md](./research.md) item 4 (`lib/xterm.mjs`, `css/xterm.css`, `LICENSE`); **se algum for diferente, parar e avisar**. Copiar para `src/cidadolandia/web/xterm.mjs`, `src/cidadolandia/web/xterm.css` e `src/cidadolandia/web/xterm.LICENSE`. Criar `THIRD_PARTY.md` na raiz (origem `@xterm/xterm` 6.0.0 no npm, licença MIT com o aviso de copyright, os três hashes, e a frase de que os arquivos não foram alterados). Não criar `package.json` nem `node_modules` no repositório. Rodar `.venv/bin/pytest tests/test_terminal_files.py tests/test_web_files.py tests/test_package_data.py`. Commitar: `chore: copia o xterm.js 6.0.0`.
- [X] T041 [US1] Criar `src/cidadolandia/web/terminal-socket.js` para T034 passar: `openTerminalSocket(...)` como descrito, com a função pura `nextTerminalState(state, event)` (por enquanto `connecting → live` no `ready`, sem reconexão: isso é a US7). O **único** `send` do arquivo é o do `open`, escrito direto no `onopen`. `createSocket` recebe a URL `ws://<host>/terminals/ws` montada de `location` (mesmo endereço e porta da página, nunca outro). Sem `console.`.
- [X] T042 [US1] Criar `src/cidadolandia/web/terminal.html` conforme [contracts/terminal-screen.md](./contracts/terminal-screen.md) e `src/cidadolandia/web/terminal.css` (o terminal com `overflow: auto`, fundo `#000000`, `.xterm` sem `scrollbar` extra; `body[data-mode="embed"]` esconde `#terminal-bar` e `#connection-banner`; modo tela cheia usa a página toda; estado `Desatualizado` e `Encerrada` com borda tracejada e **sem** nenhuma cor de estado de projeto; sem `url()`, sem animação).
- [X] T043 [US1] Criar `src/cidadolandia/web/terminal.js`: lê o fragmento com `parseLink` e, na hora, reescreve o endereço sem o token com `history.replaceState(null, "", location.pathname + stripToken(location.hash))`, guarda o token numa variável do módulo, escreve `document.title` com `windowTitle` (texto puro), cria `new Terminal({ cols, rows, scrollback: 0, disableStdin: true, cursorBlink: false, cursorStyle: "block", cursorInactiveStyle: "block", convertEol: false, allowProposedApi: false })` a partir do `ready`, escreve cada quadro binário com `term.write`, define `term.textarea.tabIndex = -1` e mostra `#terminal-state`. **Não** registra `onData`, `onBinary`, `onKey` nem nenhum `addEventListener` de teclado, colagem, roda ou mouse no terminal. Sem token no fragmento mostra `#token-form` (a US3 já tem `parseTokenInput`, importar de `terminals.js` só a função, sem efeito colateral ao importar). Ouvir `hashchange` e aplicar `applyHashChange`: se `switchTo` vier, encerrar o socket e o terminal atuais (`term.dispose()`) e abrir os da sessão nova, no mesmo fragmento; é assim que os botões da página principal trocam a sessão do `iframe`.
- [X] T044 [US1] Em `src/cidadolandia/web/watcher.js`, `parse = parseSnapshot` por parâmetro (`parse(await fetchSnapshot(signal))`), sem mudar o resto. Em `src/cidadolandia/web/terminals.js`, acrescentar `planSessionButtons`, `chooseSession`, `terminalUrl` e, em `createTerminalPanel`, o desenho dos botões em `#session-buttons` (um `<li><button type="button" aria-pressed>` por sessão, com o nome como texto, clonados de um `<template id="session-template">` acrescentado ao `index.html`, para o JS não usar `innerHTML`), a escolha, a troca de sessão no `#terminal-frame` (`frame.src = terminalUrl(...)`: depois da primeira carga só o fragmento muda, e a `terminal.js` reage ao `hashchange` da T043, sem recarregar a página), e a consulta repetida de `/terminals/sessions` pelo `startWatcher` (intervalo 1 s contado do fim, limite 2 s) enquanto o quadro estiver aberto. Fazer T035 passar. O token vai ao `iframe` só pelo fragmento da URL.
- [X] T045 [US1] Em `src/cidadolandia/web/screen.css`, estilos dos botões de sessão (`#session-buttons`, `button[aria-pressed="true"]` com borda e fundo distintos sem depender só da cor, foco visível). Rodar `.venv/bin/pytest`, `node --test "tests/js/*.test.js"`, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .` e mostrar o resultado. Commits: `test: cobre o socket do terminal na tela`, `feat: mostra o terminal da pasta com xterm`.

**Checkpoint**: US1 funciona: botões, terminal com cores e cursor, troca de sessão. **Ainda não pode ser usado de verdade**: falta a US4 (nada garante que um navegador diferente não envie algo) e a tela cheia.

---

## Phase 5: User Story 4 - Só leitura: o que eu digito não chega à sessão (Priority: P1)

**Goal**: nenhuma forma de entrada chega à sessão, e nenhum caminho de código permite enviar.

**Independent Test**: digitar, colar, Enter, Ctrl+C, setas, Esc, rolar e clicar sobre o terminal, e conferir que o `stdin` do cliente (no falso) segue vazio e o conteúdo da sessão não mudou; procurar no código qualquer `send` além do `open`.

### Tests (escrever antes, devem falhar)

- [X] T046 [P] [US4] Acrescentar a `tests/test_terminal_stream.py`: com o stream aberto e `ready` recebido, enviar (um teste por forma) texto `"ls\n"`, bytes (`b"\x03"`, `b"\x1b[A"`), texto vazio e um JSON com `{"type":"open",...}` de novo → a conexão fecha com **1008**, nenhum quadro de terminal chega depois, e o log do falso mostra o `stdin` do cliente **vazio** (zero bytes), inclusive depois de esperar 0,3 s. `test_the_session_is_untouched`: o cenário (sessões, tamanhos, conteúdo) é igual antes e depois, e o log do falso só tem chamadas `-V`, `list-sessions`, `show-options` e **um** `attach-session` com `-r`. `test_no_function_writes_to_the_pty`: `src/cidadolandia/viewer.py` não tem `os.write`, `.write(` no mestre, `send`, `writer` nem `transport.write` (leitura de texto do arquivo).
- [X] T047 [P] [US4] Acrescentar a `tests/test_web_files.py` (conforme [test-changes.md](./test-changes.md)): `test_the_socket_script_has_one_send_and_it_is_the_open_message` (`terminal-socket.js` tem exatamente uma ocorrência de `.send(`, perto de `type: "open"`, e nenhuma função exportada a chama de fora); `test_no_script_listens_to_what_the_user_types_or_pastes` (nenhum `.js` próprio tem `onData`, `onBinary`, `onKey`, `keydown`, `keypress`, `keyup`, `paste`, `wheel`, `contenteditable`, `beforeinput`, `execCommand`); `test_the_terminal_script_makes_the_terminal_read_only` (em `terminal.js`: `disableStdin: true`, `scrollback: 0`, `cursorBlink: false`, `cursorInactiveStyle: "block"`, `tabIndex = -1`); `test_the_read_only_notice_is_always_on_the_terminal` (o texto `Somente leitura` em `terminal.html` e `Somente leitura: o que você digita não chega à sessão.` em `index.html`, e as duas marcas **não** têm `hidden`).

### Implementation

- [X] T048 [US4] Em `src/cidadolandia/terminal_api.py`, depois do `ready`, lançar junto com o envio das saídas uma tarefa que espera **qualquer** mensagem do navegador (`websocket.receive()`): se vier texto ou bytes, fecha com 1008 e encerra o cliente do tmux; se vier a desconexão, só encerra. Nenhuma mensagem é lida como dado. Fazer T046 passar. Em `terminal.js` e `terminal-socket.js` não pode sobrar nada que T047 proíba (conferir os dois arquivos). Rodar tudo (`pytest`, `node --test`, `ruff`) e mostrar o resultado. Commits: `test: garante que nada chega à sessão`, `feat: fecha o socket a qualquer mensagem do navegador`.

**Checkpoint**: P1 de segurança fechado. A tela mostra e nunca age.

---

## Phase 6: User Story 2 - Abrir o terminal em tela cheia noutra aba (Priority: P1)

**Goal**: clicar no terminal (ou no botão "Abrir em tela cheia") abre/reaproveita a aba da sessão, com projeto e sessão no título, sem token na barra de endereço.

**Independent Test**: clicar no terminal e ver a aba nova com a página toda; clicar de novo e ver a mesma aba trazida à frente; o endereço sem `token=`; recarregar a aba e ser pedido o token.

### Tests (escrever antes, devem falhar)

- [X] T049 [P] [US2] Acrescentar a `tests/js/terminal-link.test.js` (`openFullscreen` é nova em `terminal-link.js`): `openFullscreen({ open, project, session, token })` chama `open(url, name)` **com dois argumentos**, `url` = `terminal.html` + `buildLink({project, session, token})` (sem `embed`) e `name` = `windowName(project, session)`; devolve `"opened"` e chama `focus()` na janela devolvida; devolve `"blocked"` e não lança erro quando `open` devolve `null`; duas chamadas para a mesma sessão usam o **mesmo** nome, e sessões diferentes usam nomes diferentes. (`applyHashChange` já é testada na T012.)
- [X] T050 [P] [US2] Acrescentar a `tests/test_web_files.py`: `test_the_fullscreen_call_has_no_noopener` (o texto `window.open(` aparece uma vez, só em `terminal-link.js`, com **dois** argumentos, e `noopener` não aparece em nenhum `.js`); `test_the_token_is_stripped_from_the_address` (`terminal.js` e `terminals.js` têm `history.replaceState` e nenhum `location.hash =`/`location.search` com `token`; o token nunca em `localStorage`, `sessionStorage`, `document.cookie` nem `history.state`, conferido nos `.js` próprios); `test_the_title_is_set_with_text_only` (`document.title =` com `windowTitle(` e sem `innerHTML`); `test_the_terminal_page_has_embed_and_fullscreen_rules` (em `terminal.css` as regras de `body[data-mode="embed"]` e `body[data-mode="full"]`, esta última com `height: 100vh` ou `100dvh` e sem `max-width`).

### Implementation

- [X] T051 [US2] Em `src/cidadolandia/web/terminal-link.js`, `openFullscreen` (T049), sem tocar em `window` além da função `open` recebida por parâmetro.
- [X] T052 [US2] Em `src/cidadolandia/web/terminal.js`: `body.dataset.mode` = `"embed"` quando o fragmento tem `embed` e `"full"` senão; no modo `embed`, um clique em `#terminal` chama `openFullscreen({ open: (u, n) => window.open(u, n), ... })` com o token da memória; resultado `"blocked"` mostra em `#terminal-message` o texto `O navegador bloqueou a abertura da aba. Permita pop-ups para este endereço e clique de novo.`; no modo `full` o clique não faz nada; `window.opener = null` ao carregar no modo `full`; estender o tratamento de `hashchange` da T043 para o token novo (entra na memória, o endereço é limpo de novo e reconecta se `reconnect` mandar). O clique **não** envia nada à sessão (o `terminal-socket.js` não muda).
- [X] T053 [US2] Em `src/cidadolandia/web/terminals.js`, `#terminal-fullscreen` chama a mesma `openFullscreen` com o token do painel (e a mesma mensagem se bloqueado, em `#terminal-message` da página principal). Em `src/cidadolandia/web/terminal.css`, o modo `full` ocupa a página toda (barra no alto, terminal com `overflow: auto`). Rodar tudo (`pytest`, `node --test`, `ruff`) e mostrar o resultado. Commits: `test: cobre a tela cheia e a aba reaproveitada`, `feat: abre o terminal em tela cheia noutra aba`.

**Checkpoint**: MVP completo (US3, US1, US4, US2). Antes de seguir, rodar o [quickstart](./quickstart.md), seções 2 e 3 (histórias 1 a 4), com um tmux de verdade, e **me mostrar o resultado**, porque os testes aqui só usam o tmux falso.

---

## Phase 7: User Story 5 - Fechar a aba não encerra a sessão (Priority: P2)

**Goal**: fechar a aba de tela cheia, o quadro ou o navegador, ou perder a conexão, encerra só o cliente do servidor, nunca a sessão nem o programa dela.

**Independent Test**: com a sessão do cenário viva, abrir e fechar o WebSocket de várias formas e conferir que o cliente falso termina e a sessão continua no cenário.

### Tests (escrever antes, devem falhar)

- [X] T054 [P] [US5] Acrescentar a `tests/test_terminal_stream.py`: fechar o WebSocket pelo navegador encerra o cliente falso em até 2 s (o log mostra `terminated` e o processo não existe mais, conferido pelo PID que o falso anota) e a sessão **continua no cenário**; um cliente que ignora `SIGTERM` (o cenário do falso ganha `ignore_sigterm: true`) é morto com `kill` em até 3 s; fechar a conexão **sem** fechamento limpo (o teste derruba o `TestClient`) também encerra o cliente; dois terminais abertos para duas sessões e um deles fechado: o outro segue recebendo; nenhuma chamada de `kill-session`, `kill-server` ou `detach-client` aparece no log do falso; não sobra nenhum processo filho do teste no fim (fixture confere e encerra só os que ela mesma criou).
- [X] T055 [P] [US5] Acrescentar a `tests/js/terminals.test.js` e `tests/js/main.test.js`: `closePanel` (função de `createTerminalPanel`) oculta o quadro, para o `startWatcher` das sessões (nenhuma consulta nova depois), põe `#terminal-frame.src` em `about:blank`, limpa `#session-buttons` e devolve o foco à pasta que o abriu; abrir de novo a mesma pasta recomeça **da primeira sessão** e busca a lista atual; o token **continua** na memória depois de fechar o quadro (não pede de novo na mesma página); abrir outra pasta com o quadro aberto para a consulta da anterior e começa a da nova (FR-025).

### Implementation

- [X] T056 [US5] Em `src/cidadolandia/viewer.py`, garantir a sequência de encerramento de T054 (fechar o mestre, `terminate()` depois de 1 s, `kill()` depois de mais 1 s, `wait()`), em qualquer saída do contexto (inclusive cancelamento da tarefa do WebSocket e erro no meio), sem nunca tocar em processo que ele não abriu. Em `src/cidadolandia/web/terminals.js` e `main.js`, `closePanel` e a troca de pasta como em T055. Rodar tudo e mostrar o resultado. Commits: `test: garante que fechar não encerra a sessão`, `feat: encerra só o cliente ao fechar o terminal`.

---

## Phase 8: User Story 6 - Projeto sem sessão: a tela explica como abrir uma (Priority: P2)

**Goal**: sem sessão, ou sem tmux utilizável, a tela explica em português como abrir uma, sem erro técnico nem caminho.

**Independent Test**: clicar numa pasta sem sessão e ver a explicação; abrir a sessão e ver o botão aparecer sozinho.

### Tests (escrever antes, devem falhar)

- [X] T057 [P] [US6] Acrescentar a `tests/js/terminals.test.js`: `nextPanelMode` e `MESSAGES` cobrem `"no-session"` (resposta 200 com `tmux` `ok`, `no_server` ou `missing` e lista vazia → o texto `Este projeto não tem sessão do tmux. Para abrir uma, abra um terminal na pasta do projeto e rode: tmux new-session -s nome-da-sessão`), `"tmux-old"` (`tmux` `old` → `A visualização precisa do tmux 3.2 ou mais novo.`) e `"sessions"` (lista não vazia); o painel passa de `"no-session"` para `"sessions"` sozinho quando a consulta seguinte traz uma sessão, **sem** perder o foco do usuário, e volta a `"no-session"` quando as sessões somem; nenhum texto contém `/`, `~`, `C:\` nem o nome de uma pasta (o teste procura nos `MESSAGES`).
- [X] T058 [P] [US6] Acrescentar a `tests/test_web_files.py`: `test_the_no_session_texts_are_in_the_script_and_show_no_path` (os dois textos exatos em `terminals.js`, e nenhum caminho de pasta neles); `test_the_terminal_message_is_a_status_region` (`#terminal-message` tem `role="status"` e `hidden` no `index.html`).

### Implementation

- [X] T059 [US6] Em `src/cidadolandia/web/terminals.js` e `index.html`, mostrar `#terminal-message` com o texto do caso quando não há sessão ou o tmux é antigo, ocultar `#terminal-session` nesses casos, e continuar consultando as sessões (1 s) para o botão aparecer quando uma sessão nascer, passando de volta ao modo `"sessions"` sem recarregar. Em `screen.css`, estilo de `#terminal-message` com contraste ≥ 7. Rodar tudo e mostrar o resultado. Commits: `test: cobre o projeto sem sessão`, `feat: explica como abrir uma sessão do tmux`.

---

## Phase 9: User Story 7 - Acompanhar sessões que surgem, acabam e a conexão (Priority: P2)

**Goal**: botões acompanham sessões novas e encerradas; queda de conexão marca o terminal como desatualizado e se recupera sozinha; mudança de tamanho da janela é acompanhada.

**Independent Test**: criar e encerrar sessões do projeto e ver os botões; derrubar e religar o servidor e ver o aviso e a recuperação; mudar o tamanho da janela da sessão e ver o terminal acompanhar.

### Tests (escrever antes, devem falhar)

- [X] T060 [P] [US7] Acrescentar a `tests/test_terminal_stream.py`: tirar a sessão do cenário com o stream aberto → `{"type":"ended"}` e fechamento 1000 em até 2 s, cliente encerrado; mudar `columns`/`rows` do cenário → em até 3 s chega `{"type":"resize","columns":C,"rows":R}` (com as linhas da barra de status), o cliente antigo é encerrado, um **novo** `attach-session` roda no tamanho novo (o log do falso mostra o tamanho) e os quadros binários continuam; mudar só o `status` (`on` → `off`) também reinicia com `rows` menor; sem mudança de tamanho **nenhuma** reinício e nenhum `attach` a mais; o intervalo de conferência (2 s) é um parâmetro de `add_terminal_routes` para o teste usar um valor pequeno.
- [X] T061 [P] [US7] Acrescentar a `tests/js/terminal-socket.test.js`: `nextTerminalState` cobre todas as transições de [data-model.md](./data-model.md) (`connecting → live → stale → connecting`, `live → ended`, 4401 → `refused(token)`, 4403/4404/1008/1009/4400 → `refused`, 4500 → `stale`); `ended` **não** reconecta; queda sem fechamento limpo (`1006`) vai a `stale` e agenda nova tentativa em **1 s, dobrando até 8 s**, e volta a 1 s depois de um `ready`; 4401 chama `onTokenRejected` (a página pede o token e reconecta com o novo, o que o teste confere por um segundo `createSocket`); nenhuma tentativa nova depois de `refused` ou `ended`; fechar o socket pela página (`stop()`) cancela os temporizadores; cada tentativa envia **uma** mensagem `open` e nenhuma outra.
- [X] T062 [P] [US7] Acrescentar a `tests/js/terminals.test.js`: `planSessionButtons(previous, sessions)` marca como `state: "ended"` o botão de uma sessão que sumiu da lista, **mantém** a escolhida mesmo encerrada (com o `iframe` intacto) até o usuário escolher outra, e uma sessão nova entra no fim **sem** trocar a escolhida; reabrir a pasta descarta as encerradas; com `startWatcher` e temporizadores falsos, uma sessão nova aparece na primeira consulta depois de nascer (≤ 1 s mais a consulta, bem abaixo dos 5 s do FR-024) e o botão de uma sessão encerrada tem o rótulo acessível `<nome>, encerrada`. A marca de "desatualizado" do quadro com a conexão perdida (`[data-connection="lost"] #terminal-panel`) vira teste em `tests/test_web_files.py`: regra existe, usa borda tracejada `#e5e7eb` e nenhuma das `FOUR_STATE_COLORS`; e `#terminal-state` e `#connection-banner` de `terminal.html` têm as regras do estado `Desatualizado` e `Encerrada` diferentes entre si e de `Ao vivo`.

### Implementation

- [X] T063 [US7] Em `src/cidadolandia/terminal_api.py` e `viewer.py`: a cada 2 s (parâmetro) reler `list-sessions` e `status_lines` da sessão aberta; se a sessão sumiu, mandar `ended` e fechar 1000; se o tamanho ou as linhas de status mudaram, mandar `resize`, encerrar o cliente, abrir outro no tamanho novo e seguir. Nunca mais de **uma** conferência por terminal por vez. Fazer T060 passar.
- [X] T064 [US7] Em `src/cidadolandia/web/terminal-socket.js`, a reconexão, os estados `stale`, `ended` e `refused`, o atraso de 1 s a 8 s e o `onTokenRejected`; em `terminal.js`, ligar `Desatualizado`, `Encerrada`, `#connection-banner` (modo `full`), `resize` (`term.reset()` e `term.resize(cols, rows)`) e o pedido do token de novo no 4401, sem pedir token em queda simples. Em `terminals.js`, o botão de sessão encerrada e a consulta que continua depois de uma queda. Em `terminal.css` e `screen.css`, as marcas de desatualizado e encerrado. Fazer T061 e T062 passarem. Rodar tudo e mostrar o resultado. Commits: `test: cobre sessões novas, encerradas e a conexão`, `feat: acompanha sessões, tamanho e conexão do terminal`.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: privacidade ponta a ponta, specs e docs que a feature substitui, verificação final.

- [X] T065 [P] Escrever `tests/test_terminal_privacy.py` (conforme [test-changes.md](./test-changes.md)): com o tmux falso escrevendo o marcador `MARCADOR-NAO-GRAVAR` na saída da sessão e o token conhecido, percorrer o fluxo inteiro (status, sessões, WebSocket até `ready` e alguns quadros, recusas de cada tipo, fechamento) com `caplog` em `DEBUG` e `capsys`, e conferir que nem o marcador nem o token aparecem em: nenhuma resposta HTTP (corpo e cabeçalhos), nenhum arquivo criado em `tmp_path` e na pasta de trabalho (comparar a lista de arquivos antes e depois), `caplog.text`, `capsys`, `repr` do objeto `TerminalAccess`, `vars(app.state)` e as mensagens de exceção de um erro forçado no tmux. A única exceção é a linha do token entregue ao `write` da tela, que o próprio teste injeta e lê. Também: nenhum caminho de pasta da sessão aparece em nada disso (`str(api_dir)`). Deve passar sem mudar código; se falhar, corrigir o código.
- [X] T066 [P] Em `tests/test_privacy.py`, acrescentar `/terminal.html`, `/terminals.js`, `/terminal.js`, `/terminal-link.js`, `/terminal-socket.js` e `/terminal.css` à lista `paths` de `test_the_state_and_the_page_never_show_the_marker_or_the_project_folder` (mais estrito, nada removido).
- [X] T067 Atualizar o texto da spec 004 que esta feature substitui, só documentação (sem tocar em código nem teste): em `specs/004-tela-pastas/spec.md`, o FR-026 (agora: ver terminais é permitido só pela feature 005, enviar continua proibido), o FR-029 e o SC-012 (a ressalva de que o conteúdo de terminal da 005 aparece só na área do terminal, e que o resto continua), a assunção "Pastas não têm ação…" (agora: a pasta abre o quadro dos terminais quando a visualização está ligada, e continua sem ação com ela desligada) e a história 6, cenário 6 ("não existe nenhum controle que envie texto ou comandos" continua verdadeiro: mantê-lo e acrescentar "e nenhum que não seja de navegação"). Em `specs/004-tela-pastas/contracts/folder-screen.md`, "sem ação" e a lista de elementos proibidos ganham a remissão para [contracts/terminal-screen.md](./contracts/terminal-screen.md). Commitar: `docs: ajusta a spec 004 à feature 005`.
- [X] T068 [P] Atualizar `CLAUDE.md`: em "Stack", o WebSocket (`websockets`), o xterm.js copiado e o tmux 3.2+; em "Comandos", `--view-terminals` e o link com o token; em "Regras do projeto", que o ver é ligado só por `--view-terminals` e com token em todo pedido, que `terminal.html` é a única página com CSP mais frouxa (só `style-src`), e que o conteúdo de terminal e o token não vão a disco nem a log. Manter o resto, e comentários em minúsculas só onde for código. Commitar junto: `docs: atualiza o CLAUDE.md com os terminais`.
- [X] T069 [P] Conferir o pacote: rodar `.venv/bin/pytest tests/test_package_data.py` (todo arquivo de `src/cidadolandia/web` está coberto por `web/*`, inclusive `xterm.mjs`, `xterm.css` e `xterm.LICENSE`) e confirmar com `git diff --stat main -- cidadolandia.example.toml` que o exemplo de configuração **não** mudou, porque a opção é de linha de comando.
- [X] T070 Conferir a spec contra o código, requisito por requisito: para cada FR-001 a FR-035 e SC-001 a SC-014 de [spec.md](./spec.md), apontar o teste (`pytest` ou `node`) ou a etapa do [quickstart](./quickstart.md) que o prova, e escrever a tabela no final do próprio `specs/005-terminal-ao-vivo/checklists/requirements.md`, na seção `## Cobertura`. Requisito sem teste ou sem etapa manual **bloqueia** a conclusão: escrever o teste.
- [X] T071 Verificação final: `.venv/bin/pytest`, `node --test "tests/js/*.test.js"`, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .`, mostrando os números (esperado: acima de 251 e 110, nenhum falho). Rodar `.venv/bin/python -m cidadolandia --config cidadolandia.toml --view-terminals` com uma configuração de teste, conferir a linha do token na tela do terminal e `curl -i http://127.0.0.1:<porta>/terminals/sessions?project=x` (esperado 401), e parar **só** o servidor que você mesmo iniciou. Apagar a pasta temporária do xterm criada em T040. Anotar no relatório o que **não** foi verificado: tudo da seção 4 do quickstart, que exige tmux 3.2+ e um navegador.
- [ ] T072 Pedir ao usuário que rode o [quickstart](./quickstart.md) com um tmux de verdade (seções 2 a 4) e conferir cada item da tabela da seção 4. **Não** marcar a feature como pronta sem esse retorno. Commitar o que sobrar: `docs: marca o terminal ao vivo como feito` só depois do retorno.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: sem dependências.
- **Foundational (Phase 2)**: depende da Setup (T003 para a `websockets` ficar instalada). Bloqueia todas as histórias.
- **US3 (Phase 3)**: depende da Foundational (`tmux.py`, `sessions_of_project`, `terminal-link.js`). Bloqueia a US1: sem acesso e token não há rota.
- **US1 (Phase 4)**: depende da US3. Usa o tmux falso estendido (T030), o xterm copiado (T040) e `viewer.py`.
- **US4 (Phase 5)**: depende da US1 (o WebSocket e `terminal-socket.js` existirem). **A feature não é usável antes dela.**
- **US2 (Phase 6)**: depende da US1 e da US4 (a página do terminal e o `terminal.js`).
- **US5, US6, US7 (Phases 7 a 9)**: dependem da US1 e da US4. US5 mexe em `viewer.py`, US7 mexe em `viewer.py`, `terminal_api.py`, `terminal-socket.js` e `terminal.js`. **US7 vem depois de US5** (mesmo `viewer.py`). A US6 só mexe em `terminals.js` e `index.html` e pode ir antes ou depois das duas.
- **Polish (Phase 10)**: depende de tudo.

### Dentro de cada história

- Testes primeiro, devem falhar. Depois o servidor, depois a tela.
- `tests/test_web_files.py` é tocado em quase toda fase: por isso só há `[P]` entre arquivos diferentes, e os testes dele são feitos na ordem.
- `terminals.js`, `terminal.js`, `terminal-socket.js`, `terminal.css` e `screen.css` também são tocados em várias fases: fazer na ordem.

### Parallel Opportunities

- Foundational: T004 (projetos) e T006/T007 (tmux falso) e T012 (fragmento) mexem em arquivos diferentes e podem andar juntos; T010 só depende de T005.
- US3: T014, T015, T016, T017 e T018 são arquivos de teste diferentes; T020 a T024 (servidor) e T025 a T028 (tela) são dois blocos independentes depois dos testes, e só T027 depende de T025 e T026.
- US1: T031, T032, T033, T034 e T035 em paralelo; no servidor T037 antes de T038; na tela T041, T042 e T043 em sequência (a `terminal.js` usa a `terminal-socket.js` e a `terminal.html`).
- US4, US5, US6 e US7: os testes de cada fase (`[P]`) em paralelo entre si.

### Parallel Example: US3

```text
Em paralelo (arquivos de teste diferentes):
  T014 tests/test_terminal_access.py
  T015 tests/test_display.py
  T016 tests/test_main.py
  T017 tests/test_state_endpoint.py + tests/test_web_files.py
  T018 tests/js/terminals.test.js

Depois, dois blocos independentes:
  Servidor: T020 → T021 → T022, T023, T024
  Tela:     T025 → T026 → T027 → T028
```

---

## Implementation Strategy

### MVP primeiro

1. Fases 1 e 2 (Setup e Foundational).
2. Fase 3 (US3): a base de segurança. Parar e validar com `curl`.
3. Fase 4 (US1): o terminal ao vivo. Parar e validar com um tmux de verdade (quickstart, história 1).
4. Fase 5 (US4): só leitura. **Só aqui o MVP pode ser usado.**
5. Fase 6 (US2): tela cheia. MVP completo, com a conferência manual do quickstart antes de seguir.

### Entrega incremental

Depois do MVP: US5 (fechar não encerra), US6 (projeto sem sessão), US7 (sessões e conexão), e o Polish. Cada fase deixa os testes verdes e tem commits de uma linha.

### O que pode dar errado, e o que fazer

- **Um comportamento do tmux real contraria o plano** (tabela da seção 4 do quickstart): ajustar a função pequena responsável (`status_lines`, os argumentos do `attach` em `viewer.py`, o formato de `list_sessions`), atualizar o contrato e o tmux falso junto, e dizer ao usuário. Nunca enfraquecer um teste.
- **A CSP da `terminal.html` bloquear o xterm ou o WebSocket no navegador**: ajustar só o `connect-src` ou o `style-src` dessa página, com teste, e dizer ao usuário.
- **Um teste de hoje não couber na lista de [test-changes.md](./test-changes.md)**: parar e perguntar, sem mexer nele.

---

## Notes

- `[P]` = arquivos diferentes, sem dependência de tarefa incompleta.
- `[Story]` liga a tarefa à história da spec. Setup, Foundational e Polish não têm.
- Cada história é verificável sozinha, com o tmux falso nos testes e o tmux de verdade no quickstart.
- Nenhum teste existente foi alterado por este arquivo. As mudanças em testes de hoje (T017, T019, T036, T047, T050 e T066) seguem [test-changes.md](./test-changes.md), aprovado por você em 2026-12-26.
