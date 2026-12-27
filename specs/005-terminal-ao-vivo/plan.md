# Implementation Plan: Terminal ao vivo (somente leitura)

**Branch**: a definir (spec em `specs/005-terminal-ao-vivo`) | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

## Summary

Com `--view-terminals`, o servidor gera um token a cada partida e o mostra num link (`http://127.0.0.1:<porta>/#token=…`)
na tela do terminal onde ele roda. Clicar numa pasta abre, na própria página, um quadro com um botão por sessão
do tmux do projeto e o terminal de uma delas. Clicar no terminal abre uma aba em tela cheia.

- **Sessões**: `tmux list-sessions -F` traz nome, tamanho da janela e `pane_current_path`. Uma sessão é do projeto
  de pasta mais específica que contém essa pasta (subpastas incluídas).
- **Terminal**: o xterm.js 6.0.0 fica copiado em `src/cidadolandia/web`, sem CDN, com o tamanho exato da janela
  da sessão (nada de ajuste à janela do navegador). Um WebSocket entrega a saída de um PTY em que roda
  `tmux attach-session -r -f ignore-size`. O PTY tem o tamanho da janela da sessão, então o desenho é o mesmo.
- **Só leitura em três camadas**: o tmux a recusa (`-r`), o servidor nunca escreve no PTY e fecha o
  WebSocket a qualquer mensagem do navegador depois da primeira, e o código da página nem tem como enviar
  (um único `send`, o da primeira mensagem).
- **Proteção**: o token vai no cabeçalho `Authorization` nos pedidos HTTP e na primeira mensagem do WebSocket.
  O servidor confere `Host` e `Origin`, e só age em sessões que ele mesmo listou.
- **Uma página só para o xterm**: `terminal.html` hospeda o xterm. A página principal a mostra num `<iframe>`
  e a aba de tela cheia a abre direto. Assim a CSP mais frouxa que o xterm exige (ele injeta `<style>`) vale só
  para essa página, e as outras ficam com `default-src 'self'`.
- **Aba reaproveitada**: a aba de tela cheia tem nome fixo por projeto e sessão, e `window.open` com o mesmo
  nome navega a aba que já existe. Projeto, sessão e token vão no fragmento (`#`). A página tira o token do
  endereço (`history.replaceState`) e o guarda só em memória.
- **Dependência nova**: `websockets` (o Uvicorn não aceita WebSocket sem uma biblioteca). A justificativa está
  em [research.md](./research.md), item 1, e **precisa da sua aprovação** antes de entrar no `pyproject.toml`.

## Technical Context

**Language/Version**: Python 3.12 no servidor. JavaScript de navegador (módulos ES), HTML e CSS na tela.

**Primary Dependencies**: FastAPI e Uvicorn (já existem). **Nova**: `websockets>=13.0` (produção). xterm.js 6.0.0 copiado
para o repositório (MIT, sem gerenciador de pacotes, sem build). Nenhuma dependência de teste nova.

**Storage**: nenhum. O token vive na memória do processo e na memória das páginas. Conteúdo de terminal passa
pelo servidor sem ser guardado. O `localStorage` continua só com o mapa de cores da feature 004.

**Testing**: `pytest` (com um tmux falso, ver abaixo) e `node --test`. O tmux de verdade só entra na verificação manual
do quickstart, porque não está instalado nesta máquina de desenvolvimento.

**Target Platform**: macOS e Linux, com tmux 3.2 ou mais novo, no mesmo computador do servidor. Navegador atual e comum.

**Project Type**: página servida pelo próprio servidor local (web-service de um usuário só).

**Performance Goals**: mudança na sessão na tela em até 1 s. Terminal à vista em até 3 s depois do clique. Botões
acompanham as sessões em até 5 s. O estado das pastas continua em até 2 s com até 5 terminais abertos.

**Constraints**: nenhum comando por shell. Sem CDN. `default-src 'self'` em todas as respostas, exceto em
`/terminal.html`. Conteúdo de terminal e token fora de disco, de log e do armazenamento do navegador.
O servidor continua só em 127.0.0.1.

**Scale/Scope**: até 5 terminais abertos ao mesmo tempo (cada um é um cliente tmux e um PTY). Janelas de até 300×100 células.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Resultado | Por quê |
| --- | --- | --- |
| I. Toda feature tem teste | Passa | Cada história tem teste automatizado com tmux falso, e a lista dos testes que mudam está em [test-changes.md](./test-changes.md). Só o desenho exato do xterm com um tmux real vai pelo quickstart, e o servidor, o protocolo e a página têm teste. |
| II. Ver é opcional e controlar é opt-in | Passa | `--view-terminals` vem desligado e não liga controle algum (a feature não cria opção de controle). Todo pedido leva token (HTTP no cabeçalho, WebSocket na primeira mensagem). `Host` e `Origin` são conferidos. O servidor só age em sessões que ele listou (nome conferido contra a lista, alvo `=nome` exato). O tmux é chamado com lista de argumentos. Nada de terminal vai a disco ou log (teste de marcador). |
| III. Servidor só local | Passa | O servidor continua em 127.0.0.1. O `Origin` aceito é só `http://127.0.0.1:<porta>` e `http://localhost:<porta>`. |
| IV. Sem código nem segredos em log | Passa, com cuidado | O token só vai ao terminal do servidor, dentro da tela que ele redesenha, e nunca ao `logging`. Um teste confere o `caplog` e a saída. O log do Uvicorn continua em `warning`, sem log de acesso, então o fragmento nunca aparece (ele nem chega ao servidor). |
| V. Nada é mesclado sem revisão | Passa | Nada é mesclado pelo plano. |

**Re-avaliação depois do desenho (Phase 1)**: continua passando. Dois pontos mudam regras de specs anteriores e estão
na Complexity Tracking: a CSP da `terminal.html` e os testes que proibiam `<button>`, `<input>` e `WebSocket`.

## Project Structure

### Documentation (this feature)

```text
specs/005-terminal-ao-vivo/
├── plan.md              # este arquivo
├── research.md          # decisões e alternativas
├── data-model.md        # entidades, estados e mensagens
├── quickstart.md        # como rodar os testes e verificar com um tmux de verdade
├── test-changes.md      # os testes que mudam, e o equivalente de cada um
├── contracts/
│   ├── terminal-api.md      # HTTP, WebSocket, tmux e códigos de fechamento
│   └── terminal-screen.md   # o quadro na página, a página terminal.html e o fragmento
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks (não é criado aqui)
```

### Source Code (repository root)

```text
src/cidadolandia/
├── __main__.py        # muda: --view-terminals, token, aviso do tmux e o link na tela do terminal
├── api.py             # muda: aceita `terminals`, CSP por caminho, registra as rotas do terminal
├── display.py         # muda: `render` e `run_display` aceitam um aviso fixo (o link com o token)
├── projects.py        # muda: extrai `deepest_containing`, usado por `find_project` e pelas sessões
├── tmux.py            # novo: chama o tmux (lista de argumentos), versão, sessões, linhas de status
├── terminals.py       # novo: ligado/desligado, token, origem aceita, sessões de cada projeto
├── terminal_api.py    # novo: GET /terminals/status, GET /terminals/sessions, WS /terminals/ws
├── viewer.py          # novo: PTY + `tmux attach -r`, saída em pedaços, tamanho, encerramento
└── web/
    ├── index.html         # muda: quadro do terminal da pasta, formulário do token e o iframe
    ├── main.js            # muda: ativar a pasta, abrir e fechar o quadro
    ├── terminals.js       # novo: token, botões de sessão, consulta das sessões, estados
    ├── terminal-link.js   # novo: monta e lê o fragmento, nome da aba, tira o token do endereço
    ├── terminal.html      # novo: a página do xterm (tela cheia e iframe)
    ├── terminal.js        # novo: liga a página ao xterm e ao WebSocket
    ├── terminal-socket.js # novo: o WebSocket, a primeira mensagem, reconexão e estados (o único `send`)
    ├── watcher.js         # muda: `parse` por parâmetro, para a consulta das sessões reaproveitar o laço
    ├── screen.css         # muda: quadro, botões, aviso, indicação de só leitura
    ├── terminal.css       # novo: a página do terminal
    ├── xterm.mjs          # copiado do @xterm/xterm 6.0.0, sem alteração
    ├── xterm.css          # copiado do @xterm/xterm 6.0.0, sem alteração
    └── xterm.LICENSE      # a licença MIT do xterm.js
THIRD_PARTY.md             # novo: origem, versão, licença e sha256 dos arquivos copiados
pyproject.toml             # muda: "websockets>=13.0" (depende da sua aprovação)
cidadolandia.example.toml  # sem mudança: a opção é de linha de comando, e não de arquivo
CLAUDE.md                  # muda: Stack (WebSocket, xterm copiado) e as regras do projeto sobre ver terminais
specs/004-tela-pastas/     # muda só o texto que esta feature substitui (FR-026, FR-029, SC-012 e a assunção de pasta sem ação)

tests/
├── fake_tmux.py                 # novo: o tmux falso (um script que o servidor chama como o de verdade)
├── conftest.py                  # muda: fixtures do tmux falso e do `terminals`
├── test_tmux.py                 # novo
├── test_terminal_sessions.py    # novo
├── test_terminal_access.py      # novo
├── test_terminal_stream.py      # novo
├── test_terminal_privacy.py     # novo
├── test_terminal_uvicorn.py     # novo: o Uvicorn de verdade com a biblioteca `websockets`
├── test_terminal_files.py       # novo: a página, a CSP, o único `send`, os arquivos copiados
├── test_projects.py, test_display.py, test_main.py, test_web_files.py,
│   test_state_endpoint.py, test_privacy.py, test_package_data.py   # mudam, ver test-changes.md
└── js/
    ├── terminal-link.test.js    # novo
    ├── terminal-socket.test.js  # novo
    ├── terminals.test.js        # novo
    └── watcher.test.js, main.test.js                                # mudam um pouco
```

**Structure Decision**: o servidor ganha quatro módulos pequenos, um por assunto (chamar o tmux, saber quem pode ver o quê,
as rotas, o PTY), no padrão de um módulo por assunto que o projeto já usa. A tela ganha módulos de navegador
sem build, no mesmo padrão de `colors.js`, `state.js` e `watcher.js`: a lógica pura recebe o navegador por parâmetro e
é testada com `node --test`. Todos os arquivos ficam planos em `web/`, porque `test_web_has_no_image_file` proíbe
subpastas e o `package-data` cobre só `web/*`.

## Complexity Tracking

| Violação ou custo | Por que é preciso | Alternativa mais simples e por que não serve |
| --- | --- | --- |
| Dependência nova `websockets` | O Uvicorn recusa o WebSocket sem uma biblioteca de protocolo (research.md, item 1). | `uvicorn[standard]` traz mais cinco pacotes sem uso. Servir o terminal por consultas repetidas (polling) ou SSE não atende ao "ao vivo em 1 s" com cores e cursor sem custo alto, e foge do que você pediu. |
| xterm.js copiado (345 KB) | Reproduzir cores, estilos, cursor, caracteres largos e telas cheias de programas é um emulador de terminal inteiro. | Escrever um interpretador de sequências de escape próprio seria mais código, mais risco e pior fidelidade. |
| `terminal.html` com `style-src 'unsafe-inline'` | O xterm 6.0.0 cria elementos `<style>` com texto (cores do tema, tamanho da célula). Sem isso ficam sem cor. Não há opção de nonce nele (research.md, item 4). | Afrouxar a CSP de todas as páginas. Em vez disso, só a `terminal.html` ganha a regra, e a página principal a mostra num `<iframe>`. `script-src` continua `'self'`. |
| Testes que proíbem `<button>`, `<input>` e `WebSocket` mudam | Eles protegiam a regra "a tela não tem controle nem terminal", que esta feature substitui por decisão sua. | Manter como estão faria a feature falhar. Em cada um, o teste novo é mais estrito sobre o que importa (só uma lista fixa de controles de navegação, só um `send`). A lista está em test-changes.md e **precisa da sua aprovação**, porque seu CLAUDE.md global proíbe enfraquecer teste. |
