# Research: Cidade em pixel art

## 1. Em que formato e com que ferramenta ficam os desenhos

- **Decisão**: arquivos PNG em múltiplos de 16 pixels, guardados em `src/cidadolandia/web/img/` e usados pelo
  CSS como imagem de fundo, mostrados em tamanho inteiro (3×), com `image-rendering: pixelated`. Os desenhos são
  feitos por mim, a seu pedido, no mesmo fluxo do Piskel: cada desenho é uma grade de texto (um caractere por
  pixel, cada letra uma cor de uma paleta), e um script pequeno em `art/` converte as grades em PNG. O Piskel
  em si é um editor de navegador que não consigo abrir, mas o que ele entrega é um PNG, e as grades dão o
  mesmo resultado. Sem PixiJS, sem canvas, sem build da página.
- **Motivo**:
  - Eu consigo escrever a grade e conferir o resultado olhando o PNG ampliado. Iteramos até ficar bom.
  - A grade é texto: o diff do PR mostra o que mudou em cada desenho, o que o PNG sozinho não faz.
  - Como o script só escreve os blocos `IHDR`, `IDAT` e `IEND`, o PNG nunca leva metadados com nome de usuário
    ou caminho de pasta (item 6).
  - Com `image-rendering: pixelated` e tamanho em múltiplo inteiro, cada pixel fica um quadrado nítido, sem
    borrão (FR-013).
  - A cena é estática. PixiJS (citado como proposta no `CLAUDE.md`) seria dependência e build para desenhar
    oito imagens paradas.
- **Custo**: o script de arte é código e tem teste (o PNG gerado a partir das grades tem de ser idêntico ao que
  está no repositório). Quem quiser retocar no Piskel pode abrir o PNG, mas aí a grade deixa de ser a fonte: ou
  se atualiza a grade a partir do retoque, ou se tira a grade daquele desenho.
- **Alternativas descartadas**:
  - *Você desenha no Piskel* (o plano anterior): continua possível a qualquer momento para um desenho
    isolado, mas você preferiu que eu faça.
  - *SVG de quadradinhos*: fácil de testar, mas o resto do fluxo (Piskel, pacote de Kenney) é PNG.
  - *Gerar imagem com um modelo de imagem*: não dá controle de pixel, de tamanho de 48×48 nem de paleta, e o
    resultado não seria pixel art de verdade.
  - *Canvas ou PixiJS desenhando em JavaScript*: o desenho passaria a viver em código e o `main.js` (sem teste
    automático) cresceria.
  - *Emoji ou caracteres como "prédios"*: não é pixel art e depende da fonte de cada sistema.

## 2. Onde as imagens ficam e como chegam ao navegador

- **Decisão**: em `src/cidadolandia/web/img/`, servidas pelo `StaticFiles` que já serve a página, no caminho
  `/img/<nome>.png`. O `pyproject.toml` ganha `web/img/*` no `package-data`, porque o padrão `web/*` não entra
  em subpasta. Um teste confere que todo arquivo de `web/` é coberto pelos padrões do `package-data`.
- **Motivo**: nenhuma rota nova, e o filtro de `Host`, os cabeçalhos de segurança e o bind em `127.0.0.1` já
  valem para os arquivos. O PNG sai como `image/png` pelo tipo de arquivo, o que importa porque o cabeçalho
  `X-Content-Type-Options: nosniff` faz o navegador recusar um tipo errado. Um teste confere. A feature 002 já
  passou por um pacote sem os arquivos da página, e o teste do `package-data` evita repetir isso.
- **Alternativa descartada**: uma rota própria `/img/{nome}`. Repetiria o que o `StaticFiles` já faz.

## 3. Como o desenho entra na página

- **Decisão**: o desenho é imagem de fundo (`background-image`) de um elemento decorativo, escolhida pelo
  CSS a partir do atributo `data-state` do prédio, como a cor era escolhida na feature 002. O elemento é
  `aria-hidden`, e o nome e o estado ficam em texto na placa. O tamanho é fixo, em múltiplo inteiro dos
  pixels do desenho (48×48 mostrado a 144×144), com `image-rendering: pixelated`.
- **Motivo**:
  - Se o arquivo não carregar, não aparece o ícone de imagem quebrada nem texto alternativo: o prédio fica sem
    desenho e a placa continua legível (FR-016).
  - O JavaScript continua só trocando atributos e texto, nunca estilo. Isso mantém as regras da feature 002
    com a política `default-src 'self'` (sem estilo inline) e os testes de varredura que a protegem.
  - Leitor de tela lê só a placa, sem ruído de imagem.
- **Alternativa descartada**: `<img src>` trocando o `src` a cada mudança de estado. Mexe em mais atributos
  pelo JavaScript, mostra ícone quebrado se falhar e repete o estado em `alt`, `data-state` e texto.
- **Sem `data:`**: a política `default-src 'self'` bloqueou um `data:` na feature 002. Os desenhos
  entram como arquivos PNG do próprio servidor, e os testes passam a procurar `data:` também no CSS.

## 4. O desenho de "desatualizado" precisa estar na página antes de a conexão cair

- **Problema**: se o prédio de "desatualizado" só fosse pedido ao servidor quando a conexão caísse, o pedido
  falharia justamente porque o servidor está fora. A tela perdida mostraria o aviso, mas nenhum desenho.
- **Decisão**: cada prédio tem sempre duas camadas de desenho no DOM: a do estado e a de desatualizado. O CSS
  mostra uma e esconde a outra com `visibility` (conexão normal: estado visível, desatualizado escondido;
  conexão perdida: o contrário). A expectativa é que um elemento com `visibility: hidden` ainda carregue a imagem
  de fundo, enquanto um com `display: none` pode não carregar. Essa expectativa se confere no navegador (quickstart,
  passo 6), porque é o ponto em que a imagem poderia faltar.
- **Alternativas descartadas**:
  - *`<link rel="preload">` no HTML*: depende de o navegador manter o recurso guardado sem uso, e dá aviso
    no console se ficar sem uso por uns segundos.
  - *Trocar a cor com CSS (filtro cinza) em vez de um desenho*: o prédio de "sem sinal" também é cinza, e a spec
    pede um visual que não se confunda com nenhum dos estados (FR-010). Fora que um filtro não muda a forma.

## 5. Distinguir os estados sem depender da cor

- **Decisão**: cada estado tem uma silhueta e um detalhe próprios, definidos no roteiro do
  [contrato das imagens](./contracts/image-assets.md). A cor da parede segue a da feature 002 (azul, âmbar, verde,
  cinza), mas só reforça. Um teste lê os seis desenhos de prédio, converte cada pixel para luminosidade
  (peso de 0,2126 / 0,7152 / 0,0722 sobre o RGB) e exige que cada par de desenhos difira em pelo menos 20% das
  casas da grade de 48×48, contando como diferente a casa em que só um dos dois tem pixel ou em que a
  luminosidade difere em 0,2 ou mais (de 0 a 1). Cada desenho também precisa ter pelo menos três níveis de
  luminosidade, para não ser uma mancha lisa.
- **Como o teste lê PNG sem biblioteca**: um leitor pequeno em `tests/png_reader.py`, com `zlib` e `struct`
  da biblioteca padrão, que lê PNG de 8 bits sem entrelaçamento nos tipos RGBA, RGB e paleta (o que o
  Piskel exporta e o que o script de arte escreve) e recusa qualquer outro com uma mensagem clara. Ele tem testes próprios, que montam PNGs pequenos na
  memória. Isso evita a dependência nova (Pillow), que o `CLAUDE.md` manda pedir antes de adicionar.
- **Motivo**: transforma o "reconhecíveis sem depender só da cor" em algo que um teste reprova. Os números
  foram fixados antes de os desenhos existirem, para não serem ajustados ao resultado. Se um par não passar,
  o desenho muda, e o teste não.
- **Limite**: o teste prova que os desenhos são diferentes em cinza, não que um humano os reconhece de
  relance. Isso é o SC-007 e se confere olhando, no passo 5 do quickstart, com o filtro de cinza do sistema.
- **Alternativa descartada**: só conferir que as cores são diferentes. É exatamente o que a spec manda não
  fazer. Pillow como dependência de desenvolvimento também fica como alternativa, se o leitor próprio der
  trabalho.

## 6. Regras dos arquivos de desenho

- **Decisão**: uma paleta única de até 24 cores, definida no script de arte (cada letra das grades é uma cor),
  para a cidade parecer um conjunto. O teste não fixa a paleta, só o resultado. Regras no contrato: PNG de 8 bits, sem
  entrelaçamento, tamanho exato por arquivo, pixel ou transparente ou opaco, e **nenhum bloco de metadados**
  (`tEXt`, `zTXt`, `iTXt`, `eXIf`, `tIME`).
- **Motivo dos metadados**: o repositório é público. Um PNG pode carregar nome de usuário, caminho de pasta,
  programa de origem e hora de criação, e a auditoria que fizemos antes de abrir o repositório procurou
  exatamente isso. O teste reprova o arquivo que traga qualquer um desses blocos, e a saída é gerar o PNG de novo pelo script de arte. O script só escreve `IHDR`, `IDAT` e `IEND`, então os
  PNGs dele nunca levam metadados.
- **Alternativa descartada**: reprovar cor fora de uma lista no teste. Daria trabalho a cada ajuste de cor e
  não protege nada que o teste de cinza e o seu olho já não protejam.

## 7. Origem das imagens e licença

- **Decisão**: os oito desenhos são originais, feitos por mim, o Claude, a seu pedido, e publicados por você.
  O `images-licenses.toml` registra, por arquivo, `file`, `author`, `source`, `license` e `notes`, com a
  verdade: autor "Claude (Anthropic), a pedido de Gabriel Azevedo" e `notes` dizendo que a grade de origem está em
  `art/`. O teste só aceita `MIT` ou `CC0-1.0`, exige que todo arquivo de `web/img/` tenha um registro e que
  nenhum registro aponte para arquivo que não existe.
- **Licença da arte: `CC0-1.0`, decidido pelo mantenedor em 2026-12-26.** O direito autoral de arte feita com ajuda de IA é incerto em
  vários países, e em alguns deles obra sem autor humano não tem direito autoral nenhum. Se for esse o caso, a
  licença MIT não diz nada, e a CC0 é a que fica certa nos dois cenários: se existir direito, você abre mão dele,
  e se não existir, nada muda. O `LICENSE` (MIT) do repositório continua cobrindo o código. O teste
  continua aceitando `MIT` e `CC0-1.0`.
- **O pacote de Kenney**: o [RPG Urban Pack](https://opengameart.org/content/rpg-urban-pack) é CC0 segundo uma
  busca na web (a página do OpenGameArt respondeu 403 à leitura direta, então a licença não foi lida lá). Não
  vou copiar peças dele. Os desenhos são originais, só com o mesmo tamanho de peça (16×16) e um estilo
  parecido, de modo que, se você baixar o pacote, as peças dele combinam com a cena. Se quiser que eu use peças
  dele, baixe o zip e me diga onde está: aí o registro de cada arquivo derivado cita Kenney e o endereço, com
  `CC0-1.0`, e vale conferir antes o campo "License" na página.
- **Fora do que se usa**: sem personagens (FR-017), venham de onde vierem.
- **Alternativa descartada**: registrar a licença só no `LICENSE` do repositório. A spec pede o registro por
  imagem (FR-021), e o `LICENSE` não diz de onde veio cada arquivo.

## 8. Como a cidade se organiza na tela

- **Decisão**: o fundo da página é o céu (cor lisa) com o desenho do horizonte repetido no rodapé, fixo na
  janela. Os prédios ficam numa grade que quebra em linhas e rola na vertical, na ordem recebida. Cada
  prédio fica num lote com a calçada (`ground.png`) repetida na base, e a placa com nome e estado logo abaixo.
  Nome longo quebra em linhas dentro da placa, sem empurrar os vizinhos. Com poucos projetos, o céu, o
  horizonte e a calçada continuam lá, então um projeto só ainda parece uma cidade.
- **Motivo**: o que dá "cara de cidade" com um projeto só é o cenário em volta, que não depende da quantidade de
  prédios. Grade em vez de posições fixas mantém a ordem da configuração (FR-014) e cabe em janela estreita.
- **Texto**: a placa tem fundo escuro liso e texto branco (contraste de 14,7:1), igual para todos os
  estados. O estado é dito pelo desenho e pelo texto, e a cor deixa de ser o fundo do bloco.
- **Alternativa descartada**: posicionar os prédios num mapa fixo. Não escala para projetos novos e
  precisaria de coordenadas na configuração.

## 9. O que não tem teste automático

- **Decisão**: o `main.js` segue sem teste automático, como na feature 002, e agora cria prédios em vez de blocos.
  O que o teste cobre: os arquivos da página (sem controles, sem endereço externo, sem estilo inline, sem
  `data:`), o CSS (cada `data-state` aponta para o desenho certo, e o desenho existe), os desenhos e o registro. O que
  só se confere no navegador: se a cena parece uma cidade, se cada prédio é reconhecido de relance em cinza,
  se o desenho de desatualizado aparece com o servidor fora do ar e se a placa fica legível com 20 projetos.
  Tudo isso está no quickstart (passos 4 a 8).
- **Motivo**: o mesmo da feature 002. Um teste de DOM exigiria um navegador de teste ou uma biblioteca nova,
  e o trecho continua pequeno. A parte nova é visual, e a única régua que vale é o seu olho.

## 10. Sem animação, sem personagens, sem som

- **Decisão**: nada se move. O estado é dito pelo desenho e pelo texto, não por animação. Por isso nada precisa
  respeitar a preferência de "menos movimento" do sistema, e o teste de varredura procura `@keyframes`,
  `animation` e `transition` no CSS, `Audio`, `<audio>` e `<video>` nos arquivos da página.
- **Alternativa descartada**: fumaça da chaminé em movimento no prédio "trabalhando". Daria vida à cidade, mas a
  spec exclui animação de personagens, não de cenário, e o ganho não cobre o custo de ter de respeitar
  "menos movimento" e de testar. Fica registrada como uma melhoria possível para uma feature futura.

## 11. Desempenho e escala

- **Decisão**: oito arquivos PNG pequenos (alguns KB cada), servidos de `127.0.0.1` e guardados pelo navegador.
  A página não recarrega os desenhos a cada consulta: o `/state` só devolve texto, e o JavaScript troca um
  atributo. Com 20 projetos a grade continua legível porque o lote tem tamanho fixo e a placa quebra o nome
  (SC-012).
- **Motivo**: não há custo para medir. O caminho mais lento é o primeiro carregamento, e fica dentro de
  2 s com folga numa conexão de loopback.

## 12. Quem faz a arte e a ordem do trabalho

- **Decisão**: eu faço a arte dentro desta feature, antes da página. As tarefas começam pelas grades e pelo
  script de arte (com o teste de que o PNG gerado é idêntico ao do repositório). Cada desenho é conferido
  olhando uma imagem ampliada gerada na pasta temporária (não vai para o repositório) e pelo teste de cinza.
  Com a arte pronta, a página e os testes de CSS usam as imagens de verdade, sem PNG provisório.
- **Você aprova a arte olhando** (quickstart, passos 4 e 5). Se um prédio não agradar, a grade muda e o PNG é
  gerado de novo. O teste de cinza não muda para acompanhar o desenho.
- **Motivo**: a arte é o que dá cara à feature, e deixar a página para depois dela evita construir em cima de
  imagem provisória que depois muda de tamanho ou de forma.
- **Alternativa descartada**: PNGs provisórios para a página andar em paralelo. Só faria sentido se a arte fosse
  de outra pessoa e demorasse.

## 13. Verificação no navegador feita durante a implementação (Firefox sem janela)

Feita por mim, com capturas de tela olhadas ampliadas, antes da verificação manual com você (tarefa T043):

1. **Cena**: céu, horizonte repetido no rodapé, prédios sobre a calçada e placas com nome e estado. A primeira
   captura saiu sem os desenhos porque foi tirada antes de as imagens carregarem (os prédios só nascem depois da
   primeira resposta do `/state`). Com a captura atrasada por uma imagem lenta, os desenhos aparecem. Não é um
   defeito da página, mas confirma que há um instante, de milissegundos no mesmo computador, em que a placa
   existe sem o desenho (FR-016 garante que a placa já basta).
2. **Calçada**: com 48×16 ela parecia um muro atrás das casas. Com 48×8 (144×24 na tela) passou a parecer calçada, e o
   contrato e os testes foram ajustados para 48×8.
3. **Distinção em cinza**: o par `no_signal` e `stopped` reprovou (14%, limite 20%). Mudou-se o desenho (o prédio
   de sem sinal ficou estreito e alto), e não o limite. Resultado final dos dez pares entre os cinco estados: de 22%
   a 55%. Com a captura da página convertida para cinza, os cinco estados se distinguem só pelo desenho.
4. **Estado desconhecido**: um servidor de teste devolvendo `inesperado` mostrou o prédio com "?" e o rótulo
   `desconhecido`.
5. **Nome longo**: um nome de 67 caracteres quebrou em linhas dentro da placa, sem empurrar os vizinhos.
6. **Conexão perdida**: com a página aberta, o servidor de teste foi derrubado. Em poucos segundos apareceu a
   faixa vermelha, todos os prédios trocaram para o desenho de andaime e lona, e as placas ganharam o contorno
   tracejado e a palavra `desatualizado`. A imagem de desatualizado apareceu com o servidor fora do ar, então a
   expectativa do item 4 (`visibility: hidden` já carrega a imagem) se confirmou no Firefox.
7. **Pacote**: a roda construída de uma exportação limpa do repositório traz os cinco arquivos de `web/` e os oito
   PNG de `web/img/`.
8. **Rede**: as oito imagens saem com `200` e `image/png`, com os cabeçalhos de segurança. `Host` de fora dá `400`,
   imagem inexistente dá `404`, `POST` dá `405`. O servidor escuta só em `127.0.0.1`, e o endereço da rede local
   recusa a conexão.

O que continua dependendo de você (tarefa T043): julgar a arte, conferir em cinza com o filtro do sistema, sem
internet, com 20 projetos, janela estreita, imagem faltando e com o Claude Code de verdade.

## 14. Verificação manual com o usuário (T043)

O usuário olhou a cidade no navegador, num servidor de demonstração com seis projetos nos quatro estados, e
em 2026-12-26 informou que a verificação manual (quickstart, passos 4 a 9) está feita. Ele não detalhou o
resultado de cada passo, então este registro diz só isso: a arte e o comportamento foram aprovados por ele.
O que foi visto por mim, passo a passo, está no item 13.
