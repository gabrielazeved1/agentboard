# Implementation Plan: Digitar no terminal (controle)

**Branch**: a definir (spec em `specs/006-digitar-no-terminal`) | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

## Summary

Com `--view-terminals --control-terminals`, a aba do terminal (a tela cheia da feature 005) passa a mandar o que eu digito
à sessão, direto do terminal da página, sem caixa de comandos. O painel da pasta continua só para ver.

- **Como as teclas chegam à sessão**: o xterm.js da página já traduz cada tecla nos bytes que um terminal mandaria
  (`onData`). O navegador os manda ao servidor pelo mesmo WebSocket da visualização, e o servidor os entrega com
  `tmux send-keys -t =<sessão>: -l -- <texto>`, por lista de argumentos. O `-l` entrega o texto como está: nada é lido
  como nome de tecla nem como comando do tmux. Foi conferido com o tmux 3.8a de verdade (research.md, item 1): setas, Esc, Tab,
  Ctrl+C, acentos, emoji, aspas e `$(…)` chegam intactos, Ctrl+B não vira o prefixo do tmux e o tamanho da sessão não muda.
- **A visualização não muda**: o cliente `tmux attach -r -f ignore-size` e o `viewer.py` continuam sem escrita alguma.
  O envio de teclas é um caminho à parte, num módulo novo (`keyboard.py`), que é o único com a palavra `send-keys`.
- **Mesma conexão, mesmo token**: a primeira mensagem do WebSocket ganha o campo opcional `mode` (`view` ou `control`).
  Sem ele (cliente antigo), tudo é como na 005. Com o controle ligado, o servidor aceita mensagens `input` só de uma conexão
  aberta com `mode: "control"`. Qualquer outra coisa fecha a conexão com 1008, como hoje.
- **Opção própria**: `--control-terminals`, desligada por padrão. Sem `--view-terminals` ela não tem efeito, e a tela do servidor avisa.
  Com as duas, a tela do servidor mostra o link com o token e um aviso de que quem tiver o token pode digitar.
- **A página decide o que vai**: um módulo novo, `terminal-keyboard.js`, é o único que ouve o teclado e a colagem. Ele só envia com o
  terminal em foco, a conexão ao vivo e o controle ligado. Descarta relatórios de mouse e de foco, bloqueia a rolagem
  (o xterm a transformaria em setas), limita e limpa a colagem, e nunca guarda tecla para enviar depois.
- **Onde estou digitando**: a barra da aba mostra projeto e sessão, e um texto de estado (digitando, sem foco, só para ver, sem conexão,
  encerrada, fora do projeto), com destaque que não depende de cor. Shift+Esc tira o foco do terminal, porque Tab e Esc vão à sessão.
- **Sem dependência nova.** `websockets`, xterm.js e tmux já estão no projeto.

## Technical Context

**Language/Version**: Python 3.12 no servidor. JavaScript de navegador (módulos ES), HTML e CSS na tela. Comentários só em minúsculas, como no resto do código.

**Primary Dependencies**: as da 005 (FastAPI, Uvicorn, `websockets`, xterm.js 6.0.0 copiado). **Nenhuma nova.**

**Storage**: nenhum. O que se digita passa pela memória do servidor só até o `send-keys` terminar. Nada vai a disco, a log nem ao
armazenamento do navegador.

**Testing**: `pytest` com o tmux falso (que ganha o verbo `send-keys`), `node --test` para a página, e o tmux de verdade onde ele existe
(`tests/test_real_tmux.py` já pula sozinho sem tmux). A conferência com navegador é manual, no quickstart.

**Target Platform**: macOS e Linux, tmux 3.2 ou mais novo (`send-keys -l` existe antes disso), navegador atual. Os atalhos assumem macOS
(Cmd copia e cola). Windows e Linux ficam para conferir à mão.

**Project Type**: página servida pelo próprio servidor local (web-service de um usuário só).

**Performance Goals**: o que digito aparece em até 1 s (herda a atualização da 005; na prática dezenas de milissegundos). Estado das pastas
em até 2 s com digitação em andamento. Colagem de 20.000 caracteres inteira, na ordem.

**Constraints**: nenhum comando por shell. O tmux só aceita ~16 KiB por comando (`command too long`), então o servidor entrega em pedaços de
até 8.000 bytes. Sem CDN. `default-src 'self'` em todas as respostas, exceto em `/terminal.html` (como na 005). O servidor continua só em 127.0.0.1.

**Scale/Scope**: uma pessoa, até 5 abas abertas. Cada conexão com controle tem uma fila de até 200.000 caracteres e uma tarefa que entrega em ordem.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Resultado | Por quê |
| --- | --- | --- |
| I. Toda feature tem teste | Passa | Cada história tem teste automatizado (servidor com tmux falso, página com `node --test`, e o tmux de verdade para o que só ele responde). Os testes existentes que mudam estão em [test-changes.md](./test-changes.md). |
| II. Ver é opcional e controlar é opt-in | Passa | `--control-terminals` é opção própria, vem desligada, não liga a visualização e não é ligada por ela. Sem `--view-terminals` ela não tem efeito. Todo pedido leva token (a conexão abre com ele e é recusada sem ele), `Host` e `Origin` são conferidos, e o servidor só age em sessões que ele acabou de listar como do projeto. O tmux é chamado com lista de argumentos e o texto e as teclas vão como argumento (`-l -- <texto>`), nunca montados numa linha de comando. Nada de terminal nem do que se digita vai a disco ou log (teste de marcador). |
| III. Servidor só local | Passa | Nada muda: 127.0.0.1, `Origin` só da própria porta. |
| IV. Sem código nem segredos em log | Passa, com cuidado | `keyboard.py` registra só "falhou, código N", nunca o texto, o `stderr` do tmux nem o argumento. O que se digita pode ser código ou senha, e um teste de marcador confere `caplog`, `capsys`, arquivos e respostas. |
| V. Nada é mesclado sem revisão | Passa | Nada é mesclado pelo plano. |

**Re-avaliação depois do desenho (Phase 1)**: continua passando. Pontos que merecem o seu olho, todos na Complexity Tracking:
o texto digitado aparece como argumento do processo `tmux` por alguns milissegundos (visível em `ps` a outros usuários da mesma máquina, e a
constituição manda o texto ir como argumento), e a feature substitui regras de somente leitura da 005 e do `CLAUDE.md`.

## Project Structure

### Documentation (this feature)

```text
specs/006-digitar-no-terminal/
├── plan.md              # este arquivo
├── research.md          # decisões e alternativas, com o que foi medido no tmux 3.8a
├── data-model.md        # entidades, estados e mensagens
├── quickstart.md        # como rodar os testes e conferir à mão com tmux e navegador
├── test-changes.md      # os testes existentes que mudam, e o equivalente de cada um
├── contracts/
│   ├── control-api.md       # linha de comando, WebSocket (mode, control, input), códigos, o que o servidor pede ao tmux
│   └── control-screen.md    # a aba: barra, estados, teclado, colagem, foco, textos
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks (não é criado aqui)
```

### Source Code (repository root)

```text
src/cidadolandia/
├── __main__.py        # muda: --control-terminals, aviso na tela do servidor, ws_max_size maior só com controle
├── terminals.py       # muda: TerminalAccess ganha `control` (só vale com `enabled`)
├── terminal_api.py    # muda: campo `mode`, quadro `control`, leitura das mensagens `input`, quadro `left`, entrega das teclas
├── keyboard.py        # novo: valida a mensagem, divide em pedaços, entrega em ordem com `send-keys`. único com "send-keys"
├── tmux.py            # sem mudança (a lista de verbos que o teste confere continua valendo)
├── viewer.py          # sem mudança (continua sem escrever no PTY)
└── web/
    ├── terminal-keyboard.js # novo: o único que ouve teclado e colagem. foco, filtros, limite, estado do teclado
    ├── terminal-socket.js   # muda: `mode` na abertura, quadros `control`, `left` e `input_failed`, `sendInput`
    ├── terminal.js          # muda: liga o teclado só na aba de tela cheia, texto de estado, `disableStdin` conforme o controle
    ├── terminal.html        # muda: `#keyboard-state` e a dica do quadro
    ├── terminal.css         # muda: destaque de "digitando" que não depende de cor
    └── (index.html, main.js, terminals.js, terminal-link.js)  # sem mudança: o painel da pasta continua só para ver
CLAUDE.md                  # muda: regras do projeto sobre ver e controlar
specs/005-terminal-ao-vivo/ # muda só o texto que esta feature substitui (história 4, FR-010, 018, 019, 020, 035, SC-004)
specs/004-tela-pastas/      # muda só um aviso de que a 006 relaxa a regra, onde a 005 já a relaxava

tests/
├── fake_tmux.py                   # muda: aprende `send-keys` (confere os argumentos, anota o que chegou, falha sob comando)
├── conftest.py                    # muda: `typed()` no cenário e a fixture com controle ligado
├── test_keyboard.py               # novo: validação, pedaços de UTF-8, ordem, fila, conferência da sessão, falhas
├── test_terminal_control.py       # novo: WebSocket com controle (recusas, entrega, 1008, `left`, privacidade da entrada)
├── test_real_tmux.py              # muda só acrescentando testes: o envio com o tmux de verdade
├── test_web_files.py              # muda: 3 testes e 1 lista (ver test-changes.md). test_privacy.py ganha 1 caminho
├── test_main.py, test_terminal_access.py, test_terminal_privacy.py, test_terminal_files.py  # só acrescentam testes
└── js/
    ├── terminal-keyboard.test.js  # novo
    └── terminal-socket.test.js    # muda: `mode`, `control`, `sendInput`
```

**Structure Decision**: o servidor ganha **um** módulo (`keyboard.py`) e a página ganha **um** (`terminal-keyboard.js`), no padrão de
um módulo por assunto que o projeto já usa. Pôr o `send-keys` num módulo próprio mantém a lista de verbos do `tmux.py` e o "nenhuma função
escreve no PTY" do `viewer.py` verdadeiros como estão, e deixa fácil de provar que só um arquivo envia algo a uma sessão. A página
faz o mesmo: o único arquivo que ouve o teclado é o `terminal-keyboard.js`, e os outros continuam proibidos de ouvi-lo.

## Complexity Tracking

| Violação ou custo | Por que é preciso | Alternativa mais simples e por que não serve |
| --- | --- | --- |
| O texto digitado vai como argumento do `tmux` (visível em `ps` por alguns ms) | A constituição (II) manda o texto e as teclas irem como argumentos, nunca em linha de comando. `send-keys -l` é o jeito que entrega o texto como está. | `tmux load-buffer -` (lê do stdin) e `paste-buffer`: esconde o texto do `ps`, mas cria um buffer nomeado no servidor do tmux (visível em `show-buffer`), são dois comandos por envio e a colagem muda quebras de linha. Troca um vazamento por outro e dobra as chamadas. O risco só existe com outro usuário na mesma máquina, e o projeto é de um usuário só. Fica registrado em research.md, item 2. |
| Escrever na sessão por um cliente que não é o da visualização | Ver precisa ser `attach -r`. Digitar por um cliente sem `-r` deixaria o tmux ler Ctrl+B como prefixo (`Ctrl+B :` abre a linha de comandos do tmux, `Ctrl+B d` solta o cliente). | Tirar o `-r` do cliente de ver e escrever no PTY dele: uma tecla viraria comando do tmux, contra o FR-006, e o `viewer.py` passaria a ter escrita. |
| Quadro `left` além de `ended` (sessão fora do projeto) | O FR-016 pede estados diferentes para "encerrada" e "fora do projeto", e o servidor hoje trata as duas como `ended`. | Mostrar as duas como "encerrada": o texto estaria errado quando a sessão só mudou de pasta. Só quem abre com `mode` recebe `left`. Cliente sem `mode` continua recebendo `ended`. |
| Testes existentes que mudam (3, todos em `tests/test_web_files.py`, e 2 listas que ganham um item) | Eles protegem a regra "nada digitado chega à sessão", que esta feature relaxa por decisão sua, só na aba e só com o controle ligado. | Manter como estão faria a feature falhar. Em cada um, o teste novo é igual ou mais estrito sobre o que continua proibido. A lista está em test-changes.md e **precisa da sua aprovação** antes de eu tocar em qualquer um, porque o seu CLAUDE.md global proíbe enfraquecer teste. |
| `ws_max_size` maior com o controle ligado (de 2 KiB para 128 KiB) | Uma colagem de 20.000 caracteres precisa caber numa mensagem. | Deixar 2 KiB: a colagem não caberia. O limite maior só vale com `--control-terminals`. Sem ele, o teste de 2048 continua verdadeiro. |
