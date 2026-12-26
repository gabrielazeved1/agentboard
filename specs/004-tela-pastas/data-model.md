# Data Model: Tela de pastas

Esta feature não muda o servidor e só guarda, no navegador, o mapa de cores (`ColorMap`). O `/state`, o `Tracker` e o `ProjectSnapshot` são os da
feature 002 (ver [../002-browser-state-screen/data-model.md](../002-browser-state-screen/data-model.md)). O que
existe aqui é o que a página mostra para cada projeto e o que ela calcula a partir dos nomes.

## Folder (na página)

O que a página mostra para cada projeto. Vive só no DOM da aba, identificado pelo `name`. Substitui o
`Building` da feature 003.

| Campo | Origem | Regra |
| --- | --- | --- |
| `name` | `ProjectSnapshot.name` | texto da pasta, inserido como texto puro (nunca como HTML) |
| `state` | `ProjectSnapshot.state` | decide o ícone do selo e o destaque. Se não for um dos quatro valores, a pasta usa `unknown`. |
| `label` | `ProjectSnapshot.label` | texto do selo. Para `unknown`, a página usa "desconhecido". |
| `color` | `assignColors` | índice de 0 a 11 na paleta, escrito em `data-color`. Não depende do estado. Vem do mapa guardado no navegador (ver `ColorMap`). |
| `waiting` | `state` | verdadeiro quando `state` é `waiting`. Liga o destaque. Não muda a posição. |
| `stale` | `Connection` | verdadeiro com a conexão perdida. Vale para a tela inteira, por um atributo no `body`. |

Regras:

- Uma pasta por `name`, na ordem recebida, que não muda quando o estado muda (FR-013).
- Só a pasta cujo `state` ou `label` mudou é alterada no DOM (FR-016). A cor só é recalculada quando o
  conjunto de nomes muda, e só se escreve o atributo das pastas cujo índice mudou.
- O nome e o texto do estado ficam sempre na pasta (FR-002, FR-007), e o ícone é enfeite para o leitor de tela.
- O foco do teclado fica no elemento da pasta e não sai dele quando o estado muda (FR-023).

A regra de planejar as mudanças (`planUpdate` em `state.js`) é a mesma da feature 002 e não muda.

## ColorSlot (calculado)

Índice de 0 a 11, que escolhe uma das 12 cores da paleta do CSS.

| Campo | Regra |
| --- | --- |
| `hash(name)` | FNV-1a de 32 bits sobre os caracteres do nome, sem sinal |
| `preferred` | `hash(name) % 12` |
| `slot` | resultado de `assignColors`, descrito abaixo |

## ColorMap (guardado no navegador)

O mapa `nome → slot`. Vive no `localStorage`, na chave `cidadolandia.cores`, como JSON `{ "nome": índice }`.
O servidor nunca o vê.

| Regra | Detalhe |
| --- | --- |
| Conteúdo | só nomes da lista atual e um inteiro de 0 a 11 para cada um. Nada mais (FR-032) |
| Leitura | `loadSavedColors(storage)` devolve um `Map`. Se `storage` for `null`, lançar ao ler, ou o valor for ausente, JSON inválido ou não objeto, devolve o mapa vazio. Entrada com nome que não é texto ou índice que não é inteiro de 0 a 11 é descartada. Nunca lança |
| Gravação | `saveColors(storage, map)` grava o JSON e devolve `true`. Se der erro (cheio, bloqueado), devolve `false` em vez de lançar, e o `main.js` segue com o mapa só na memória da aba. É tratamento, não engolir erro: o resultado volta para quem chamou, e o comentário no código diz por que a tela não mostra nada |
| Quando | lê ao abrir e quando o conjunto de nomes muda. Grava só quando o resultado mudou |
| Limpeza | a cada gravação o mapa só tem os nomes da lista atual: projeto removido libera a cor |

## assignColors(names, saved)

Função pura, em `state.js`. Recebe os nomes sem repetição e o mapa guardado (`Map`, possivelmente vazio) e
devolve o mapa novo, com todos os nomes:

1. quem está em `saved` mantém a cor, e quem saiu da lista é descartado;
2. com 12 nomes ou menos, se duas pastas guardadas têm a mesma cor, só a de menor `(hash, nome)` a mantém, e a
   outra passa a ser nova;
3. os novos, em ordem crescente de `(hash, nome)`, começam em `preferred` e avançam de 1 em 1, com volta ao
   começo, até uma cor que ninguém usa;
4. se as 12 estão em uso, o novo fica com `preferred`, mesmo repetida.

Garantias, que os testes de `node` provam:

- quem já tem cor não muda quando outro nome entra ou sai;
- sem mapa guardado, o resultado não depende da ordem dos nomes que chegam, e o mesmo conjunto dá sempre o
  mesmo resultado;
- com até 12 nomes, os slots são todos diferentes (a menos que o passo 2 não se aplique, o que só acontece
  com mais de 12);
- com mais de 12 nomes, a cor pode repetir, e quem já tinha cor não muda;
- o mapa devolvido só tem os nomes recebidos, e todo valor é um inteiro de 0 a 11;
- nomes como `__proto__`, vazio ou com acento funcionam.

## StateCount (calculado)

`countByState(projects)` devolve `{ working, waiting, stopped, no_signal, unknown }`, cada um um inteiro de zero
para cima.

Regras:

- Todo projeto cai em exatamente um dos cinco, e a soma dos cinco é igual a `projects.length` (FR-014).
- Um estado que a página não conhece conta em `unknown`, e é a pasta que mostra "desconhecido".
- Nada é guardado: a conta é refeita a cada resposta do servidor.

## Connection

Igual à da feature 003: `connecting`, `connected` ou `lost`. Com `lost`, o `body` ganha `data-connection="lost"`,
o aviso aparece e pastas e contagem ficam marcadas como desatualizadas.

## Palette

As 12 cores, no CSS, em `[data-color="0"]` a `[data-color="11"]`, cada uma com `--folder: <cor>`. A ordem é a
da lista em [research.md](./research.md), item 3. Mudar a ordem ou uma cor muda a cor de projetos já
existentes, então isso exige a mesma revisão de uma mudança de comportamento.

## Sprite

Cinco `<symbol>` dentro de um `<svg>` escondido do `index.html`, um por estado, com ids `icon-working`,
`icon-waiting`, `icon-stopped`, `icon-no_signal` e `icon-unknown`. Não são arquivos: ficam no próprio HTML.
