# Contrato: as imagens e o registro de licenças

Regras de cada arquivo de `src/cidadolandia/web/img/` e do `images-licenses.toml`. Os testes
(`tests/test_city_images.py` e `tests/test_image_licenses.py`) aplicam estas regras.

## De onde vêm as imagens

- **Desenho original**: feito por mim (o Claude), a seu pedido, em grades de texto na pasta `art/`, no estilo
  do [RPG Urban Pack, de Kenney](https://opengameart.org/content/rpg-urban-pack) (peças de 16×16, CC0). Um
  script pequeno (`art/build.py`) converte as grades em PNG e escreve em `src/cidadolandia/web/img/`.
- **Peças do pacote**: não são copiadas. Se você baixar o pacote e quiser peças dele, o registro de cada arquivo
  derivado cita Kenney e o endereço, com `CC0-1.0`.
- **Editar um desenho**: mude a grade e rode o script. Um teste reprova se o PNG do repositório não for igual ao
  que o script gera, então a grade e o PNG nunca discordam. Se preferir retocar um desenho no Piskel, troque o
  PNG e apague a grade dele (o teste só compara os que têm grade).
- A licença da arte é `CC0-1.0`, decidida pelo mantenedor (research.md, item 7). O teste aceita `MIT` ou `CC0-1.0`.

## Arquivos de desenho

Todos são PNG, em múltiplos de 16 pixels, para casar com as peças do pacote. A página mostra cada um a 3×,
com pixels nítidos.

| Arquivo | Tamanho (pixels) | Mostrado a | Observação |
| --- | --- | --- | --- |
| `working.png`, `waiting.png`, `stopped.png`, `no_signal.png`, `unknown.png`, `stale.png` | 48×48 | 144×144 | fundo transparente, prédio em pé na base do quadro |
| `ground.png` | 48×16 | 144×48 | calçada e rua, repete na horizontal sem emenda visível |
| `skyline.png` | 96×32 | 288×96 | horizonte distante, repete na horizontal sem emenda visível |

Formato obrigatório de cada PNG:

- 8 bits por canal, sem entrelaçamento, nos tipos de cor RGBA, RGB ou paleta (o script de arte escreve RGBA).
- Exatamente o tamanho da tabela.
- Sem metadados de texto nem de data: nenhum bloco `tEXt`, `zTXt`, `iTXt`, `eXIf` nem `tIME`. Eles podem levar
  nome de usuário, caminho de pasta ou programa de origem, e o repositório é público. O script de arte só escreve `IHDR`,
  `IDAT` e `IEND`. Um PNG trocado à mão que tenha algum desses blocos é reprovado.
- Pixel ou totalmente transparente ou totalmente opaco (sem meio-transparente), como é a pixel art.
- Cada prédio tem pelo menos três níveis de luminosidade e ocupa pelo menos 25% do quadro.

A paleta (até 24 cores) vive no script de arte, cada letra das grades é uma cor. O teste não a fixa: o que
importa é o resultado ser legível e diferente em cinza (abaixo).

## O que cada desenho mostra

Um quadro de 48×48 para cada prédio, em pé na base. A cor da parede segue a da feature 002 (só reforça). Quem
desenha sou eu, e você aprova olhando (quickstart, passos 4 e 5).

| Arquivo | O que desenhar |
| --- | --- |
| `working.png` | oficina larga, telhado em dentes de serra, chaminé alta com fumaça, janelas acesas (amarelo), parede azul |
| `waiting.png` | torre estreita e alta, a mais alta das cinco, farol no topo e placa com "!" na fachada, uma janela acesa, parede âmbar |
| `stopped.png` | casa baixa e larga, telhado de duas águas, janelas com venezianas fechadas, porta fechada, lua com "z", parede verde |
| `no_signal.png` | prédio médio, telhado reto, mastro com antena parabólica, risco diagonal na fachada, janelas apagadas, parede cinza |
| `unknown.png` | prédio médio, topo reto, sem janelas, um "?" grande na fachada, parede cinza escuro |
| `stale.png` | a silhueta de um prédio coberta por lona clara listrada e andaime, contorno tracejado |
| `ground.png` | calçada e rua em faixa de 48×16 que emenda consigo mesma |
| `skyline.png` | horizonte distante em azuis e cinzas, faixa de 96×32 que emenda consigo mesma |

## Distinção em tons de cinza (os seis prédios)

Para cada par entre `working`, `waiting`, `stopped`, `no_signal`, `unknown` e `stale`:

1. Monta-se a grade 48×48 de cada desenho, com cada casa vazia (transparente) ou com uma cor.
2. A luminosidade de uma cor é `0,2126·R + 0,7152·G + 0,0722·B`, com R, G e B de 0 a 1 (sRGB, sem correção de
   gama, só para comparar).
3. Uma casa conta como diferente se só um dos dois desenhos tem pixel ali, ou se os dois têm e a luminosidade
   difere em 0,2 ou mais.
4. O par passa se pelo menos 20% das 2304 casas forem diferentes.

Limite fixado antes dos desenhos. Se um par não passar, muda-se o desenho, e o teste não.

## Servir

- Cada arquivo sai em `GET /img/<nome>` com `200` e `Content-Type: image/png`.
- As respostas levam os mesmos cabeçalhos de segurança de todas as outras (`Content-Security-Policy:
  default-src 'self'`, `X-Content-Type-Options: nosniff`).
- `Host` não local recebe `400`, como no resto da página.
- Todo arquivo de `web/` entra no pacote (`package-data` do `pyproject.toml`).

## Registro de licenças (`images-licenses.toml`)

Na raiz do repositório, fora de `web/` (não é servido). Uma tabela `[[image]]` por arquivo:

```toml
# um bloco por arquivo de src/cidadolandia/web/img
[[image]]
file = "working.png"
author = "Claude (Anthropic), a pedido de Gabriel Azevedo"
source = "desenho original feito para este projeto, grade em art/working.txt"
license = "CC0-1.0"
notes = "feito com apoio de ia"
```

| Regra | Teste que reprova |
| --- | --- |
| Todo arquivo de `web/img/` tem exatamente um registro | arquivo sem registro, ou registro repetido |
| Todo registro aponta para um arquivo que existe | registro órfão |
| `file`, `author`, `source` e `license` presentes e não vazios | campo faltando ou vazio |
| `license` é `MIT` ou `CC0-1.0` | qualquer outra licença |
| Nenhum arquivo de imagem fora de `web/img/` dentro de `web/` | imagem solta em `web/` |

Comentários do arquivo TOML em letras minúsculas, como no resto do projeto.
