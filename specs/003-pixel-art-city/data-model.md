# Data Model: Cidade em pixel art

Esta feature não guarda nada novo e não muda o servidor. O `/state`, o `Tracker` e o `ProjectSnapshot` são os
da feature 002 (ver [../002-browser-state-screen/data-model.md](../002-browser-state-screen/data-model.md)).
O que existe aqui é o que a página mostra para cada projeto, os arquivos de desenho e o registro das licenças.

## Building (na página)

O que a página mostra para cada projeto. Vive só no DOM da aba, identificado pelo `name`. Substitui o `Block`
da feature 002.

| Campo | Origem | Regra |
| --- | --- | --- |
| `name` | `ProjectSnapshot.name` | texto da placa, inserido como texto puro (nunca como HTML) |
| `state` | `ProjectSnapshot.state` | decide o desenho. Se não for um dos quatro valores, o prédio usa `unknown`. |
| `label` | `ProjectSnapshot.label` | texto do estado na placa. Para `unknown`, a página usa "desconhecido". |
| `stale` | `Connection` | verdadeiro quando a conexão está perdida. O desenho do estado é trocado pelo de desatualizado. |

Regras:

- Um prédio por `name`, na ordem recebida, que não muda quando o estado muda (FR-014).
- Só o prédio cujo `state` (ou `label`) mudou é alterado no DOM (FR-008). A marca `stale` é a exceção: vale para
  a tela inteira e muda de uma vez, por um atributo no `body`.
- Cada prédio tem sempre as duas camadas de desenho no DOM, a do estado e a de desatualizado, e o CSS mostra
  uma e esconde a outra (research.md, item 4).
- O nome e o estado em texto ficam sempre na placa, com ou sem desenho (FR-003, FR-016).

A regra de planejar as mudanças (`planUpdate` em `state.js`) é a mesma da feature 002 e não muda.

## Sprite (arquivos de desenho)

Cada desenho é um arquivo de `src/cidadolandia/web/img/`. Formato e regras em
[contracts/image-assets.md](./contracts/image-assets.md).

| Chave | Arquivo | Quando aparece |
| --- | --- | --- |
| `working` | `working.png` | prédio com `state = working` e conexão boa |
| `waiting` | `waiting.png` | prédio com `state = waiting` e conexão boa |
| `stopped` | `stopped.png` | prédio com `state = stopped` e conexão boa |
| `no_signal` | `no_signal.png` | prédio com `state = no_signal` e conexão boa |
| `unknown` | `unknown.png` | prédio com estado fora dos quatro e conexão boa |
| `stale` | `stale.png` | todo prédio, com a conexão perdida |
| (cenário) | `ground.png` | calçada na base de cada lote, sempre |
| (cenário) | `skyline.png` | horizonte no rodapé da página, sempre |

Regras:

- A chave de um prédio é o valor de `state`. Não existe mapa em JavaScript: o CSS liga `data-state` ao arquivo.
- Todo desenho de prédio tem 48×48 e aparece a 144×144 (3×). A calçada (48×16) e o horizonte (96×32) repetem na horizontal.
- Os seis desenhos de prédio precisam diferir entre si em tons de cinza (research.md, item 5).

## ImageRecord (registro de licenças)

Uma entrada por arquivo de `web/img/`, em `images-licenses.toml` na raiz do repositório.

| Campo | Regra |
| --- | --- |
| `file` | nome do arquivo dentro de `web/img/`. Único. Tem de existir. |
| `author` | quem fez o desenho. Não vazio. |
| `source` | de onde veio (para arte própria, uma frase que diga isso; para arte de terceiros, o endereço de onde foi baixada). Não vazio. |
| `license` | identificador SPDX. Só `MIT` ou `CC0-1.0` passam no teste. |
| `notes` | observação livre, como "feito com apoio do Claude". Pode ficar vazio. |

Regras:

- Todo arquivo de `web/img/` tem um registro, e todo registro aponta para um arquivo que existe (FR-021).
- A licença precisa permitir publicar e redistribuir o repositório (FR-022).
- O registro não é servido pelo servidor, porque fica fora de `web/`.

## Connection (na página)

Igual à da feature 002: `connecting`, `connected` ou `lost`, com as mesmas transições. A única diferença é o
que `lost` mostra: o aviso no topo e, em cada prédio, o desenho de desatualizado no lugar do desenho do estado,
com a palavra `desatualizado` na placa.
