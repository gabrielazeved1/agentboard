# Test changes: o que muda, o que entra no lugar

Seu CLAUDE.md diz: nunca apagar nem enfraquecer um teste para ele passar. Esta feature troca, **por decisão sua**, a credencial de cada pedido
de terminal: o token só serve para entrar, e cada pedido passa a levar o acesso, num cookie. Muitos testes da 005 e da 006 mandam o token em
cada pedido. Eles não protegem "mandar o token", e sim "sem credencial certa, nada", e essa proteção continua.

- **Nenhum teste sai sem um equivalente**, e cada novo é **igual** ou **mais estrito**. Em especial, o token certo mandado do jeito antigo
  (cabeçalho, endereço ou campo da mensagem) passa a ser **recusado**: isso vira asserção nova.
- **O corpo da maioria dos testes não muda**: muda o ajudante que monta a conexão (grupo A). Os testes de ver e digitar continuam iguais.
- **Aprovado pelo usuário em 2026-12-27**, junto com o PATCH 2.0.2 do princípio II da constituição (research.md, item 10).

Tudo isto é plano. Nenhum teste foi alterado ou escrito ainda.

## A. Ajudantes e fixtures (os testes que os usam não mudam)

| Onde | Hoje | Com a 007 |
| --- | --- | --- |
| `tests/conftest.py::make_terminal_client` (e `terminal_client`, `control_client`) | cria o cliente | cria o cliente e **entra** (`POST /terminals/login` com o token e a origem local). Nova fixture `signed_out_client`, que não entra, para os testes de recusa |
| `open_message` em `tests/terminal_ws.py`, `test_terminal_stream.py`, `test_terminal_privacy.py`, e `open_text` em `test_terminal_access.py` | `{"type","token","project","session"}` | sem `token` |
| `connect` em `tests/terminal_ws.py` e `test_terminal_stream.py` | manda `Origin` e `Host` | manda também `Cookie` com o acesso do cliente. O `TestClient` não manda o cookie sozinho no WebSocket (research.md, item 9) |
| `BEARER` em `test_terminal_access.py` e `test_terminal_privacy.py` | cabeçalho com o token em cada `GET /terminals/sessions` | sai. O cliente já tem o acesso. O cabeçalho passa a ser usado só no teste que prova que ele **não** dá acesso |
| `OPEN` e `open_for_typing` em `test_terminal_uvicorn.py` | mensagem com token | o teste entra antes (por `urllib`, com a origem local) e manda o cookie no aperto de mão, como o navegador |

## B. Testes de Python cujo sentido muda (token → acesso)

| Teste de hoje | Muda para | Força |
| --- | --- | --- |
| `test_terminal_access.py::test_sessions_without_a_good_token_answer_401` | `test_sessions_without_a_valid_access_answer_401`: sem cookie, cookie inventado, acesso vencido, acesso depois de Sair, **e só o `Authorization: Bearer <token certo>`**, todos 401 sem chamar o tmux | **mais estrito** (o token certo no cabeçalho, que hoje passa, passa a ser recusado) |
| `…::test_sessions_from_another_site_are_refused_even_with_the_token` | `…_even_with_a_valid_access`: `Origin` de outro site e de **outra porta** (`127.0.0.1:3000`), e `Sec-Fetch-Site: same-site`, todos 403 | **mais estrito** (outra porta e `Sec-Fetch-Site` são novos) |
| `…::test_sessions_from_the_own_page_or_without_origin_go_on` | o mesmo, com o acesso em vez do token, e também com `Sec-Fetch-Site: same-origin` | igual |
| `…::test_an_unknown_project_answers_404_with_the_right_token` | `…_with_a_valid_access` | igual |
| `…::test_the_checks_go_in_a_fixed_order` | desligada → origem → acesso (em vez de token) | igual |
| `…::test_the_error_bodies_never_repeat_the_request` | também confere que o valor do cookie não volta | **mais estrito** |
| `test_terminal_stream.py::test_a_refused_open_closes_with_the_right_code_and_shows_nothing` | o caso "token errado → 4401" vira "sem cookie" e "cookie inventado" → 4401. Novo caso: mensagem com o campo `token` → 4400 | igual para os outros casos, **mais estrito** no novo |
| `…::test_the_token_is_only_accepted_in_the_first_message` (token no endereço e no cabeçalho não valem) | `test_the_access_only_comes_from_the_cookie`: token certo no endereço, no `Authorization` ou como campo da mensagem nunca dá acesso (4401, ou 4400 para o campo), e nada chega ao tmux | **mais estrito** (o campo da mensagem, que hoje é o jeito certo, passa a ser recusado) |
| `test_terminal_control.py::test_a_restarted_server_with_another_token_refuses_the_old_one_and_takes_no_keys` | `…_refuses_the_old_access_…`: o cookie do servidor antigo, num servidor novo, fecha com 4401, e nenhuma tecla chega | igual |
| `…::test_the_same_refusals_of_the_view_apply_to_the_control` | o caso de token errado vira acesso ausente ou inventado | igual |
| `test_terminal_privacy.py::test_terminal_content_and_the_token_never_reach_disk_logs_screen_or_answers` e `…::test_what_is_typed_and_the_token_never_reach…` | o fluxo ganha entrar, tentativa errada, trava e sair. Os segredos procurados passam a ser o marcador, o token **e o valor do cookie**. A lista de recusas troca "token-errado" por "sem acesso" | **mais estrito** (um segredo a mais procurado em todo lugar) |
| `test_main.py::CONTROL_LINE` (usado por `test_the_two_options_turn_the_control_on_and_the_notice_says_so`) | o texto novo da linha do controle (contrato) | igual |

## C. Testes de arquivos da página

| Teste de hoje | Muda para | Força |
| --- | --- | --- |
| `test_web_files.py::NAVIGATION_CONTROL_IDS` (lista) | ganha `access-leave` (o botão Sair) | lista ganha um item, o resto continua proibido |
| `test_terminal_files.py::test_the_terminal_page_only_has_the_token_form` | `allowed_ids` ganha `access-leave` | igual |
| `test_web_files.py::test_the_token_is_stripped_from_the_address` | `history.replaceState` passa a ser conferido em `access.js` (que é quem lê o token do endereço). As proibições (`pushState`, `location.*=`, `localStorage` nos scripts de terminal) continuam e passam a valer também em `access.js` | igual, um arquivo a mais varrido |
| `test_web_files.py::test_the_socket_script_has_two_sends_the_open_message_and_the_input` | a abertura passa a ser `{ type: "open", project, session, ...modeField }` (sem `token`). Novo: `token` não aparece no `terminal-socket.js` | **mais estrito** |
| `test_web_files.py::test_the_terminal_page_reacts_to_a_drop_a_refusal_and_a_refused_token` | `onTokenRejected` vira `onAccessRefused` e recebe o motivo (4401, 4402, 4410) | igual |
| `test_web_files.py::SCRIPTS` e `tests/test_privacy.py` (listas) | ganham `access.js` e `/access.js` | listas ganham um item |

### Achado ao gerar as tarefas (aprovado em 2026-12-27)

| Teste de hoje | Muda para | Força |
| --- | --- | --- |
| `test_web_files.py::test_the_scripts_use_no_other_way_to_talk_to_the_network_or_to_store_things`: a palavra `POST` (e outras 13) proibida em todo script, com uma exceção nomeada (`WebSocket` em `terminal-socket.js`) | uma segunda exceção nomeada: `POST` só em `access.js`. Novo no mesmo teste: `access.js` tem **exatamente dois** `method: "POST"`, um para `/terminals/login` e um para `/terminals/logout`; `BroadcastChannel` só aparece em `access.js`; as outras 13 palavras (inclusive `document.cookie` e `sessionStorage`) continuam proibidas também nele | igual para todos os outros arquivos, **uma** exceção nomeada, e mais estrito dentro dela |

### Achados na implementação (aprovados em 2026-12-27)

| Teste de hoje | Muda para | Força |
| --- | --- | --- |
| `test_web_files.py::test_the_scripts_only_fetch_the_known_get_calls`: `method:` e `body:` proibidos em todo script, e a lista de sessões com `headers: { Authorization:` | a lista de sessões **sem** cabeçalho. `method:` e `body:` continuam proibidos em todos os scripts menos `access.js`, que tem exatamente dois `method: "POST"` (entrar e sair) e um único `body:`, que é `body: JSON.stringify({ token })` | igual para os outros scripts, mais estrito dentro da exceção |
| `test_web_files.py::PANEL_TEXTS` (lista) | `Mostrar terminal` vira `Entrar` (contrato), e entra a ajuda nova com as 8 horas | lista ganha um item, um troca de texto |
| `test_terminal_files.py::test_the_terminal_page_still_has_no_box_or_button_to_write_commands`: exatamente 1 botão | 2 botões, e o segundo é exatamente `<button id="access-leave" type="button">Sair</button>`. Continua 1 campo e 1 formulário | igual, com o botão a mais nomeado |

## D. Testes de JavaScript

| Arquivo | Testes de hoje | Muda para | Força |
| --- | --- | --- | --- |
| `tests/js/terminals.test.js` | os que guardam o token na memória do painel: `the token of the address is used…`, `a token that the server refuses is forgotten…`, `typing the token or the whole link…`, `the token goes to the frame only in the fragment…`, `the fullscreen button opens the tab… with the token in the fragment`, `the token stays in memory after closing…`, `the blanked frame no longer carries the token…`, `nextPanelMode asks for the token…` | o painel pergunta ao `access.js`: entrar pelo formulário chama `enter`, 401 nas sessões mostra a tela de entrar, o quadro e a tela cheia abrem **sem** token no endereço, e reabrir o quadro não pede nada porque o acesso é do navegador. `parseTokenInput` e `MESSAGES` ficam (com os textos novos do contrato) | **mais estrito** onde havia token no endereço (agora nunca há) |
| `tests/js/terminal-link.test.js` | `buildLink adds the token…`, `applyHashChange takes the token…`, `…reconnects only with a new token…`, `…does not reconnect without a token`, `openFullscreen…` | `buildLink` não aceita mais token (um token passado não aparece no fragmento). `applyHashChange` só troca de sessão: entrar pelo link é do `access.js`. `stripToken` e `parseLink` ficam, porque o link do servidor continua trazendo o token | **mais estrito** (`buildLink` com token passa a ser provado sem token) |
| `tests/js/main.test.js` | `the token of the link is taken out of the address of the page`, `the token never goes to the storage` | os mesmos, agora pelo `access.js`, e `the token never goes to the storage` passa a conferir também `document.cookie` | **mais estrito** |
| `tests/js/terminal-socket.test.js` | `on open it sends one text message with the four fields`, `each attempt sends one open message…`, `4401 stops the retries…`, `the page reconnects with the new token…`, os dois de `mode` | a abertura tem três campos (mais `mode`). 4401, 4402 e 4410 param as tentativas e dizem o motivo. Reconectar depois de entrar abre outro socket sem token | igual, com dois códigos a mais conferidos |
| `tests/js/terminal-keyboard.test.js` | `connecting, needing the token or refused is waiting`, `nothing typed while the token is wrong goes out with the new token` | o mesmo, com "sem acesso" no lugar de "token errado" | igual |

## Novos (só acrescentam)

`tests/test_logins.py`, `tests/test_terminal_login.py`, `tests/js/access.test.js`, e testes acrescentados em `test_terminal_uvicorn.py`,
`test_terminal_privacy.py`, `test_main.py` e `test_terminal_files.py`.

## O que continua exatamente como está

- `test_terminal_access.py`: os testes de `accepts_token` (o token continua conferido, agora no `login`) e os de `TerminalAccess` desligado.
- Todos os testes de ver e de digitar em `test_terminal_stream.py` e `test_terminal_control.py` que não estão acima: só passam pelo ajudante novo.
- `test_tmux.py`, `test_real_tmux.py`, `test_keyboard.py`, `test_viewer.py`.
