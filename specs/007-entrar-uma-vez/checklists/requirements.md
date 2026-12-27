# Specification Quality Checklist: Entrar uma vez com o token

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-27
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

- As três decisões de forma (cookie HttpOnly e SameSite=Strict, 8 horas, reinício encerra tudo) foram tomadas pelo usuário antes da spec
  e aparecem só nas Assumptions e no Input. Os requisitos descrevem o comportamento ("não legível por scripts da página", "não enviado em
  pedidos de outro site"), sem nomear a tecnologia.
- A constituição foi conferida: II (ver e controlar separados e desligados, todo pedido leva uma credencial aberta com o token, Host e
  Origin, só painéis listados), III (FR-018), IV (FR-017). O princípio II fala em "token"; o acesso é um segredo aberto com o token, e as
  Assumptions pedem ao planejamento que veja se cabe um ajuste de redação (PATCH).
- Esta spec substitui pontos da 005 (histórias 2, 3 e 7, FR-008, FR-013, FR-014 e FR-015), da 006 (FR-011 e FR-020) e a regra do
  `CLAUDE.md` sobre o token só numa variável. O FR-024 lista cada um.
- Decisões tomadas por padrão, sem pergunta: o prazo não se estende com o uso; o acesso sobrevive a fechar e reabrir o navegador dentro das
  8 horas; vencer ou sair encerra os terminais abertos em até 5 segundos; há limite de tentativas erradas e de acessos abertos (os números
  ficam para o planejamento); a tela mostra até que horas o acesso vale; a tela das pastas continua sem pedir nada.
- Pontos que ficam para o planejamento: os números dos limites, como avisar as abas abertas de que o acesso acabou, e o texto do aviso novo
  na tela do servidor.

## Cobertura

Conferido em 2026-12-27. `py` = pytest em `tests/` (803 verdes), `js` = `node --test` em `tests/js/` (370 verdes). "curl" quer dizer o
servidor de verdade (Uvicorn, visualização e controle ligados) numa porta livre, com uma configuração no scratchpad e o `curl` no lugar do
navegador, seguindo o quickstart, seção 2. **Nenhuma** parte desta lista foi conferida num navegador ainda (ver "Falta conferir").

| História | O que foi conferido | Como | Resultado |
| --- | --- | --- | --- |
| 1 entrar uma vez | o token certo abre um acesso num cookie `HttpOnly`, `SameSite=strict`, `Path=/terminals`, `Max-Age=28800`, sem `Domain` nem `Secure`; o token só no corpo do `POST`; `access`, `sessions` e o WebSocket com o cookie; o token na mensagem, no endereço ou no `Authorization` não vale mais | py `test_terminal_login.py`, `test_terminal_access.py`, `test_terminal_stream.py`, `test_terminal_uvicorn.py` (Uvicorn de verdade: `Set-Cookie` pelo `urllib`, `ready` com o cookie no aperto de mão, 4401 sem ele, 4400 com a mensagem antiga) | verde |
| 1 entrar uma vez | 401 sem cookie, 401 errado, 200 `{"expires_in":28800}` com o `Set-Cookie` esperado, `access` 200, `sessions` 200 com a sessão do tmux | curl | igual ao quickstart |
| 1 entrar uma vez | a página: o token sai do endereço antes de ir ao servidor, entra uma vez, nada vai ao armazenamento nem a outra aba, a barra `Acesso até HH:MM` e `Sair`, o formulário `Entrar` com a ajuda das 8 horas | js `access.test.js`, `main.test.js`, `terminals.test.js`; py `test_web_files.py`, `test_terminal_files.py` | verde |
| 2 seguro | outra porta, `Sec-Fetch-Site` de fora, outro site e formulário: 403; `text/plain`: 415; 5 erradas em 60 s travam por 60 s com `Retry-After`, e o certo também é recusado na trava; corpo malformado não conta; 32 acessos, o 33º dá 503; nenhuma resposta repete o token ou o cookie | py `test_terminal_login.py`, com relógios falsos; 4 defeitos plantados (sem `Sec-Fetch-Site`, sem `Retry-After`, limite 33, `Origin` opcional no `POST`), todos pegos | verde |
| 2 seguro | outra porta 403, `same-site` sem `Origin` 403, login de outro site 403, `text/plain` 415, a trava com `retry-after: 60` e sem `Set-Cookie`; o token e o cookie em nenhum arquivo do projeto, em `~/.cache` nem na saída de erro | curl e `grep` | igual ao quickstart |
| 2 seguro | o marcador, o token e o valor do cookie em nenhum log, saída, arquivo alterado, resposta, quadro, `repr` do app, de `Logins` nem de `Login`, nos dois fluxos (com entrar, errar, travar e sair) | py `test_terminal_privacy.py`; plantar um log do cookie no `login` faz os dois fluxos falharem | verde |
| 3 sair | `logout` 204 com o cookie apagado (`Max-Age=0`), sem acesso também 204, de outra origem ou sem `Origin` 403; depois, `access` e `sessions` 401 e o WebSocket 4401; terminais `view`, `control` e sem modo fecham com 4410 em menos de 1 s; a tecla na fila não chega; entrar de novo fecha os terminais do acesso anterior; sair num navegador não mexe no outro | py `test_terminal_login.py`, `test_terminal_access.py`; 2 defeitos plantados (o fim fora das tarefas vigiadas, o `logout` sem encerrar as conexões), pegos | verde |
| 3 sair | `logout` 204 com o cookie apagado e `access` 401 depois | curl | igual ao quickstart |
| 3 sair | `leave` posta `left`; outra aba que sai ou entra faz a página perguntar de novo; o painel vai a `about:blank` e pede o token com o foco no campo; 4410 no socket para sem nova tentativa; a página do terminal reconecta quando outra aba entra e pede o token quando ela sai | js `access.test.js`, `terminals.test.js`, `terminal-socket.test.js`, `terminal-link.test.js` (`reactToAccess`); o teclado da 006 espera sem acesso (`terminal-keyboard.test.js`) | verde |
| 4 vencido e reiniciado | o terminal aberto fecha com 4402 ao vencer pelo relógio de subida e também só pelo da parede (a máquina dormiu); fica aberto até o último segundo; a tecla na fila não chega; depois, 401 e um acesso novo conta 28800 a partir dele; o servidor reiniciado recusa o cookie antigo (401 e 4401) | py `test_terminal_login.py`, `test_logins.py`, com relógios falsos; 2 defeitos plantados (4410 no lugar de 4402, vencimento só pelo relógio de subida), pegos | verde |
| 4 vencido e reiniciado | entrar, `access` 200, reiniciar o servidor na mesma porta: o cookie antigo dá 401, e o token novo é outro | curl | igual ao quickstart |
| 4 vencido e reiniciado | os textos de vencido e de reiniciado; 4401 depois de um terminal ao vivo diz "reiniciado", na primeira conexão não; o painel diz "reiniciado" quando a lista volta de uma queda com 401 | js `terminal-link.test.js` (`refusalReason`), `terminals.test.js` | verde |

### Falta conferir

- O quickstart, seção 3, inteiro, num navegador: Firefox, Chrome e Safari (o cookie no aperto de mão do WebSocket, o `BroadcastChannel`
  entre abas, as ferramentas do desenvolvedor mostrando o cookie `HttpOnly` e nada no armazenamento, `document.cookie` sem ele).
- Fechar e reabrir o navegador dentro das 8 horas (quickstart, seção 3, passo 4).
- `localhost` e `127.0.0.1` como endereços separados (passo 10).
- Linux.
