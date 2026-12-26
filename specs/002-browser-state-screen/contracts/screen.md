# Contrato: a tela

O que quem abre `http://127.0.0.1:<porta>/` vê e o que a página faz. Os dados vêm de
[state-endpoint.md](./state-endpoint.md).

## Estrutura

```text
┌─────────────────────────────────────────────────────────┐
│ Cidadolândia                                            │
├─────────────────────────────────────────────────────────┤
│ [aviso, só com a conexão perdida]                       │
│ Sem conexão com o servidor. Tentando reconectar…        │
├─────────────────────────────────────────────────────────┤
│ ┌────────────────┐  ┌────────────────┐                  │
│ │ cidadolandia   │  │ outro-projeto  │   um bloco por   │
│ │ trabalhando    │  │ parado         │   projeto        │
│ └────────────────┘  └────────────────┘                  │
└─────────────────────────────────────────────────────────┘
```

- O título da aba e o cabeçalho são "Cidadolândia".
- Os blocos ficam numa grade que quebra em linhas e rola na vertical se não couberem. Cada bloco tem tamanho
  mínimo fixo, e um nome longo quebra em mais de uma linha dentro do bloco, sem esticar nem empurrar os outros.
- Cada bloco mostra duas linhas de texto: o nome do projeto e, abaixo, o rótulo do estado.
- A ordem dos blocos é a recebida do servidor e não muda quando o estado muda.

## Textos (todos em português)

| Situação | Texto |
| --- | --- |
| Antes da primeira resposta | `Conectando ao servidor…` |
| Conexão perdida (aviso no topo) | `Sem conexão com o servidor. Tentando reconectar…` |
| Marca dentro de cada bloco com a conexão perdida | `desatualizado` |
| Nenhum projeto cadastrado | `Nenhum projeto cadastrado.` |
| Estado fora dos quatro conhecidos | `desconhecido` |
| Rótulos dos estados | os do servidor: `trabalhando`, `esperando você`, `parado`, `sem sinal` |

## Cores

Fundo e texto de cada bloco. O contraste é a razão entre as luminâncias (WCAG), calculada para estes valores.

| Estado | Fundo | Texto | Contraste |
| --- | --- | --- | --- |
| trabalhando | `#1d4ed8` (azul) | `#ffffff` | 6,7:1 |
| esperando você | `#f59e0b` (âmbar) | `#1a1a1a` | 8,1:1 |
| parado | `#15803d` (verde) | `#ffffff` | 5,0:1 |
| sem sinal | `#4b5563` (cinza escuro) | `#ffffff` | 7,6:1 |
| desconhecido | `#374151` (cinza muito escuro) | `#ffffff` | 10,3:1 |
| desatualizado (qualquer estado) | `#e5e7eb` listrado, borda tracejada | `#374151` | 8,3:1 |
| faixa do aviso de conexão | `#991b1b` (vermelho escuro) | `#ffffff` | 8,3:1 |

Regras:

- O texto do estado aparece sempre, em todos os blocos (FR-005). A cor reforça, não substitui.
- Um bloco desatualizado perde a cor do estado e fica no cinza claro listrado com borda tracejada, para não se
  confundir com o "sem sinal" (cinza escuro, liso).
- O estado e a cor são ligados por atributo (`data-state` no bloco, `data-connection` na página) e por classe de
  CSS. O JavaScript não escreve estilo direto no elemento, porque a política de segurança da página não permite
  estilo dentro do HTML.

## Acessibilidade

- O aviso de conexão tem `role="alert"`, então leitores de tela o anunciam quando aparece.
- A lista de blocos é uma lista (`<ul>`), com um item por projeto.
- O texto do bloco tem pelo menos 16 px.
- A página não usa animação.

## Comportamento

| Quando | O que a página faz |
| --- | --- |
| Abre | mostra `Conectando ao servidor…` e consulta `GET /state` na hora |
| Consulta boa | cria, atualiza ou remove só os blocos que mudaram. Tira o aviso e a marca de desatualizado. |
| Consulta falha (erro de rede, mais de 2 s, status diferente de 200, corpo fora do formato) | mostra o aviso e marca todos os blocos como desatualizados. Os blocos ficam como estavam, mas desatualizados. |
| Depois de qualquer consulta | espera 1 s e consulta de novo, sem nunca ter duas consultas ao mesmo tempo |
| A aba volta a ficar à vista | consulta na hora |
| Lista recebida vazia | mostra `Nenhum projeto cadastrado.` no lugar dos blocos |

## O que a página nunca faz

- Não tem botão, campo, formulário, link nem atalho de teclado que envie algo a alguém.
- O único pedido de rede é `GET /state`. Não envia nada ao servidor além disso.
- Não carrega nada de fora: sem CDN, sem fonte externa, sem imagem remota, sem script de terceiros.
- Não escreve no console o que recebe, não guarda nada no navegador (nem `localStorage` nem `cookie`).
- Não mostra pasta, código, comando, prompt nem segredo: só nome e estado.
- Não usa pixel art nem a cena da cidade (FR-020).
