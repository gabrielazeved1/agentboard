# Contrato: a aba do terminal com controle

O que a página `terminal.html` mostra e faz com o controle. Parte do [contrato da 005](../../005-terminal-ao-vivo/contracts/terminal-screen.md);
o que não está aqui não muda. **O painel da pasta (`index.html`) não muda**: continua só para ver, com o texto
`Somente leitura: o que você digita não chega à sessão.`

## Quando o teclado vale

Só na página aberta em tela cheia (`data-mode="full"`). No quadro (`data-mode="embed"`) o módulo do teclado nem é ligado e o terminal
continua com `disableStdin: true`. A página abre o WebSocket com `mode: "control"` na tela cheia e `mode: "view"` no quadro.

## A barra da aba (`#terminal-bar`)

De cima para baixo, num lugar fixo (a barra não rola, só o terminal rola):

| Elemento | Conteúdo |
| --- | --- |
| `#terminal-name` | `projeto · sessão`, como hoje. Quebra de linha em nome longo, e o nome inteiro fica no texto |
| `.readonly-tag` | `Somente leitura`. **Escondido** (`hidden`) quando o controle está ligado |
| `#terminal-state` | o estado da conexão, como hoje (`Ao vivo`, `Desatualizado`, `Encerrada`…) |
| `#keyboard-state` (novo, `role="status"`, `tabindex="-1"`) | o texto do estado do teclado, abaixo |

O título da aba continua `projeto · sessão — Cidadolândia`.

No quadro (`data-mode="embed"`) o `#keyboard-state` fica **escondido**, como o nome e a tag. Só o estado da conexão e a dica `#embed-hint` aparecem.

Todo texto de estado leva o projeto e a sessão, para que o leitor de tela os anuncie a cada mudança.

## Estados e textos (todos em português)

`#keyboard-state` mostra um destes, e o `body` ganha `data-keyboard="<estado>"`:

| Estado | Texto | Destaque |
| --- | --- | --- |
| `typing` | `Digitando em {projeto} · {sessão}. Para sair do terminal, aperte Shift+Esc.` | contorno **contínuo** de 4 px na área do terminal e o texto em negrito. Só neste estado |
| `unfocused` | `O teclado não está indo ao terminal. Clique no terminal para digitar em {projeto} · {sessão}.` | nenhum |
| `view-only` | `{projeto} · {sessão}: só para ver, o controle está desligado. Para digitar, reinicie o servidor com --view-terminals --control-terminals.` | nenhum. A `.readonly-tag` fica visível |
| `offline` | `{projeto} · {sessão}: sem conexão com o servidor, nada que você digitar será enviado.` | o tracejado de "desatualizado" da 005 |
| `ended` | `{projeto} · {sessão}: sessão encerrada, nada que você digitar será enviado.` | o contorno duplo de "encerrada" da 005 |
| `left` | `{projeto} · {sessão}: a sessão saiu da pasta do projeto, nada que você digitar será enviado.` | o contorno duplo, como `ended` |
| `waiting` | `{projeto} · {sessão}: aguardando a conexão, nada será enviado.` | nenhum |

Nenhum estado depende só de cor: cada um tem texto próprio, e o destaque de `typing` é espessura e traço. Nenhuma animação.

Avisos soltos (`#terminal-message`, `role="status"`, somem no próximo envio):

| Quando | Texto |
| --- | --- |
| colagem acima do limite | `Texto grande demais para colar (mais de 20.000 caracteres). Nada foi enviado.` |
| `input_failed` | `Não foi possível enviar o que você digitou à sessão. Nada foi reenviado.` |

No quadro (embed), com o controle ligado, aparece em `#embed-hint`: `O controle está ligado: clique no terminal para abrir em tela cheia e digitar.`

## O teclado

Tudo em `terminal-keyboard.js`. Nenhum outro arquivo ouve teclas, colagem ou roda.

- **Foco**: o `textarea` do xterm. Clicar no terminal, ou chegar nele com Tab (o `textarea` só é parada de Tab quando o controle está ligado), o coloca em foco. A aba **não** pede foco ao abrir.
- **Sair**: Shift+Esc (constante `EXIT_KEY`). Tira o foco e leva o foco a `#keyboard-state`. A tecla não chega à sessão. Clicar fora do terminal também tira o foco.
- **Tab, Esc e as demais teclas** vão à sessão enquanto o estado é `typing`. O foco não sai do terminal por elas.
- **Janela sem foco ou aba oculta**: o foco do terminal é tirado. Ao voltar, o estado é `unfocused`.
- **Roda do mouse**: `attachCustomWheelEventHandler(() => false)`. A rolagem nativa da página continua.
- **Mouse e foco da janela**: o que o xterm gerar em `onData` e for, por inteiro, relatório de mouse ou de foco é descartado. `onBinary` não é assinado.
- **Colagem**: o evento `paste` é tratado aqui (`preventDefault`). Mais de 20.000 caracteres: aviso e nada enviado. Senão remove os caracteres de controle
  (exceto `\t`, `\n`, `\r`) e chama `terminal.paste(texto)`.
- **Atalhos do navegador e do sistema** (Cmd, Ctrl+W, Ctrl+Tab…) não são tratados e não vão à sessão. Ctrl+C é sempre `\x03`.
- **Nada guardado**: se o estado não é `typing`, a tecla é perdida, e não há fila na página.

## Acessibilidade

- `#keyboard-state` é `role="status"`: a troca de estado é anunciada com projeto e sessão.
- O contêiner do terminal (`#terminal`, `role="region"`) tem `aria-label` com o projeto e a sessão e, com o controle ligado, a dica de como sair. O conteúdo do terminal não é lido a cada tecla.
- O foco visível dos controles da barra e do campo do token é o da 005. O teclado nunca fica preso: Shift+Esc sai, e está escrito na tela quando se digita.

## O que a página nunca faz

- Ouvir teclado, colagem ou roda fora de `terminal-keyboard.js`.
- Guardar o que se digita (variável além da chamada, `localStorage`, cookie, endereço, `console`).
- Enviar `input` sem `typing`, ou antes do quadro `control` com `enabled: true`.
- Mostrar o que foi digitado em mensagem de erro ou aviso.
- Mandar ao servidor teclas do painel da pasta.
