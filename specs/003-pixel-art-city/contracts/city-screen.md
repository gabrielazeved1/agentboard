# Contrato: a tela da cidade

O que quem abre `http://127.0.0.1:<porta>/` vê e o que a página faz. Os dados vêm do `/state`, que não mudou
([../../002-browser-state-screen/contracts/state-endpoint.md](../../002-browser-state-screen/contracts/state-endpoint.md)).
Tudo o que o [contrato da tela da feature 002](../../002-browser-state-screen/contracts/screen.md) diz sobre
consulta, tempos, aviso de conexão, textos, acessibilidade do aviso e o que a página nunca faz continua valendo.
Este contrato troca só a parte visual dos blocos.

## Estrutura

```text
┌─────────────────────────────────────────────────────────┐
│ Cidadolândia                                            │
│ [aviso, só com a conexão perdida]                       │
│                                                         │
│   ░░▓░░        ░░░░▓            (céu)                   │
│  ┌──────┐    ┌──────┐                                   │
│  │prédio│    │prédio│  ← desenho 144×144, um por       │
│  ├──────┤    ├──────┤    projeto, em cima da calçada    │
│  │ nome │    │ nome │  ← placa: nome e estado em texto  │
│  │estado│    │estado│                                   │
│  └──────┘    └──────┘                                   │
│ ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒  (horizonte)       │
└─────────────────────────────────────────────────────────┘
```

HTML de cada prédio (a ordem e os nomes de classe são parte do contrato, porque os testes e o CSS dependem
deles):

```text
<ul id="city">
  <li class="building" data-name="…" data-state="working">
    <div class="lot" aria-hidden="true">
      <div class="art art-state"></div>
      <div class="art art-stale"></div>
    </div>
    <div class="plate">
      <span class="building-name">…</span>
      <span class="building-label">…</span>
      <span class="stale-tag">desatualizado</span>
    </div>
  </li>
</ul>
```

- O título da aba e o cabeçalho continuam "Cidadolândia". O aviso (`#connection-banner`) e a mensagem
  (`#status-message`) continuam como na feature 002.
- Os prédios ficam numa grade que quebra em linhas e rola na vertical se não couberem, na ordem recebida.
  Essa ordem não muda quando o estado muda.
- O `lot` tem a calçada (`ground.png`) repetida na base e os dois desenhos empilhados sobre ela: `art-state`
  (o do estado) e `art-stale` (o de desatualizado). Os dois já estão no DOM desde a criação do prédio.
- Os desenhos aparecem em 144×144 (48×48 a 3×), com pixels nítidos (`image-rendering: pixelated`).
- A placa quebra o nome em mais de uma linha se for longo (`overflow-wrap: anywhere`) e tem altura mínima
  fixa, sem esticar nem empurrar os outros prédios.
- O fundo da página é o céu, com `skyline.png` repetido no rodapé, fixo na janela. Isso vale mesmo com um
  projeto só.

## Qual desenho aparece

Escolhido só pelo CSS, a partir de `data-state` no prédio e de `data-connection` no `body`.

| Situação | Camada visível | Arquivo |
| --- | --- | --- |
| `data-state="working"`, conexão boa | `art-state` | `img/working.png` |
| `data-state="waiting"`, conexão boa | `art-state` | `img/waiting.png` |
| `data-state="stopped"`, conexão boa | `art-state` | `img/stopped.png` |
| `data-state="no_signal"`, conexão boa | `art-state` | `img/no_signal.png` |
| `data-state="unknown"`, conexão boa | `art-state` | `img/unknown.png` |
| `data-connection="lost"`, qualquer estado | `art-stale` | `img/stale.png` |

Regras:

- A camada que não aparece usa `visibility: hidden`, nunca `display: none`, para a imagem já estar carregada
  quando a conexão cair (research.md, item 4).
- Nenhum `url()` do CSS usa `data:`, endereço externo nem `@import`.
- O JavaScript só escreve `data-state`, `data-name`, `data-connection`, classes e texto. Nunca estilo.

## O desenho de cada estado

A cor da parede segue a da feature 002 e só reforça. O que distingue os estados é a forma e o detalhe, que
precisam continuar diferentes em tons de cinza (FR-005).

| Estado | Rótulo | Silhueta | Detalhe que o identifica | Parede |
| --- | --- | --- | --- | --- |
| `working` | trabalhando | larga, telhado em dentes de serra | chaminé alta com fumaça e janelas acesas (amarelo) | azul `#1d4ed8` |
| `waiting` | esperando você | estreita e alta, a mais alta das cinco | farol no topo e placa com "!" na fachada, uma janela acesa | âmbar `#f59e0b` |
| `stopped` | parado | baixa e larga, telhado de duas águas | janelas fechadas com venezianas, porta fechada e uma lua com "z" | verde `#15803d` |
| `no_signal` | sem sinal | média, telhado reto | mastro com antena parabólica e um risco diagonal na fachada, janelas apagadas | cinza `#4b5563` |
| `unknown` | desconhecido | média, topo reto, sem janelas | um "?" grande na fachada | cinza escuro `#374151` |
| (conexão perdida) | desatualizado | a de um prédio qualquer, coberta | lona clara listrada, andaime e contorno tracejado | cinza claro `#e5e7eb` e `#d1d5db` |

O desenho exato (pixel a pixel) é a arte em `art/`, feita por mim e aprovada por você olhando (roteiro em [image-assets.md](./image-assets.md), quickstart, passos 4 e 5).
O teste exige a distinção em cinza (research.md, item 5).

## A placa

| Parte | Texto |
| --- | --- |
| `building-name` | o nome do projeto, em negrito |
| `building-label` | o rótulo do estado do servidor: `trabalhando`, `esperando você`, `parado` ou `sem sinal`. Para estado desconhecido, `desconhecido`. |
| `stale-tag` | `desatualizado`. Só aparece com a conexão perdida. |

- Fundo escuro liso `#1f2937` e texto `#ffffff` (contraste 14,7:1), igual para todos os estados. O texto tem
  pelo menos 16 px.
- Com a conexão perdida, a placa ganha contorno tracejado, além da palavra `desatualizado`, para reforçar o aviso
  sem depender do desenho.

## Textos (todos em português)

Os mesmos da feature 002: `Conectando ao servidor…`, `Sem conexão com o servidor. Tentando reconectar…`,
`desatualizado`, `Nenhum projeto cadastrado.`, `desconhecido` e os quatro rótulos de estado.

## Acessibilidade

- O desenho (`lot`) é `aria-hidden`: o leitor de tela lê só o nome e o estado da placa, na ordem do `<li>`.
- Cada prédio é um item de lista (`<li>`) de uma lista (`<ul>`), com o nome e o estado como texto, sem depender
  de imagem (FR-015).
- O aviso de conexão continua com `role="alert"`.

## O que a página nunca faz

Tudo o que a feature 002 já proibia, e mais:

- Não tem animação (`@keyframes`, `animation`, `transition`), personagem nem som (`Audio`, `<audio>`, `<video>`).
- Não carrega imagem de fora do servidor nem imagem `data:`.
- Não tem botão, campo, formulário, link nem atalho que envie algo a alguém.
- Só faz `GET /state`, além de pedir os arquivos da página e as imagens.
