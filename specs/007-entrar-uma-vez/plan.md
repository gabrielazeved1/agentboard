# Implementation Plan: Entrar uma vez com o token

**Branch**: `feature/entrar-uma-vez` (spec em `specs/007-entrar-uma-vez`) | **Date**: 2026-12-27 | **Spec**: [spec.md](./spec.md)

## Summary

Hoje cada página guarda o token numa variável e o manda em todo pedido de terminal. Por isso recarregar, ou abrir uma aba pelo endereço,
pede o token de novo. Com a 007, o token serve **só para entrar**, e o navegador fica com um **acesso** por 8 horas.

- **Entrar**: `POST /terminals/login` com o token (do formulário ou do link `/#token=…`, que sai da barra na hora). O servidor abre um acesso
  e devolve um cookie `agentboard_access` com `HttpOnly`, `SameSite=Strict`, `Path=/terminals` e `Max-Age=28800`. O script da página não o lê,
  e ele só vai aos pedidos de terminal.
- **Uma credencial só por pedido**: `GET /terminals/sessions` e o WebSocket passam a exigir o acesso. O token deixa de ser aceito por pedido:
  a primeira mensagem do WebSocket perde o campo `token`, e `Authorization: Bearer` deixa de valer (research.md, item 1).
- **No servidor, só memória**: um módulo novo, `logins.py`, guarda cada acesso pela impressão SHA-256 do cookie, nunca pelo valor. Tem
  limite de 32 acessos e trava de 60 s depois de 5 tokens errados em 60 s. Reiniciar o servidor zera tudo.
- **8 horas, nunca mais**: o acesso vence quando qualquer dos dois relógios marca 8 horas. No macOS, o `monotonic` para enquanto a máquina dorme,
  e o relógio de parede pode ser atrasado (research.md, item 6).
- **Fim visível**: cada WebSocket fica ligado ao seu acesso e é conferido a cada segundo. Ao vencer, fecha com **4402**. Sair, ou entrar de novo
  no mesmo navegador, fecha na hora com **4410**. Sem acesso (inclusive depois de reiniciar), **4401**. A página diz o motivo e mostra a tela de
  entrar.
- **Na página**: um módulo novo, `access.js`, entra, sai, sabe até que horas vale e avisa as outras abas por `BroadcastChannel` (sem segredo
  nenhum). `terminals.js` e `terminal.js` perdem a variável do token. A aba de tela cheia abre sem token no endereço. Uma barra
  `Acesso até HH:MM · Sair` aparece na tela das pastas e na aba do terminal.
- **Origem**: o cookie não separa portas, então a conferência de `Origin` continua sendo a defesa principal. Ela é obrigatória no WebSocket e
  nos `POST`. Nos `GET`, entra também `Sec-Fetch-Site`, que separa outra porta da mesma máquina (research.md, itens 2 e 3).
- **Sem dependência nova.**

## Technical Context

**Language/Version**: Python 3.12 no servidor. JavaScript de navegador (módulos ES), HTML e CSS na tela. Comentários só em minúsculas.

**Primary Dependencies**: as de hoje (FastAPI/Starlette, Uvicorn, `websockets`, xterm.js copiado). **Nenhuma nova**: `Response.set_cookie`,
`hashlib`, `secrets` e o `BroadcastChannel` do navegador.

**Storage**: nenhum em disco. Os acessos vivem na memória do servidor (só a impressão). O navegador guarda o cookie, que o próprio navegador
gerencia e que o script não lê.

**Testing**: `pytest` com o `TestClient` (os ajudantes mandam o cookie no WebSocket de forma explícita, research.md, item 9) e relógios falsos
para os prazos. O Uvicorn de verdade, em `test_terminal_uvicorn.py`, confere o cookie no aperto de mão como o navegador o manda. `node --test`
para a página. O navegador fica para a conferência manual do quickstart.

**Target Platform**: macOS e Linux, navegadores atuais (o `Sec-Fetch-Site` existe no Chrome 76+, Firefox 90+ e Safari 16.4+. Sem ele, a defesa
do `Origin` e a falta de CORS continuam valendo).

**Project Type**: página servida pelo próprio servidor local (web-service de um usuário só).

**Performance Goals**: entrar e ver o terminal em até 3 s (SC-002). Terminais param em até 5 s depois de sair ou vencer (SC-004). A conferência
do prazo roda a cada 1 s.

**Constraints**: o servidor continua só em 127.0.0.1. Nada de token, cookie ou impressão em log ou disco. `default-src 'self'` continua (o `fetch`
para `/terminals/*` é da mesma origem). O prazo de 8 horas é fixo, sem opção para mudar.

**Scale/Scope**: uma pessoa, alguns navegadores. No máximo 32 acessos abertos.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Resultado | Por quê |
| --- | --- | --- |
| I. Toda feature tem teste | Passa | Cada história tem teste: registro e prazos com relógios falsos (`test_logins.py`), rotas, cookie, origem e fechamento das conexões (`test_terminal_login.py`), cookie no WebSocket com o Uvicorn de verdade, marcador de privacidade e `access.test.js`. Os testes existentes que mudam estão em [test-changes.md](./test-changes.md). |
| II. Ver é opcional e controlar é opt-in | Passa, **com ajuste de redação proposto** | Ver e controlar continuam separados e desligados. Todo pedido de terminal leva uma credencial (o acesso, aberto só com o token) e é recusado sem ela. `Host` e `Origin` continuam conferidos (agora também nos `POST` novos), e o servidor só age em sessões que listou. O texto diz "DEVE levar um token". O acesso é um segredo de 256 bits aberto com o token. Proposta de PATCH 2.0.2 em research.md, item 10, que **precisa da sua revisão**. |
| III. Servidor só local | Passa | Nada muda: 127.0.0.1. A origem continua sendo só a própria porta. |
| IV. Sem código nem segredos em log | Passa | Token, cookie e impressão nunca vão a log. Tentativas erradas são contadas, não registradas. Teste de marcador com os três. |
| V. Nada é mesclado sem revisão | Passa | Nada é mesclado pelo plano. |

**Re-avaliação depois do desenho (Phase 1)**: continua passando. Pontos que merecem o seu olho estão na Complexity Tracking: a redação do
princípio II, o cookie que não separa portas, e os testes existentes que mudam.

## Project Structure

### Documentation (this feature)

```text
specs/007-entrar-uma-vez/
├── plan.md              # este arquivo
├── research.md          # decisões e alternativas, com o que foi medido (relógios do macOS, TestClient e cookie)
├── data-model.md        # token, acesso, registro, mensagem de abertura, estados na página
├── quickstart.md        # testes, conferência com curl e roteiro no navegador
├── test-changes.md      # os testes existentes que mudam, e o equivalente de cada um
├── contracts/
│   ├── access-api.md    # cookie, rotas login/logout/access, sessions e WebSocket, códigos 4401/4402/4410, ordem das conferências
│   └── access-screen.md # barra de acesso, tela de entrar, textos, Sair, aviso entre abas, tela cheia
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks (não é criado aqui)
```

### Source Code (repository root)

```text
src/agentboard/
├── logins.py          # novo: registro de acessos em memória (impressão, prazos com dois relógios, limites, trava, conexões)
├── terminal_api.py    # muda: rotas login/logout/access, sessions e WebSocket pelo cookie, abertura sem token, 4402/4410, conferência do prazo
├── terminals.py       # sem mudança de forma: accepts_token continua (agora só o login usa)
├── api.py             # muda pouco: cria o registro e o passa às rotas de terminal
├── __main__.py        # muda: texto da linha do controle
└── web/
    ├── access.js          # novo: entrar, sair, prazo, token do endereço, BroadcastChannel
    ├── terminals.js       # muda: sem variável de token, pergunta ao access.js, quadro sem token no endereço
    ├── terminal.js        # muda: sem variável de token, tela de entrar por motivo, barra de acesso
    ├── terminal-socket.js # muda: abertura sem token, 4401/4402/4410 com motivo
    ├── terminal-link.js   # muda: buildLink e openFullscreen sem token
    ├── main.js            # muda: liga a barra de acesso da tela das pastas
    ├── index.html         # muda: #access no header, botão "Entrar", ajuda com as 8 horas
    ├── terminal.html      # muda: #access na barra, botão "Entrar", ajuda com as 8 horas
    └── screen.css, terminal.css  # muda: estilo da barra de acesso
CLAUDE.md                     # muda: a regra do token
.specify/memory/constitution.md  # PATCH proposto (só com a sua aprovação)
specs/005-terminal-ao-vivo/, specs/006-digitar-no-terminal/  # muda só um aviso do que a 007 substitui

tests/
├── test_logins.py           # novo
├── test_terminal_login.py   # novo
├── js/access.test.js        # novo
└── (os da lista de test-changes.md)
```

**Structure Decision**: um módulo novo de cada lado, no padrão de um módulo por assunto que o projeto já usa: `logins.py` (o estado dos acessos,
sem nada de HTTP) e `access.js` (tudo o que a página faz com o acesso). As rotas ficam em `terminal_api.py`, junto das outras `/terminals/*`,
porque compartilham as conferências de origem e a resposta `no-store`.

## Complexity Tracking

| Violação ou custo | Por que é preciso | Alternativa mais simples e por que não serve |
| --- | --- | --- |
| Redação do princípio II ("DEVE levar um token") | O pedido passa a levar o acesso, que é aberto com o token. A regra (credencial em todo pedido) continua, mas o texto ficaria ambíguo. | Manter o token em todo pedido: a página teria de guardá-lo, que é o que você não quer. Proposta: PATCH 2.0.2 em research.md, item 10. **Precisa da sua aprovação** (Governance). |
| O cookie não separa portas (`SameSite` também não) | É como o navegador funciona. Uma página em outra porta de `127.0.0.1` faz o navegador mandar o cookie. | Cookie `Secure` com prefixo `__Host-`: o Safari recusa em `http://`. A defesa fica no `Origin` (obrigatório no WebSocket e nos `POST`) e no `Sec-Fetch-Site` (nos `GET`), e um teste prova a recusa de outra porta. |
| Trava global de tentativas | O FR-006 pede. Todo pedido vem de 127.0.0.1, então não há por quem separar. | Trava por endereço não separa nada aqui. Uma página de outro site não consegue disparar a trava (o `Origin` barra o `login`). Um programa local consegue, mas ele já teria o tmux. |
| Testes existentes que mudam (muitos pelo ajudante, alguns no sentido) | Eles mandam o token em cada pedido, e isso deixa de ser aceito por decisão sua. | Aceitar o token também por pedido evitaria mexer neles, mas deixa um caminho que nenhuma página usa (research.md, item 1). A lista, com o equivalente igual ou mais estrito de cada um, está em test-changes.md e **precisa da sua aprovação** antes de eu tocar em qualquer teste. |
| Um `BroadcastChannel` entre abas | O caso de borda das duas abas com a tela de entrar e o "cada aba passa a pedir o token" do FR-010 ficam imediatos. | Sem ele, cada aba só descobre na próxima ação (401 ou 4401/4410). Continua sendo o plano B. O canal só carrega "entered" e "left". |
