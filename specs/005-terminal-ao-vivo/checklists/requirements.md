# Specification Quality Checklist: Terminal ao vivo (somente leitura)

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-26
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

## Requirement Completeness

- [x] No [NEEDS CLARIFICATION] markers remain
- [x] Requirements are testable and unambiguous
- [x] Success criteria are measurable
- [x] Success criteria are technology-agnostic (no implementation details)
- [x] All acceptance scenarios are defined
- [x] Edge cases are identified
- [x] Scope is clearly bounded
- [x] Dependencies and assumptions identified

## Feature Readiness

- [x] All functional requirements have clear acceptance criteria
- [x] User scenarios cover primary flows
- [x] Feature meets measurable outcomes defined in Success Criteria
- [x] No implementation details leak into specification

## Notes

- A constituição foi conferida: I (cada história tem teste independente), II (FR-010 a FR-021, FR-027 a FR-029: ver ligado só ao iniciar, token, origem, só sessões listadas, sem shell, sem conteúdo em disco ou log, nada enviado à sessão), III (FR-016) e IV (FR-012 e FR-027: nem o token nem o conteúdo vão a log).
- "tmux" aparece porque é o domínio pedido pelo usuário. O FR-029 (sem shell, lista de argumentos) repete uma regra obrigatória da constituição, e não uma escolha de implementação.
- O usuário citou "FR-018" como a regra de não haver controles. Essa numeração é da feature 003. Na 004 a regra é o FR-026, e o FR-018 dela trata da conexão. O FR-035 e as Assumptions registram a correção.
- Esta spec contradiz pontos da 004 (FR-026, FR-029, SC-012 e a assunção de que as pastas não têm ação). A 004 precisa ser atualizada no planejamento.
- Revisão de 2026-12-26: "uma aba por sessão" virou "um botão por sessão", e o clique no terminal abre uma tela cheia noutra aba do navegador (história 2). "Fechar a aba" passou a valer para a aba de tela cheia e a do navegador.
- Decisões tomadas por padrão, sem pergunta: sessão do projeto é a de pasta de trabalho dentro da pasta do projeto, um terminal por vez na pasta, painel ativo da janela ativa, só a área visível (sem histórico), "tela cheia" é a página inteira da aba e não o modo de tela cheia do navegador, token só na memória das páginas e repassado à aba aberta por clique.

## Cobertura

Cada requisito aponta o teste que o prova (`py` = pytest em `tests/`, `js` = `node --test` em `tests/js/`) e, quando só um navegador
com tmux de verdade prova, a verificação manual feita em 2026-12-26 com **tmux 3.8a e Firefox (sem interface)** contra o servidor real.
"Manual" abaixo quer dizer isso. Chrome, Safari, leitor de tela de verdade e uso só pelo teclado de verdade **não** foram conferidos
(ver "Não verificado" no fim).

| Requisito | Prova automática | Prova manual |
| --- | --- | --- |
| FR-001 botão por sessão, escolhido marcado, troca | js `terminals.test.js`: um botão por sessão e o terminal da primeira; escolher outro troca só a sessão do quadro | quadro com `api-dev` e `ação 1`, troca pelo botão |
| FR-002 sessão pertence ao projeto (subpasta, mais específico) | py `test_terminal_sessions.py` (todos), `test_terminal_access.py::test_sessions_of_another_project_do_not_leak` | – |
| FR-003 mesmo texto, cores e cursor | py `test_terminal_stream.py::test_open_message_starts_the_stream` (bytes e ordem); `test_real_tmux.py` | texto, acento, emoji, largos, negrito, sublinhado, invertido, 16/256/24 bits e cursor conferidos no DOM do xterm |
| FR-004 atualiza sozinho em até 1 s | py `test_terminal_stream.py` (leitura por `add_reader`, sem espera fixa) | 25 atualizações medidas: atraso máximo 121 ms |
| FR-005 sem reorganizar, sem mudar o tamanho | py `test_the_tmux_client_gets_the_exact_arguments_and_no_tmux_variable` (`-f ignore-size`); `test_the_session_is_untouched` | tamanho da janela igual com o terminal aberto (a rolagem com a janela menor **não** foi conferida) |
| FR-006 clique abre aba, reaproveita, não chega à sessão | js `terminal-link.test.js` (`openFullscreen`, nome de aba por sessão, bloqueado); `terminals.test.js` (botão de tela cheia, aviso de bloqueio); py `test_the_fullscreen_call_has_no_noopener` | 1º clique abriu 1 aba, 2º e 3º reaproveitaram, outra sessão abriu outra |
| FR-007 tela cheia ocupa a página, título com projeto e sessão | py `test_the_terminal_page_has_embed_and_fullscreen_rules`, `test_the_title_is_set_with_text_only`; js `windowTitle` | título `meuprojeto · api-dev — Cidadolândia` |
| FR-008 token no fragmento, sai da barra, recarregar pede de novo | js `terminal-link.test.js` (`stripToken`, `applyHashChange`); py `test_the_token_is_stripped_from_the_address` | endereço sem token; recarregar mostra o formulário e nenhum terminal |
| FR-009 sessão ou projeto não listado | py `test_a_refused_open_closes_with_the_right_code_and_shows_nothing`, `test_a_session_that_is_not_found_gets_its_own_message_in_portuguese` | `terminal.html#…session=inexistente` e projeto inexistente: mensagem e nenhum terminal |
| FR-010 desligada por padrão, ligar não liga controle | py `test_main.py::test_without_the_option_the_access_is_off_and_there_is_no_notice`, `test_the_view_option_turns_the_access_on_and_puts_the_link_in_the_notice` | – |
| FR-011 desligada recusa tudo e a tela diz como ligar | py `test_sessions_are_refused_when_off_and_the_tmux_is_never_called`, `test_the_websocket_is_refused_when_off_and_the_tmux_is_never_called`; js `terminals.test.js` (painel diz desligada) | – |
| FR-012 token novo a cada início, só na tela do terminal | py `test_main.py::test_the_token_is_new_in_every_start`, `test_the_screen_shows_the_link_but_nothing_else_shows_the_token`, `test_terminal_privacy.py` | linha `Terminais ao vivo ligados. Abra: …#token=…` na tela |
| FR-013 sem token ou errado: recusa sem revelar | py `test_sessions_without_a_good_token_answer_401`, `test_the_token_is_only_accepted_in_the_first_message`, `test_the_error_bodies_never_repeat_the_request` | `curl` 401; WebSocket com token errado fecha 4401 |
| FR-014 pede o token, avisa quando erra, tenta de novo | js `terminals.test.js` (token recusado volta a pedir com aviso; texto inválido não envia nada) | formulário no iframe e no quadro principal depois de reiniciar o servidor |
| FR-015 token só na memória | js `main.test.js::the token never goes to the storage`; py `test_the_token_is_stripped_from_the_address`, `test_local_storage_is_only_used_by_the_color_scripts` | – |
| FR-016 confere origem e Host, só a própria máquina | py `test_terminal_access.py` (origem, Host, handshake), `test_terminal_uvicorn.py` (Origin errada e ausente: 403 no Uvicorn real), `test_main.py::test_server_config_is_fixed_to_loopback…` | `curl` com `Origin` de fora: 403; `Host` de fora: 400 |
| FR-017 só age em sessão que listou | py `test_terminal_stream.py::test_a_tmux_that_cannot_serve_closes_with_not_found`; `test_real_tmux.py::…does_not_match_a_name_by_prefix` | prefixo `api` de `api-dev`: 4404 |
| FR-018 nada chega à sessão | py `test_anything_the_browser_sends_after_the_first_message_closes_with_1008_and_reaches_nothing`, `test_no_function_writes_to_the_pty`, `test_the_session_is_untouched`; js `terminal-socket.test.js::nothing else is ever sent` | texto enviado pelo WebSocket: fecha 1008, painel e tamanho iguais, nenhum arquivo criado |
| FR-019 só controles de navegação | py `test_the_page_only_has_the_navigation_controls`, `test_the_only_control_inside_a_template_is_the_session_button`, `test_no_script_listens_to_what_the_user_types_or_pastes` | – |
| FR-020 aviso de só leitura sempre visível | py `test_the_read_only_notice_is_always_on_the_terminal` | visível no quadro e na barra da tela cheia |
| FR-021 ver não altera a sessão | py `test_the_session_is_untouched`, `test_the_server_never_asks_tmux_to_kill_or_detach_anything` | `capture-pane` igual antes e depois; cliente `read-only`; tamanho igual |
| FR-022 fechar não encerra a sessão | py `test_closing_the_socket_ends_the_client_and_leaves_the_session`, `test_viewer.py` (cancelar, erro no bloco), `test_terminal_uvicorn.py` (cliente teimoso morto em ≤ 3 s, queda de TCP) | quadro fechado: 0 clientes, 2 sessões vivas |
| FR-023 projeto sem sessão, sem tmux, tmux antigo | js `terminals.test.js` (`no-session`, `tmux-old`, volta sozinho); py `test_sessions_without_a_tmux_server`, `…with_an_old_tmux`, `…without_the_tmux_program`, `test_the_no_session_texts_are_in_the_script_and_show_no_path` | pasta `vazio`: explicação sem caminho; botão em ≤ 6 s ao criar sessão |
| FR-024 acompanha sessões, novas e encerradas | js `terminals.test.js` (`planSessionButtons`, botão de sessão encerrada, primeira consulta); py `test_viewer.py`, `test_a_session_that_goes_away…` | sessão nova com botão em 0,8 s; encerrada em 0,2 s |
| FR-025 só acompanha o que está à vista | js `terminals.test.js` (fechar para as consultas; outra pasta troca a consulta; escolher outra sessão) | – |
| FR-026 aviso e marca de desatualizado, reconecta, token novo | js `terminal-socket.test.js` (transições, 1 s dobrando até 8 s, 4401); py `test_the_panel_is_marked_when_the_connection_to_the_server_is_lost`, `test_the_terminal_marks_stale_and_ended_differently…` | servidor parado: "Desatualizado" em 0,2 s, banner em 1 s; religado: pediu o token novo e voltou ao vivo |
| FR-027 conteúdo nunca em disco, log ou armazenamento | py `test_terminal_privacy.py` (duas mutações conferidas), `test_privacy.py` (páginas novas) | – |
| FR-028 servidor não guarda o conteúdo | py `test_terminal_privacy.py::…repr…estado do app`; `Viewer` repassa por pedaços (`read_chunks`) | – |
| FR-029 sem shell, lista de argumentos | py `test_tmux.py::test_the_code_never_uses_a_shell_and_only_these_tmux_verbs`, `test_a_session_name_with_space_and_accent_is_one_argument` | – |
| FR-030 falha não atrapalha eventos nem pastas | py `test_terminal_uvicorn.py::test_the_state_of_the_folders_keeps_updating_with_five_terminals_open` (tmux lento e falhando; mutação conferida), `test_tmux.py::test_cancelling_a_call_does_not_leave_the_tmux_process_behind` | – |
| FR-031 teclado: pasta, botões, tela cheia, sem prender | js `main.test.js` (Enter e espaço, nenhuma outra tecla); py `test_the_terminal_script_makes_the_terminal_read_only` (`tabIndex = -1`) | só pelo teclado: **não** conferido |
| FR-032 leitor de tela | js `terminals.test.js` (`aria-pressed`, rótulo "nome, encerrada"); py `test_every_session_button_says_it_is_out_of_date…`, `test_the_terminal_message_is_a_status_region` | texto gerado `", desatualizada"` conferido no navegador; leitor de tela de verdade: **não** conferido |
| FR-033 textos em português | js `terminals.test.js::no text of the panel carries a path…`; py `test_the_panel_texts_are_in_the_script_and_show_no_folder_of_the_machine` | – |
| FR-034 nada de fora, completa sem internet | py `test_terminal_files.py` (CSS e módulo sem pedidos), `test_the_repository_has_no_node_project`, regras de CSP em `test_state_endpoint.py` | xterm copiado sem CDN; CSP só da `terminal.html` mais larga |
| FR-035 substitui só para ver | docs: `specs/004-tela-pastas/spec.md` (FR-026, FR-029, SC-012, assunção, história 6) e `contracts/folder-screen.md` | – |
| SC-001 3 s para a pasta, 1 s para a sessão | – | pasta: 0,21 s do clique ao terminal desenhado; troca de botão: 0,20 s, em quatro cliques |
| SC-002 mudança em 1 s, na pasta e em tela cheia | js e py como o FR-004 | atraso máximo 121 ms (aba cheia e quadro usam o mesmo `terminal.js`) |
| SC-003 igual ao tmux | py `test_real_tmux.py`; `test_terminal_stream.py` | amostra de referência conferida no DOM: negrito 700, sublinhado, invertido, 16 (`xterm-fg-1`), 256 (`208` = `rgb(255,135,0)`), 24 bits exato, acento, emoji, largos, cursor |
| SC-004 digitar, colar, clicar, rolar não chega | py `test_anything_the_browser_sends…` (texto, vazio, Ctrl+C, seta, outra abertura); js `terminal-socket.test.js` | digitar no WebSocket: 1008, sessão intacta |
| SC-005 abrir aba, título, sem token, reaproveitar | js `terminal-link.test.js`; py `test_the_token_is_stripped_from_the_address` | 3 cliques, 1 aba; `opener` solto também na aba reaproveitada |
| SC-006 desligada: tudo recusado | py `test_terminal_access.py` (HTTP e WebSocket) | – |
| SC-007 sem token, errado, outro site, outra máquina, sessão não listada | py `test_terminal_access.py`, `test_terminal_uvicorn.py`, `test_terminal_stream.py` | `curl` e WebSocket com cada caso |
| SC-008 sessão segue viva depois de fechar | py `test_closing_the_socket_ends_the_client_and_leaves_the_session`, `test_viewer.py` | `tmux ls` e `list-clients` depois de fechar |
| SC-009 projeto sem sessão: sempre a explicação | js `terminals.test.js` | pasta `vazio` |
| SC-010 marcador e token em lugar nenhum | py `test_terminal_privacy.py` | – |
| SC-011 5 terminais, estado em 2 s | py `test_the_state_of_the_folders_keeps_updating_with_five_terminals_open` | – |
| SC-012 botões = sessões, nova ou encerrada em 5 s | js `terminals.test.js` | 0,8 s e 0,2 s medidos |
| SC-013 desatualizado em 5 s, recupera em 10 s | js `terminal-socket.test.js` (atraso 1 s a 8 s, volta a 1 s) | marca em 0,2 s; religou e voltou ao vivo (com o token novo, que o servidor reiniciado gera) |
| SC-014 tudo pelo teclado, foco livre | js `main.test.js` (Enter e espaço), py `…tabIndex = -1` | só pelo teclado: **não** conferido |

### Não verificado

- Em 2026-12-26 o dono do projeto rodou o roteiro do quickstart (ver ao vivo, trocar de sessão, tela cheia, só leitura, fechar sem derrubar, sessão encerrada) com o tmux real e relatou que tudo deu certo. O navegador usado e o teste só pelo teclado não foram informados, então seguem sem registro.

- Chrome e Safari (só Firefox sem interface); a CSP da `terminal.html` e o xterm podem ter diferenças que só o console de cada um mostra.
- Leitor de tela de verdade e uso só pelo teclado de verdade (a cobertura é por teste de código e pelo texto gerado).
- Tmux 3.2 a 3.7 (só o 3.8a foi usado) e Linux.
- A rolagem do navegador com a janela menor que o terminal (FR-005, só a regra de CSS foi conferida).
- Um token que deixa de valer sem o servidor reiniciar não existe (o token só muda quando o servidor reinicia), então o "sem token novo" do SC-013 só vale para uma queda simples da conexão, coberta em teste de código.
