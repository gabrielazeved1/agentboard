# Test changes: o que muda, o que entra no lugar

Seu CLAUDE.md diz: nunca apagar nem enfraquecer um teste para ele passar. Esta feature **substitui por decisão sua** a regra
"a tela não mostra terminal nem tem controle", e uma parte dos testes da 004 protege exatamente essa regra. Por isso:

- **Nenhum teste sai sem um equivalente ao lado**, e cada novo é **igual** ou **mais estrito** sobre o que continua proibido.
- O que deixa de ser proibido é só o que a spec 005 liberou: controles de navegação numa lista fixa, e o WebSocket **num** arquivo.
- Cada linha diz o que muda, o que entra no lugar e a força. **Precisa da sua aprovação** antes de eu tocar em qualquer teste existente.

Tudo isto é plano. Nenhum teste foi alterado ou escrito ainda.

## Testes que mudam

### `tests/test_web_files.py`

| Teste de hoje | Muda para | Força |
| --- | --- | --- |
| `test_the_page_has_no_controls_to_send_anything`: proíbe `<button`, `<input`, `<form`, `<textarea`, `<select`, `<a ` em `index.html` | `test_the_page_only_has_the_navigation_controls`: `<textarea`, `<select` e `<a ` continuam proibidos. `<button`, `<input`, `<form` e `<iframe` só podem ser os da lista do contrato (ids `terminal-close`, `terminal-fullscreen`, `token-form`, `token-input`, o submit do formulário, os botões dentro de `#session-buttons` e `terminal-frame`). Qualquer outro falha. | **mais estrito** para tudo fora da lista, e igual para o que sobra proibido |
| mesma regra para a `terminal.html` | `test_the_terminal_page_only_has_the_token_form`: só `token-form`, `token-input` e o submit | novo |
| `test_the_scripts_only_make_one_get_to_state`: um único `fetch(` em todos os scripts | `test_the_scripts_only_fetch_the_known_get_calls`: exatamente três `fetch(`, cada um num arquivo e com o texto exato: `fetch("/state", { cache: "no-store", signal })` no `main.js`, e `fetch("/terminals/status", …)` e `fetch("/terminals/sessions?…", { headers: { Authorization … } })` no `terminals.js`. Nenhum `method:` nem corpo. | igual para `/state`, mais estrito nos outros (texto exato) |
| `test_the_scripts_use_no_other_way_to_talk_to_the_network_or_to_store_things`: `WebSocket` proibido em todo script | mesmo teste, com `WebSocket` proibido em todo script **menos** `terminal-socket.js`. Todos os outros nomes (`POST`, `PUT`, `DELETE`, `PATCH`, `XMLHttpRequest`, `EventSource`, `sendBeacon`, `sessionStorage`, `document.cookie`, `indexedDB`, `caches.`, `navigator.storage`, `console.`) continuam proibidos em todos, inclusive no novo. | igual, com **uma** exceção nomeada |
| (novo, par do anterior) | `test_the_socket_script_has_one_send_and_it_is_the_open_message`: `terminal-socket.js` tem exatamente uma chamada `.send(`, com `type: "open"`, e nenhuma função exportada a expõe | novo, protege FR-014 |
| (novo) | `test_no_script_listens_to_what_the_user_types_or_pastes`: nenhum `onData`, `onBinary`, `onKey`, `keydown`, `keypress`, `keyup`, `paste`, `wheel`, `contenteditable` nos scripts próprios | novo, protege FR-014 |
| `test_nothing_in_the_page_points_to_an_outside_address`: nenhum `http://` ou `https://` em `.html`, `.css` e `.js` | mesma checagem nos arquivos próprios. O `xterm.css` copiado tem dois comentários com endereço (`bellard.org`, `github.com/chjj`), então ele sai desta varredura e ganha: nenhum `@import`, nenhum `url(`, e o sha256 fixo. O `xterm.mjs` ganha: nenhum `fetch(`, `XMLHttpRequest`, `import(` nem `WebSocket(`, e o sha256 fixo. | igual para os próprios, **mais estrito** para os copiados (hoje eles nem existem) |
| `SCRIPTS = ["state.js", "watcher.js", "main.js", "colors.js"]` (servidos como JavaScript) | ganha `terminals.js`, `terminal-link.js`, `terminal.js`, `terminal-socket.js` e `xterm.mjs` | mais estrito |
| `test_root_serves_the_page` | mantém todas as asserções e acrescenta as do quadro (`id="terminal-panel"`, `id="terminal-frame"`, `hidden`) | mais estrito |
| `test_the_page_writes_no_inline_style_or_inline_script` | roda também sobre a `terminal.html` (sem `style=` e sem `<script>` sem `src`) | mais estrito |

### `tests/test_state_endpoint.py` e `tests/test_web_files.py::test_favicon_answers_204…`

As asserções de `content-security-policy == "default-src 'self'"` **não mudam**: continuam valendo para `/state`, `/events`, `/`, os scripts,
`/favicon.ico` e todos os erros. O novo `test_the_terminal_page_has_its_own_policy` confere a CSP de `/terminal.html` palavra por palavra,
e que `script-src` não aparece nela (cai no `default-src 'self'`).

### `tests/test_privacy.py`

Dois testes mudam:

- `test_the_state_and_the_page_never_show_the_marker_or_the_project_folder` ganha `/terminal.html`, `/terminals.js`, `/terminal.js`,
  `/terminal-link.js`, `/terminal-socket.js` na lista de caminhos. Mais estrito.
- O teste do `EVENT_NAMES` não muda.
- Novo, em `test_terminal_privacy.py`: o marcador `MARCADOR-NAO-GRAVAR` escrito pelo tmux falso na sessão **e** o token
  não aparecem em nenhuma resposta HTTP, nenhum arquivo gravado (`tmp_path` e a pasta de trabalho), `caplog` (nível `DEBUG`), `capsys` ou
  no `repr` do estado do servidor. A única exceção é a linha do token na tela do terminal, que o teste lê pelo `write` que ele mesmo injeta.

### `tests/test_display.py`

`render(states, now)` ganha um terceiro parâmetro opcional (`notice=None`). Os testes de hoje continuam como estão (com `notice` ausente, a saída é
idêntica byte a byte: ganha um teste de igualdade). Novos: o aviso aparece na saída, depois da lista, e `run_display` o repete a cada redesenho.

### `tests/test_projects.py`

`find_project` fica igual, extraindo `deepest_containing`. Nenhum teste muda. Novos testes de `deepest_containing`: pasta igual, subpasta, projeto aninhado (vence o mais fundo),
pasta de fora, link simbólico, pasta que só começa com o mesmo texto (`/p/api2` não é de `/p/api`), caminho relativo.

### `tests/test_main.py`

Os quatro testes de hoje não mudam. Novos: `--view-terminals` liga o acesso e põe o link com o token no aviso da tela; sem a opção, o aviso não existe;
o token muda a cada partida; `ws_max_size` está na configuração do Uvicorn.

### `tests/js/watcher.test.js` e `tests/js/main.test.js`

Os testes de hoje não mudam. `watcher.test.js` ganha o caso do `parse` por parâmetro (o padrão continua `parseSnapshot`). `main.test.js` ganha o caso
de ativar uma pasta por clique, Enter e Espaço, e o de que as pastas não mudam de lugar ao abrir o quadro.

## Testes novos (resumo)

| Arquivo | O que prova | Requisitos |
| --- | --- | --- |
| `test_tmux.py` | a linha do `list-sessions` é lida (nome, tamanho, caminho com tabulação); linhas ruins são descartadas; versões `3.4`, `3.3a`, `next-3.5`, `2.9`, `master`; tmux ausente, sem servidor, tempo estourado; os argumentos exatos de cada chamada e nenhum `shell=True`; o conjunto de verbos usados é fechado | FR-002, FR-019, FR-023, FR-029 |
| `test_terminal_sessions.py` | sessão na pasta, em subpasta, em projeto aninhado, de fora e com link simbólico; só as sessões do projeto aparecem; o caminho nunca sai | FR-001, FR-002, SC-012 |
| `test_terminal_access.py` | desligada recusa tudo (HTTP e WebSocket); sem token, com token errado, `Origin` de outro site (mesmo com token certo), sem `Origin` no WebSocket, `Host` de fora; alvo não listado; corpos de erro fixos | FR-010 a FR-017, SC-006, SC-007 |
| `test_terminal_stream.py` | a saída do falso chega em binário e na ordem; `ready` traz o tamanho certo com a barra de status; mudança de tamanho reinicia o cliente e manda `resize`; `ended` e fechamento 1000; qualquer mensagem do navegador fecha com 1008 e **nada** chega ao `stdin` do falso; o cliente é encerrado ao fechar e a sessão do cenário continua; o ambiente do cliente não tem `TMUX` | FR-003 a FR-005, FR-014, FR-018, FR-021, FR-022, FR-024 |
| `test_terminal_privacy.py` | marcador e token fora de log, disco, resposta e saída | FR-012, FR-027, FR-028, SC-010 |
| `test_terminal_uvicorn.py` | com o Uvicorn de verdade e a biblioteca `websockets`: o aperto de mão com a `Origin` certa funciona e com a errada termina em 403; primeira mensagem grande demais fecha com 1009 | dependência nova, FR-016 |
| `test_terminal_files.py` | sha256 dos arquivos copiados, `THIRD_PARTY.md`, estrutura da `terminal.html`, CSP, `.mjs` servido como JavaScript | FR-034, FR-035 |
| `tests/js/terminal-link.test.js` | fragmento de ida e volta com espaço, acento, `#`, `&`, `=`, `%`; o token sai do endereço; nome da aba e título | FR-006 a FR-008, FR-015 |
| `tests/js/terminal-socket.test.js` | primeira mensagem, binário vai ao terminal, `ready`, `resize`, `ended` sem reconexão, 4401 pede o token, queda marca desatualizado e reconecta com intervalo que dobra, nada além do `open` é enviado | FR-014, FR-022, FR-026, SC-013 |
| `tests/js/terminals.test.js` | botões a partir da lista, a escolhida não muda com sessão nova, sessão que some vira encerrada, a primeira ao reabrir | FR-001, FR-024 |

O tmux falso (`tests/fake_tmux.py`) é descrito em [research.md](./research.md), item 10.

## O que o plano **não** testa automaticamente

- O desenho do xterm no navegador com cores e cursor reais, e o que o tmux **de verdade** faz com `-r`, `-f ignore-size`, `-T 256,RGB` e a
  barra de status. Vão pelo [quickstart.md](./quickstart.md), com os resultados esperados escritos.
- A CSP da `terminal.html` aceitando o WebSocket e o xterm num navegador de verdade. Vai pelo quickstart.
