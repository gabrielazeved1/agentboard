# Contrato: a tela dos terminais

O que quem abre `http://127.0.0.1:<porta>/` e a aba de tela cheia veem e o que as páginas fazem. Tudo da
[tela de pastas da feature 004](../../004-tela-pastas/contracts/folder-screen.md) continua valendo, **menos**: "pasta sem ação",
"nenhum `<button>`, `<input>` ou `<form>`" e "nenhum WebSocket". Os dados das pastas vêm do `/state`, como antes.

## Estrutura da página principal (`index.html`)

Entra depois de `<ul id="folders">` e antes do `<script>`. A ordem, os ids e as classes são parte do contrato.

```text
<section id="terminal-panel" aria-labelledby="terminal-title" hidden>
  <div class="panel-bar">
    <h2 id="terminal-title">Terminais de <span id="terminal-project"></span></h2>
    <button id="terminal-close" type="button">Fechar terminal</button>
  </div>
  <p id="terminal-message" role="status" hidden></p>
  <form id="token-form" hidden>
    <label for="token-input">Token do servidor</label>
    <input id="token-input" type="password" autocomplete="off" spellcheck="false" required>
    <button type="submit">Mostrar terminal</button>
    <p id="token-error" role="alert" hidden>O token não confere. Copie de novo do terminal onde o servidor foi iniciado.</p>
  </form>
  <div id="terminal-session" hidden>
    <ul id="session-buttons" aria-label="Sessões do tmux"></ul>      ← um <li><button aria-pressed> por sessão
    <p class="readonly-tag">Somente leitura: o que você digita não chega à sessão.</p>
    <button id="terminal-fullscreen" type="button">Abrir em tela cheia</button>
    <iframe id="terminal-frame" title="Terminal da sessão escolhida" src="about:blank"></iframe>
  </div>
</section>
```

Só os elementos acima podem ser `<button>`, `<input>`, `<form>` e `<iframe>` na página (a lista fixa vai para os testes). Nada é `<textarea>`,
`<select>` nem `<a>`. Nenhum `style=` e nenhum `<script>` sem `src`.

### Comportamento

- **Pasta**: continua `<li class="folder" tabindex="0">`. Clique, Enter ou Espaço abrem o quadro daquele projeto (o foco fica na pasta) e,
  se já havia outro aberto, o trocam. As pastas continuam sem mudar de lugar (FR-013 da 004).
- **Ao abrir** (nesta ordem): `GET /terminals/status`. Desligada → `#terminal-message` com o texto de "desligada". Ligada, sem token → `#token-form`.
  Com token → `GET /terminals/sessions`. Um `401` (token que deixou de valer) volta ao formulário.
- **Token**: lido do `#token=` do endereço da própria página principal ao carregar (o link que o servidor mostra) ou do `#token-input`
  (aceita o token puro ou o link inteiro). Fica numa variável do `terminals.js`. O endereço é limpo com `history.replaceState`.
- **Sessões**: um `<button>` por sessão, com o nome dela e `aria-pressed`. O `iframe` carrega
  `terminal.html#project=…&session=…&token=…&embed=1` da primeira sessão. Escolher outra troca o fragmento do `iframe`.
  A consulta repete a cada segundo (`startWatcher`) enquanto o quadro estiver aberto.
- **Sem sessão ou tmux sem condição**: `#terminal-session` fica oculto e `#terminal-message` mostra o texto do caso (abaixo).
- **Sessão que sumiu**: o botão dela ganha a marca "encerrada" e continua ali até eu escolher outra. O `iframe` já mostra o
  último conteúdo e o estado "encerrada".
- **Tela cheia**: `#terminal-fullscreen` e o clique no terminal chamam a mesma função (`openFullscreen`).
- **Fechar** (`#terminal-close`): oculta o quadro, para a consulta, põe o `iframe` em `about:blank` (a conexão fecha e o
  conteúdo some da tela) e devolve o foco à pasta. As sessões seguem rodando.
- O aviso "Sem conexão com o servidor. Tentando reconectar…" da 004 continua o mesmo. Com a conexão perdida, o quadro também
  fica marcado como desatualizado (`[data-connection="lost"] #terminal-panel`).

## A página do terminal (`terminal.html`)

Serve a tela cheia e o `iframe` do quadro. É a única página com xterm e a única com a CSP de [terminal-api.md](./terminal-api.md).

```text
<body>
  <p id="connection-banner" role="alert" hidden>Sem conexão com o servidor. Tentando reconectar…</p>
  <header id="terminal-bar">
    <span id="terminal-name"></span>
    <span class="readonly-tag">Somente leitura</span>
    <span id="terminal-state" role="status">Conectando…</span>
  </header>
  <p id="terminal-message" role="status" hidden></p>
  <form id="token-form" hidden> … igual ao da página principal … </form>
  <div id="terminal" role="region" aria-label="Terminal, somente leitura"></div>
  <script type="module" src="terminal.js"></script>
</body>
```

- `<link>` para `screen.css`, `xterm.css` e `terminal.css`. Nenhum `style=`, nenhum `<script>` sem `src`.
- **Modo** `embed=1` (no `iframe`): sem `#terminal-bar` nem o aviso (o quadro da página principal já os mostra), com rolagem. Clicar em
  `#terminal` chama `window.open(…)` da seção abaixo. **Modo tela cheia** (sem `embed`): o terminal ocupa a página toda, com a barra no
  alto, e o clique não faz nada.
- **Título**: `document.title = "<projeto> · <sessão> — Cidadolândia"`.
- **Estados** (`#terminal-state` e `data-state` no `body`): `Conectando…`, `Ao vivo`, `Desatualizado`, `Encerrada`. O desatualizado e o
  encerrado têm aparência própria que não se confunde com ao vivo nem com a cor de nenhum estado de projeto (mesma regra da 004: nenhuma cor
  de estado, e borda tracejada).
- **O terminal**: `new Terminal({ cols, rows, scrollback: 0, disableStdin: true, cursorBlink: false, cursorStyle: "block", cursorInactiveStyle: "block", convertEol: false })`, com `cols` e `rows` do `ready`.
  Quadros binários vão a `term.write(new Uint8Array(…))`. `resize` faz `term.reset()` e `term.resize(cols, rows)`. Depois de abrir, o `textarea` de entrada
  do xterm recebe `tabIndex = -1`. O terminal nunca ganha foco, e nenhum `onData`, `onBinary` nem `onKey` é registrado.
- **Sem token** (aberta pelo endereço, ou recarregada): `#token-form`. Com o token certo, conecta.

## O fragmento e a aba reaproveitada

```text
terminal.html#project=<projeto>&session=<sessão>&token=<token>[&embed=1]
```

Valores com `encodeURIComponent`. Quem abre monta a URL com `buildLink`. Quem recebe lê com `parseLink`. Regras:

1. Ao carregar, a página lê o fragmento e, **na hora**, reescreve o endereço sem `token` (`history.replaceState`), por exemplo
   `terminal.html#project=api&session=api-dev`. O token passa a ser uma variável do módulo.
2. `hashchange` repete o passo 1. Se o projeto e a sessão forem os mesmos e a página já está `live`, não faz nada. Se estava
   `stale`, `ended` ou pedindo o token, usa o token novo e reconecta.
3. Recarregar a aba (já sem `token` no endereço) abre o formulário do token.
4. **Nome da aba**: `windowName(projeto, sessão)` = `cidadolandia:` + `encodeURIComponent(projeto)` + `/` + `encodeURIComponent(sessão)`.
   `openFullscreen` faz `const win = window.open(url, nome)` (sem `noopener`, porque o nome só acha abas do mesmo grupo de navegação), e depois
   `win.focus()`. A segunda chamada com o mesmo nome navega a aba que já existe, só no fragmento, e não abre outra.
5. `win === null` (o navegador bloqueou) → `#terminal-message`: "O navegador bloqueou a abertura da aba. Permita pop-ups para este endereço e clique de novo."
6. Nome de projeto ou de sessão com espaço, acento, `#`, `&`, `=` ou `%` passa pelos dois sentidos sem mudar (teste de ida e volta).

## Textos (todos em português)

| Onde | Texto |
| --- | --- |
| desligada | `A visualização de terminais está desligada. Para ligar, reinicie o servidor com --view-terminals.` |
| pede o token | rótulo `Token do servidor`, botão `Mostrar terminal`, ajuda `Copie o link que o servidor mostra no terminal onde ele foi iniciado, ou só o token.` |
| token errado | `O token não confere. Copie de novo do terminal onde o servidor foi iniciado.` |
| sem sessão (e tmux ausente ou sem servidor) | `Este projeto não tem sessão do tmux. Para abrir uma, abra um terminal na pasta do projeto e rode: tmux new-session -s nome-da-sessão` |
| tmux antigo | `A visualização precisa do tmux 3.2 ou mais novo.` |
| sessão não encontrada | `Sessão não encontrada. Ela pode ter acabado ou mudado de projeto.` |
| falha ao abrir | `Não foi possível abrir o terminal. Tentando de novo…` |
| pop-up bloqueado | `O navegador bloqueou a abertura da aba. Permita pop-ups para este endereço e clique de novo.` |
| só leitura | `Somente leitura: o que você digita não chega à sessão.` (quadro) e `Somente leitura` (barra) |
| estados | `Conectando…`, `Ao vivo`, `Desatualizado`, `Encerrada` |

Nenhum texto mostra o caminho da pasta do projeto, e o comando de exemplo usa só `nome-da-sessão`.

## O que as páginas nunca fazem

- Enviar algo à sessão: o `terminal-socket.js` tem **um** `send`, o da primeira mensagem (`open`), e nenhuma função exportada o expõe.
- Registrar `onData`, `onBinary` ou `onKey` no xterm, nem `addEventListener` de `keydown`, `keypress`, `paste`, `wheel` ou `mousedown`
  no terminal, nem `contenteditable`.
- Guardar o token ou o conteúdo em `localStorage`, `sessionStorage`, cookie, `indexedDB` ou `history.state`.
- Pedir algo fora do computador. O WebSocket vai para o mesmo endereço e a mesma porta da página.
- Mostrar o terminal antes de o token ser aceito, ou continuar mostrando como "ao vivo" algo que perdeu a conexão.
- Mover as pastas de lugar ao abrir ou fechar o quadro.
