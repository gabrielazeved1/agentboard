# Specification Quality Checklist: Digitar no terminal (controle)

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

- A constituição foi conferida: I (cada história tem teste independente), II (FR-007 a FR-013: controle como opção própria e desligada por padrão, que não liga a visualização nem é ligada por ela, token em todo pedido, origem conferida, só sessões listadas, sem shell, nada de conteúdo em disco ou log), III (FR-012) e IV (FR-023 e FR-024: nem o que se digita nem o token vão a log).
- "tmux" e "shell" aparecem porque são o domínio do pedido. O FR-006 (sem shell, lista de argumentos) repete uma regra obrigatória da constituição, e não uma escolha de implementação. Como enviar as teclas sem mudar o tamanho da sessão (FR-021) fica para o planejamento.
- Esta spec contradiz pontos da 005 (história 4, FR-010, FR-018, FR-019, FR-020, FR-035 e SC-004) e a regra do `CLAUDE.md` que diz que a visualização é somente leitura. O FR-029 e as Assumptions registram isso, e o planejamento precisa atualizar essas regras.
- Decisões tomadas por padrão, sem pergunta: digitar só na aba do terminal (o painel da pasta segue só para ver), o terminal só recebe teclas depois de ir para o foco, só teclado e colagem (mouse fora), Tab e Esc vão à sessão e a saída do foco é outro atalho escrito na tela, as teclas vão ao painel ativo da janela ativa, controle sem visualização só avisa e não impede o servidor de iniciar, limite de colagem de pelo menos 10.000 caracteres (texto maior é recusado inteiro), teclas digitadas sem conexão nunca são enviadas depois.
- Pontos abertos que ficam para o planejamento, sem bloquear a spec: nome e forma da opção de controle, o atalho de saída do foco, o valor exato do limite de colagem e como deixar a digitação mais imediata que 1 segundo.

## Cobertura

Conferido em 2026-12-27. `py` = pytest em `tests/` (672 verdes), `js` = `node --test` em `tests/js/` (323 verdes). "tmux real" quer
dizer o servidor de verdade com **tmux 3.8a** nesta máquina (macOS), num servidor tmux isolado, com um cliente WebSocket em Python e
`curl` no lugar do navegador. **Nenhuma** parte desta lista foi conferida num navegador ainda (ver "Falta conferir").

| História | O que foi conferido | Como | Resultado |
| --- | --- | --- | --- |
| 1 digitar | texto, Enter, Ctrl+C, Ctrl+B d, bytes iguais um a um, acento e emoji, texto longo em pedaços de até 8000 bytes, ordem, sessão inexistente | py `test_keyboard.py`, `test_terminal_control.py`, `test_real_tmux.py` | verde |
| 1 digitar | `echo OI-DO-CONTROLE-$((40+2))` e Enter pelo WebSocket com o cliente `attach -r` ligado | tmux real | `OI-DO-CONTROLE-42` no fluxo em 61 ms e no `capture-pane`; tamanho 100x30 igual; nenhum eco nos quadros |
| 1 digitar | o tmux 3.8a recusa `send-keys` com "client is read-only" quando o visualizador da 005 está ligado; `send-keys -c ""` entrega | tmux real; py `test_real_tmux.py::test_typing_works_while_the_read_only_viewer_is_attached` | corrigido (`-c ""`), contrato e pesquisa atualizados |
| 2 controle e token | sem a opção, só com ela, com as duas: avisos, acesso e limite de mensagem (2048 / 131072 bytes) | py `test_main.py`, `test_terminal_access.py`, `test_terminal_uvicorn.py` (Uvicorn de verdade: 20.100 emoji chegam, 140 KB fecha 1009, sem controle 3000 bytes fecha 1009) | verde |
| 2 controle e token | `--view-terminals`, `--control-terminals` sozinha e as duas juntas | tmux real | só ver: link e nenhuma linha de controle; só controle: `O controle não tem efeito sem --view-terminals.` e acesso desligado; as duas: link e `Controle ligado: …` |
| 2 controle e token | `Origin` de fora | tmux real (`curl`) | `HTTP/1.1 403 Forbidden` |
| 2 controle e token | modo `control`, `view` e sem modo; `input` sem entrega fecha 1008 | tmux real; py `test_terminal_control.py` | `control` e `view` recebem `ready` e `control`; sem modo só `ready`; 1008 |
| 3 onde se digita | os 7 estados, os textos, a tag, o nome acessível, o contorno e o negrito do estado `typing`, a dica no quadro da pasta | js `terminal-keyboard.test.js`; py `test_terminal_files.py`, `test_web_files.py` | verde |
| 4 nada gravado | marcador digitado e colado e uma senha falsa por todos os caminhos de falha: log, stdout, stderr, disco, respostas, quadros, `repr` | py `test_terminal_privacy.py` (mutação conferida: um `logger.debug` do texto faz o teste falhar); js (o modelo não guarda texto); py `test_the_keyboard_script_keeps_nothing` | verde |
| 4 nada gravado | `MARCADOR-DIGITADO-123` digitado pelo WebSocket e `grep` no repositório | tmux real | só aparece no próprio `quickstart.md`, que traz o roteiro |
| 5 colar | limpeza de caracteres de controle, limite de 20.000 caracteres (emoji contam 1), recusa inteira com aviso, colagem fora do foco cancelada | js `terminal-keyboard.test.js`; py `test_terminal_control.py` (20.100 caracteres em pedaços; texto estranho chega igual) | verde |
| 5 colar | `echo '$(whoami)' "a;b" \| cat; Enter C-c kill-session` e Enter | tmux real | texto igual na sessão, `whoami` não rodou, a sessão continua viva |
| 6 entrar e sair | Shift+Esc (só ele) sai e leva o foco ao estado; Tab, Esc, Enter, setas e Ctrl+C vão à sessão; janela sem foco e aba escondida tiram o foco; voltar não devolve | js `terminal-keyboard.test.js`; py `test_terminal_files.py` | verde |
| 7 sem sessão e sem conexão | `ended`, `left` (só para quem abriu com `mode`), falha avisada uma vez e não reenviada, fila descartada ao fechar, conexão nova não herda, token trocado recusa | py `test_terminal_control.py`, `test_terminal_uvicorn.py`; js `terminal-socket.test.js`, `terminal-keyboard.test.js` | verde |
| 7 sem sessão e sem conexão | `cd /tmp` na sessão pelo próprio controle; `kill-session` de outra sessão | tmux real | `left` e fecha 1000; `ended` e fecha 1000 |

### Falta conferir

- **Navegador** (quickstart, histórias 1 a 7 e seção 4), com o usuário: digitar e ver em até 1 s (SC-002), Cmd+T, `vim`, Tab, F1 a F12, Alt+B,
  repetição de tecla, roda do mouse, mouse do tmux, colagem protegida, Shift+Esc tomado ou não pelo navegador, foco ao voltar à aba,
  o quadro da pasta que não envia nada, o token pedido a cada recarga, a queda e a volta do servidor.
- Chrome, Safari e Firefox; leitor de tela de verdade; uso só pelo teclado de verdade.
- Windows e Linux.
- Um tmux entre 3.2 e 3.7: se ele não aceitar `send-keys -c ""`, a entrega falha com o aviso `input_failed`, sem enviar nada em outro lugar.
