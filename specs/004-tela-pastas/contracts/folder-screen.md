# Contrato: a tela de pastas

O que quem abre `http://127.0.0.1:<porta>/` vê e o que a página faz. Os dados vêm do `/state`, que não mudou
([../../002-browser-state-screen/contracts/state-endpoint.md](../../002-browser-state-screen/contracts/state-endpoint.md)).
Tudo o que o [contrato da tela da feature 002](../../002-browser-state-screen/contracts/screen.md) diz sobre
consulta, tempos, aviso de conexão, textos e o que a página nunca faz continua valendo. Este contrato
**substitui** o da [cidade da feature 003](../../003-pixel-art-city/contracts/city-screen.md).

## Estrutura

```text
┌───────────────────────────────────────────────────────────────┐
│ Cidadolândia                                                  │
│ ▶ trabalhando 3   ! esperando você 1   ■ parado 7   ⊘ sem sinal 1 │  ← #counts
│ [aviso, só com a conexão perdida]                             │
│                                                               │
│  ╭─────╮            ╭─────╮            ╭─────╮                │
│  ╭──────────────╮   ╔══════════════╗   ╭──────────────╮       │  ← corpo na cor do projeto
│  │ ┌──────────┐ │   ║ ┌──────────┐ ║   │ ┌──────────┐ │       │
│  │ │ api      │ │   ║ │ site     │ ║   │ │ docs     │ │       │  ← folha branca com
│  │ │[▶ trabal]│ │   ║ │[! esperan]║  │ │[■ parado]│ │       │    o nome e o selo
│  │ └──────────┘ │   ║ └──────────┘ ║   │ └──────────┘ │       │
│  ╰──────────────╯   ╚══════════════╝   ╰──────────────╯       │
└───────────────────────────────────────────────────────────────┘
```

HTML da página (a ordem, os ids e os nomes de classe são parte do contrato, porque os testes e o CSS dependem
deles):

```text
<body>
  <svg class="sprite" width="0" height="0" aria-hidden="true" focusable="false">
    <symbol id="icon-working" viewBox="0 0 16 16">…</symbol>
    <symbol id="icon-waiting" …> <symbol id="icon-stopped" …> <symbol id="icon-no_signal" …> <symbol id="icon-unknown" …>
  </svg>
  <header>
    <h1>Cidadolândia</h1>
    <ul id="counts" aria-label="Projetos por estado" hidden>
      <li class="count" data-state="working">
        <svg class="icon" aria-hidden="true" focusable="false"><use href="#icon-working"/></svg>
        <span class="count-label">trabalhando</span><span class="count-number">0</span>
      </li>
      … waiting ("esperando você"), stopped ("parado"), no_signal ("sem sinal")
      … unknown ("desconhecido"), com o atributo hidden enquanto for zero
    </ul>
  </header>
  <p id="connection-banner" role="alert" hidden>Sem conexão com o servidor. Tentando reconectar…</p>
  <p id="status-message">Conectando ao servidor…</p>
  <ul id="folders"></ul>
  <template id="folder-template">
    <li class="folder" tabindex="0">
      <span class="sheet">
        <span class="folder-name"></span>
        <span class="badge">
          <svg class="icon" aria-hidden="true" focusable="false"><use href="#icon-unknown"/></svg>
          <span class="badge-label"></span>
        </span>
        <span class="stale-tag">desatualizado</span>
      </span>
    </li>
  </template>
  <script type="module" src="main.js"></script>
</body>
```

Cada pasta montada pelo `main.js`, a partir do `<template>`, leva estes atributos:
`data-name`, `data-state` (um dos cinco valores), `data-color` (de `0` a `11`) e, no `<use>` do selo,
`href="#icon-<estado>"`.

- O título da aba e o cabeçalho continuam "Cidadolândia". O aviso (`#connection-banner`) e a mensagem
  (`#status-message`) continuam como na feature 002.
- As pastas ficam numa grade que quebra em linhas (`#folders`), na ordem recebida, e rola na vertical se não
  couber. Essa ordem não muda quando o estado muda.
- A pasta tem tamanho mínimo fixo, uma aba no canto de cima à esquerda e o corpo na cor do projeto, com uma
  folha branca (`.sheet`) por dentro, onde ficam o nome, o selo e a marca de desatualizado. Um nome longo
  quebra em mais de uma linha dentro da folha (`overflow-wrap: anywhere`), sem esticar nem empurrar as outras.
- Com 12 projetos, numa janela de 1280×720, as 12 pastas aparecem inteiras, sem rolagem.
- Sem projetos, ou antes da primeira resposta, a faixa de contagem fica escondida e `#status-message` explica.

## A cor da pasta

- O corpo da pasta usa a cor da paleta indicada por `data-color`: `--folder` definido em
  `[data-color="0"]` a `[data-color="11"]`. As 12 cores e os limites estão em [../research.md](../research.md), itens 2 e 3.
- A cor pinta só o corpo e a aba da pasta. O nome fica em texto `#111827` sobre a folha `#ffffff`, com contraste
  de pelo menos 7:1 (hoje, mais de 17), então a legibilidade não depende da cor do projeto.
- Cada uma das 12 cores tem contraste de pelo menos 3:1 com o fundo da página (`#f3f4f6`), e quaisquer duas
  se distinguem (distância de pelo menos 12).
- A cor **não** muda com o estado, com a conexão nem com o foco. Ela só diz qual é o projeto.
- Qual cor cada projeto usa vem do mapa guardado no navegador (ver abaixo).

## O selo de estado

| `data-state` | Texto do selo | Ícone (silhueta) |
| --- | --- | --- |
| `working` | trabalhando | triângulo de "tocar" |
| `waiting` | esperando você | balão com exclamação |
| `stopped` | parado | duas barras verticais (pausa) |
| `no_signal` | sem sinal | círculo com risco diagonal |
| `unknown` | desconhecido | interrogação |

- O selo é uma etiqueta de borda e texto `#111827` sobre a folha branca, igual em todas as pastas, qualquer que
  seja a cor delas. O ícone usa `currentColor`.
- Os cinco ícones só usam círculo, retângulo, linha e polígono de `M`, `L`, `H`, `V` e `Z` absolutos, sem curvas
  e sem texto, para o teste poder desenhá-los em grade e conferir que as silhuetas se diferenciam.
- O texto vem do servidor (`label`). Para `unknown`, vem da própria página. O ícone é `aria-hidden`, e o leitor
  de tela lê o nome e o texto do selo, na ordem do `<li>`.
- Os cinco ícones têm silhuetas diferentes e se distinguem em tons de cinza (FR-008, FR-009).

## O destaque de quem espera

- A pasta com `data-state="waiting"` ganha borda de 4 px (as demais têm 1 px) e o selo invertido, de fundo
  `#111827` e texto `#ffffff`, também com contraste de pelo menos 7:1.
- Não depende da cor do projeto, não tem animação nem `transition`, e não muda a posição da pasta.
- Some sozinho quando o `data-state` deixa de ser `waiting`.

## O foco do teclado

- Cada pasta tem `tabindex="0"`, e a ordem do Tab é a da lista. Ativar a pasta (Enter, espaço ou clique) não faz
  nada com a visualização desligada (FR-026). Com ela ligada, abre o quadro dos terminais, como descreve
  [contracts/terminal-screen.md](../../005-terminal-ao-vivo/contracts/terminal-screen.md).
- `.folder:focus-visible` desenha um anel de 3 px em `#2563eb`, 4 px fora da pasta (`outline-offset`), que não se
  confunde com a borda do destaque, que fica colada na pasta.
- O `main.js` só altera a pasta no lugar. Ele nunca a recria nem a move quando o estado muda, então o foco fica
  onde está (FR-023).

## O mapa de cores guardado

- Fica no `localStorage`, na chave `cidadolandia.cores`, como JSON `{ "nome": índice }`, com o índice de `0` a `11`.
  Não guarda nada além disso.
- É lido ao abrir a tela e de novo sempre que o conjunto de nomes muda, e é gravado só quando mudou. Só tem os
  nomes da lista atual.
- Se o navegador não deixar ler ou gravar, ou se o valor for inválido, a tela segue igual, com as cores
  calculadas só pelo nome, e não mostra erro.
- O servidor não recebe nem guarda o mapa. Nenhum pedido novo existe por causa dele.
- Só o `main.js` abre o `localStorage` (`window.localStorage`, dentro de `try`) e o entrega ao `colors.js`, que só
  chama `getItem` e `setItem` na chave acima, cada um dentro de `try`. Se o navegador devolver `null` no lugar do
  armazenamento, a tela segue só com as cores do nome.

## A faixa de contagem (`#counts`)

- Um item por estado, sempre na mesma ordem: trabalhando, esperando você, parado, sem sinal e, só se for maior
  que zero, desconhecido. Cada item tem o ícone, o texto do estado e o número.
- Os números vêm de `countByState` e se atualizam junto com as pastas, na mesma resposta do servidor. A soma
  deles é o total de projetos.
- Os textos dos itens são os mesmos de `display.LABELS` do servidor (um teste confere).
- Com a conexão perdida, a faixa ganha o contorno tracejado de "desatualizado", como as pastas.
- O atributo `hidden` vale mais que o `display` de `#counts` e `.count`: o CSS tem `[hidden] { display: none
  !important; }`, com teste. Sem isso a faixa aparecia antes da primeira resposta e o item "desconhecido" aparecia
  com `0`.

## Conexão perdida

Com `body[data-connection="lost"]`:

- o aviso `#connection-banner` aparece e fica à vista sem rolar (como na 002);
- cada pasta e a faixa de contagem ficam com contorno tracejado, e a palavra `desatualizado` (`.stale-tag`)
  aparece em cada pasta. Nenhum estado usa contorno tracejado;
- as pastas ficam como estavam, sem sumir nem mudar de cor;
- o anel de foco continua à vista (`body[data-connection="lost"] .folder:focus-visible`), porque o contorno
  tracejado das pastas usa a mesma propriedade `outline` e, sem essa regra, o esconderia.

## O que muda em relação à cidade (003)

| Sai | Entra |
| --- | --- |
| `#city`, `.building`, `.lot`, `.art`, `.plate`, `.building-name`, `.building-label` | `#folders`, `.folder`, `.folder-name`, `.badge`, `.badge-label` |
| 8 PNG em `web/img/`, céu, calçada e horizonte | nenhum arquivo de imagem. O CSS não usa `url()` |
| `image-rendering: pixelated` | desenho vetorial, nítido em qualquer tamanho |
| o estado pelo prédio inteiro | o estado só pelo selo, e a cor pelo projeto |

## O que a página nunca faz

Tudo o que a feature 002 já proibia, e mais:

- Não tem animação (`@keyframes`, `animation`, `transition`), personagem, cenário nem som.
- Não carrega nada de fora do servidor e não usa imagem `data:`. Não tem arquivo de imagem em `web/`.
- Não guarda nada no navegador além do mapa de cores (sem `sessionStorage`, cookie nem `indexedDB`).
- Não tem botão, campo, formulário, link nem atalho que envie algo a alguém, e não mostra terminal. A feature 005 acrescenta o quadro dos terminais, só de leitura e só com a visualização ligada: veja
  [contracts/terminal-screen.md](../../005-terminal-ao-vivo/contracts/terminal-screen.md) para os elementos que ela permite.
- Só faz `GET /state`, além de pedir os arquivos da página.
- O JavaScript só escreve atributos, classes e texto, nunca estilo, `innerHTML` nem `createElementNS`.
  A exceção é o `setItem` do mapa de cores.
