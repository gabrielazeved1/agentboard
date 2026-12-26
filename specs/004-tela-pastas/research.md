# Research: Tela de pastas

Decisões que o plano tomou, com o motivo e o que foi descartado. Não sobrou nenhum "NEEDS CLARIFICATION".

## 1. Dependências e build

- **Decision**: nenhuma dependência nova e nenhum build. HTML, CSS e módulos ES servidos como estão.
- **Rationale**: é o que você pediu e o que as features 002 e 003 já fazem. O servidor continua servindo a pasta `web/` com `StaticFiles`.
- **Alternatives considered**: framework de componentes ou biblioteca de ícones. Rejeitados: exigem build ou dependência, para uma tela de uma lista.

## 2. Cor do projeto

- **Decision** (sua, 2026-12-26): paleta fixa de 12 cores no CSS (`[data-color="0"]` a `"11"`), e o mapa nome → cor guardado no `localStorage`, sem mudar o servidor. O JavaScript só escreve o índice no atributo `data-color`.
  O índice vem de `assignColors(names, saved)`, função pura em `state.js`. `saved` é o mapa guardado (vazio se o navegador falhar), e a função devolve o mapa novo:
  1. `hash = FNV-1a de 32 bits` sobre os caracteres do nome, e `preferred = hash % 12`;
  2. quem está em `saved` mantém a cor. Quem não está em `saved` é "novo". Nomes que saíram da lista são descartados;
  3. se há 12 projetos ou menos e duas pastas guardadas têm a mesma cor, só a de menor `(hash, nome)` a mantém, e a outra vira "nova" (caso de a lista ter passado de 12 e depois encolhido);
  4. os novos são percorridos em ordem crescente de `(hash, nome)`, e cada um recebe `preferred`, ou a próxima cor livre (`+1`, voltando ao começo) se a sua já está em uso;
  5. se as 12 estão em uso, o novo fica com `preferred`, e a cor repete.
- **Rationale**: quem já tem cor não muda (FR-005). O resultado, para os novos, não depende da ordem em que chegam (passo 4), então abrir a tela do zero com o mesmo conjunto dá sempre as mesmas cores. Sem mapa guardado a função faz o mesmo e continua dando cores distintas até 12 projetos, que é como se lê "use só o hash" (FR-032).
- **Quando o mapa é lido e gravado**: `main.js` lê o mapa uma vez ao abrir, e de novo sempre que o conjunto de nomes muda (para pegar o que outra aba tenha gravado). Grava só se o resultado mudou, e grava o mapa inteiro, que tem só os nomes da lista atual.
- **O que fica no `localStorage`**: uma chave, `cidadolandia.cores`, com um JSON `{ "nome": índice }`. Ao ler, tudo que não for objeto, nome em texto e inteiro de 0 a 11 é descartado, sem erro. Ler, gravar ou até acessar `window.localStorage` pode lançar erro (navegação privada, bloqueio, cota), e cada acesso fica dentro de `try`, sem mostrar nada ao usuário.
- **Limites, que a spec já diz**: as cores valem para um navegador e uma origem (`127.0.0.1:<porta>`). Outro navegador, outra porta ou dados do site apagados começam sem mapa e calculam de novo, e as cores podem sair diferentes. Nome de projeto removido libera a cor na hora.
- **Constituição**: não viola. Nenhum princípio trata de armazenamento do navegador. O mapa só tem nome de projeto (que a tela já mostra) e um número, nada vindo de evento nem de terminal, e o servidor nunca o vê.
- **Alternatives considered**: hash puro módulo 12 (repete cor antes do 13º projeto); posição na configuração (muda ao reordenar, contra o FR-004); guardar no servidor (muda o servidor, contra o seu pedido); cor escolhida na configuração (fora do escopo).
- **Hash**: FNV-1a faz `Math.imul` em 32 bits e é igual em qualquer navegador e no Node. Os testes fixam valores exatos para alguns nomes: se alguém mudar a função, as cores de quem ainda não tem mapa mudam e o teste avisa.

## 3. Paleta e contraste

- **Decision**: 12 cores de tom escuro, distintas entre si (distância CIE76 de pelo menos 12 entre qualquer par) e bem visíveis sobre o fundo da página (contraste de pelo menos 3 com `#f3f4f6`, o mínimo para elementos gráficos). Candidatas, já conferidas: `#b91c1c`, `#c2410c`, `#a16207`, `#4d7c0f`, `#15803d`, `#0f766e`, `#0e7490`, `#1d4ed8`, `#4338ca`, `#7e22ce`, `#a21caf`, `#be185d`.
  O par mais próximo é `#1d4ed8` com `#4338ca`, a 12,6. Todas têm mais de 4,9 de contraste com o branco, bem acima de 3 sobre o fundo claro.
- **Rationale**: o nome e o selo ficam numa **folha branca** dentro da pasta, em texto `#111827` (contraste de mais de 17), então a legibilidade não depende da cor da pasta (FR-009), e o limite é o mesmo de antes ou maior: a placa da cidade pedia 7 e aqui o teste pede 7 para o nome e para o selo. A cor só pinta o corpo e a aba da pasta.
- **Regra do teste**: os limites (7 para o texto, 3 para a cor sobre o fundo, 12 entre cores) ficam fixos antes de mexer na paleta. Se um par não passar, muda-se a cor, nunca o limite.
- **Alternatives considered**: tons claros com texto escuro (menos cores distinguíveis em fundo branco); gerar a cor por HSL a partir do hash (não garante contraste nem distância).

## 4. Ícones do estado

- **Decision**: um sprite SVG inline no `index.html`, com um `<symbol>` por estado: `icon-working`, `icon-waiting`, `icon-stopped`, `icon-no_signal`, `icon-unknown`. Os ícones são desenhados com `fill="currentColor"`. O selo e a contagem usam `<svg><use href="#icon-…"/></svg>`.
- **Rationale**: SVG inline não é arquivo de imagem, então não precisa de registro de licença (FR-028) e já está na página quando a conexão cai. `default-src 'self'` permite `<use>` para o próprio documento. Cada estado tem silhueta diferente, para se distinguir em tons de cinza (FR-008, FR-009).
- **Como o JavaScript cria o SVG**: clonando um `<template>` do HTML, e depois escrevendo só `setAttribute("href", "#icon-…")`. Não usa `createElementNS`, porque a URL do namespace (`http://www.w3.org/2000/svg`) reprovaria o teste que proíbe `http://` em qualquer arquivo da tela, e não usa `innerHTML`, que outro teste proíbe.
- **Alternatives considered**: arquivos `.svg` ou `.png` em `img/` (voltariam a exigir registro e a pasta que está saindo); ícones só com CSS (formas de borda, difíceis de distinguir); emoji ou símbolos de texto (mudam com a fonte do sistema).

## 5. O selo e o destaque

- **Decision**:
  - O selo é uma etiqueta de fundo `#ffffff` e texto `#111827` (contraste maior que 17), com o ícone e o texto do estado. É igual em todas as pastas.
  - O destaque de "esperando você" usa duas pistas que não são cor: a borda da pasta passa para 4 px, e o selo fica invertido (fundo `#111827`, texto `#ffffff`). Sem animação, sem `transition` (FR-012 e o teste que proíbe movimento).
  - A pasta não muda de lugar: o destaque é só atributo e CSS, e o `arrange()` não toca em quem já está no lugar (FR-013).
- **Rationale**: em tons de cinza, borda grossa e selo escuro se distinguem de pasta comum. O foco do teclado usa um anel externo, a 4 px de distância, em `#2563eb`, que não se confunde com a borda (US3, cenário 5).
- **Alternatives considered**: pulsar ou piscar (movimento); mover para o topo (contra o FR-013); só mudar a cor do fundo (depende de cor).

## 6. Desatualizado (conexão perdida)

- **Decision**: continua como na 003, no `body[data-connection="lost"]`: borda tracejada nas pastas e na faixa de contagem, e a palavra "desatualizado" em cada pasta. Nenhum estado usa borda tracejada.
- **Rationale**: o aviso, o tempo e a recuperação já foram verificados nas features 002 e 003 (`watcher.js` não muda). Só o desenho que marca "desatualizado" troca: sai a camada de arte, entra o tracejado.
- **Alternatives considered**: esmaecer as pastas (confunde com "sem sinal").

## 7. Contagem no topo

- **Decision**: a faixa `#counts` já vem no HTML, com um item por estado (trabalhando, esperando você, parado, sem sinal) e um quinto, "desconhecido", escondido enquanto vale zero. `countByState(projects)` em `state.js` devolve os cinco números, e `main.js` só escreve o texto de cada um. A faixa fica escondida até a primeira resposta do servidor, para não mostrar zeros que não são verdade.
- **Rationale**: a soma dos cinco números é sempre o total (FR-014). Os rótulos ficam no HTML, e um teste de `pytest` confere que são os mesmos de `display.LABELS` do servidor, para não haver dois textos diferentes.
- **Alternatives considered**: montar a faixa pelo JavaScript (mais código, e os rótulos viriam da resposta, que só tem os estados que existem); mostrar só os estados com projeto (contra o FR-014, que quer o zero).

## 8. O que muda nos testes (nada é enfraquecido)

A lista de cada teste que sai, com o que entra no lugar e se o novo é igual ou mais forte, está em
[test-changes.md](./test-changes.md). Resumo:

- **Fica**: tudo o que prova uma regra que continua valendo. A página serve CSS e scripts. Há 404, `405`, recusa de `Host`. A página não tem estilo nem script inline, nem controle, nem endereço externo. Há só um `fetch`. O texto do aviso, as cores dele e a regra de conexão perdida seguem iguais. Nada se mexe nem toca som. Segue o `test_privacy.py`, sem a parte das imagens.
- **Sai (assunto removido)**: os testes que provam o desenho da cidade (`art-state`, `art-stale`, `lot`, `skyline`, `ground`, pixels nítidos, camadas que não usam `display: none`), os cinco PNG distintos, `test_art_build.py`, `test_city_images.py`, `test_png_reader.py` e o teste que lista "as oito imagens sob CC0".
- **Entra, para cada um que sai**: o equivalente na pasta. Paleta de 12 cores com contraste e distância, cinco ícones distintos no sprite, selo neutro, destaque sem depender de cor, anel de foco, `#folders` e o template com a estrutura do contrato, rótulos iguais aos do servidor, o CSS sem `url()`, e `web/` sem arquivo de imagem.
- **Regra do projeto**: "nunca apague teste para ele passar". Aqui cada teste apagado tem o assunto apagado junto, e o requisito dele (por exemplo "o estado não depende só da cor") ganha um teste novo, que a pasta também tem de cumprir.

## 9. Verificação no navegador

- **Decision**: continua manual, pelo quickstart (como nas features 002 e 003): 12 projetos, tons de cinza, teclado, conexão perdida, sem internet.
- **Rationale**: o ambiente não tem navegador automatizado, e adicionar um seria dependência nova. As partes que se medem sem navegador (cor, contraste, contagem, estrutura) ficam nos testes.
