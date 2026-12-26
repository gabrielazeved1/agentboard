---

description: "Lista de tarefas: cidade em pixel art"
---

# Tasks: Cidade em pixel art

**Input**: documentos de design em `specs/003-pixel-art-city/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: obrigatórios. A constituição (princípio I) exige teste em toda feature. Em cada história, os testes são escritos antes da implementação e DEVEM falhar primeiro. Testes de Python rodam com `.venv/bin/pytest` e os da lógica da tela com `node --test "tests/js/*.test.js"`. Os testes de JavaScript (`state.test.js` e `watcher.test.js`) não mudam e devem continuar passando (52 testes).

**Organization**: tarefas agrupadas por história de usuário, para cada uma ser implementada e testada sozinha. A arte também é dividida por história: a US1 desenha `stopped`, `ground` e `skyline` (o estado de partida e o cenário), a US2 desenha os outros quatro estados e a US3 desenha `stale`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência de tarefa incompleta)
- **[Story]**: história da spec (US1 a US4)
- Todos os caminhos são relativos à raiz do repositório
- Comandos usam o ambiente virtual: `.venv/bin/pytest`, `.venv/bin/ruff`
- Nenhuma dependência nova (Python nem npm). Não criar `package.json`. Sem Pillow: o PNG é lido e escrito com `zlib` e `struct`.
- Comentários em código, CSS, HTML, TOML e nas grades de arte só com letras minúsculas, e só o porquê do que não for óbvio. Código em inglês, textos da tela em português.
- **Regra dos testes trocados**: a spec substitui os blocos por prédios, então alguns testes de `tests/test_web_files.py` da feature 002 mudam de seletor (`.block` vira `.building`, `#blocks` vira `#city`). Cada teste trocado DEVE ter um equivalente que garanta a mesma coisa no desenho novo. Nenhum teste é apagado nem enfraquecido para passar.
- **Regra da arte**: cada desenho é uma grade de texto em `art/`. Depois de escrever ou mudar uma grade, rodar `.venv/bin/python art/build.py --preview <pasta temporária>` e olhar o PNG ampliado com a ferramenta Read, até o desenho ficar legível e fiel ao [contrato](./contracts/image-assets.md). Se um teste de distinção em cinza falhar, muda-se o desenho, nunca o limite do teste (20% das casas, luminosidade 0,2).
- Commits: uma linha de até uns 50 caracteres, um por mudança lógica, com prefixo `feat`, `fix`, `test`, `refactor`, `docs` ou `chore`, sem `Co-Authored-By`. Os pontos de commit sugeridos aparecem em cada checkpoint.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: partir de um ponto conhecido

- [X] T001 Conferir o ponto de partida: `git branch --show-current` deve mostrar `feature/cidade-pixel-art`, e `git log --oneline -1` deve mostrar o merge do PR #5 (`2e3a4a9`). Rodar `.venv/bin/pytest` (esperado 172 passam), `node --test "tests/js/*.test.js"` (52), `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .` e anotar que passam antes de qualquer mudança. Se algo falhar, parar e avisar, sem tentar consertar nesta feature.
- [X] T002 Commitar os documentos da feature: `git add specs/003-pixel-art-city` e `git commit -m "docs: especifica e planeja a cidade em pixel art"`. Não adicionar `.vscode/`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: as ferramentas que toda história usa: o leitor de PNG dos testes, o script que gera PNG a partir das grades, o teste do registro de licenças e a inclusão da pasta `img` no pacote.

**⚠️ CRITICAL**: nenhuma história começa antes desta fase terminar.

- [X] T003 [P] Escrever `tests/test_png_reader.py` (deve falhar antes de T004) para `tests/png_reader.py`, montando PNGs pequenos na memória com `zlib` e `struct`: `read_png(data)` devolve largura, altura e as linhas de pixels como tuplas `(r, g, b, a)`; lê RGBA (tipo de cor 6), RGB (tipo 2, com alfa 255) e paleta (tipo 3, com `PLTE` e, se houver, `tRNS`), todos de 8 bits, sem entrelaçamento, com os filtros de linha 0 a 4; lança `ValueError` com mensagem clara para assinatura que não é PNG, entrelaçamento, profundidade diferente de 8, tipo de cor sem suporte e dados cortados; `chunk_names(data)` devolve a lista dos nomes dos blocos na ordem do arquivo (por exemplo `["IHDR", "IDAT", "IEND"]`).
- [X] T004 Implementar `tests/png_reader.py` conforme T003, só com a biblioteca padrão (`zlib`, `struct`). É código de teste: não vai para o pacote. Depende de T003.
- [X] T005 [P] Escrever `tests/test_art_build.py` (deve falhar antes de T006) para `art/build.py`, carregando o módulo com `importlib.util.spec_from_file_location` (a pasta `art/` não é pacote) e usando `png_reader` para ler o que ele gera. Casos: `load_palette` lê linhas `<letra> #rrggbb` de um arquivo, ignora linhas vazias e as que começam com `#`, reserva o ponto (`.`) para transparente, recusa letra repetida, cor mal escrita e mais de 24 cores; `load_grid` converte uma grade de texto em linhas de `(r, g, b, a)`, recusa linhas de larguras diferentes, letra que não está na paleta e grade vazia, e a mensagem do erro traz o nome do arquivo e o número da linha; `encode_png` gera RGBA de 8 bits sem entrelaçamento, e `chunk_names` do resultado é exatamente `["IHDR", "IDAT", "IEND"]` (nenhum bloco de metadados); o PNG gerado volta igual quando lido por `read_png`; gerar duas vezes dá bytes idênticos (determinístico); `build_all(art_dir, out_dir)` escreve um PNG por grade `*.txt` (menos `palette.txt`) com o mesmo nome; `main(["--check"], ...)` devolve `0` quando os PNGs existentes são iguais aos gerados e `1` com o nome do arquivo quando algum difere ou falta; `--preview <pasta>` escreve cada desenho ampliado 8× (e `ground` e `skyline` repetidos 3 vezes lado a lado para conferir a emenda). Depende de T004.
- [X] T006 Implementar `art/build.py` conforme T005: `load_palette`, `load_grid`, `encode_png` (só `IHDR`, `IDAT` e `IEND`; RGBA de 8 bits; filtro 0 em toda linha; `zlib.compress(..., 9)`), `build_all`, e `main(argv)` com as opções `--check` e `--preview <pasta>`. Sem argumentos, escreve em `src/cidadolandia/web/img/` (criar a pasta se faltar). Erros viram `ValueError` com contexto e `main` os mostra e sai com `2`, sem engolir. Só biblioteca padrão. Comentários em minúsculas. Depende de T005.
- [X] T007 [P] Escrever `tests/test_image_licenses.py` (deve falhar antes de T010 e de cada registro das histórias), lendo `images-licenses.toml` com `tomllib`, conforme [contracts/image-assets.md](./contracts/image-assets.md): todo arquivo de `src/cidadolandia/web/img/` tem exatamente um registro `[[image]]` (arquivo sem registro e registro repetido reprovam); todo registro aponta para um arquivo que existe (registro órfão reprova); `file`, `author`, `source` e `license` presentes e não vazios; `license` é `MIT` ou `CC0-1.0` e qualquer outra reprova; nenhum arquivo de imagem (`.png`, `.svg`, `.jpg`, `.jpeg`, `.gif`, `.webp`, `.ico`) fora de `web/img/` dentro de `web/`; se o arquivo `images-licenses.toml` não existir, o teste reprova com mensagem clara. Cada caso de reprovação tem um teste próprio, montado com uma pasta temporária, para provar que o teste realmente reprova.
- [X] T008 [P] Escrever `tests/test_package_data.py` (deve falhar antes de T009): lê `[tool.setuptools.package-data]` do `pyproject.toml` com `tomllib` e confere que todo arquivo de `src/cidadolandia/web/`, inclusive os de subpastas, é coberto por algum padrão (comparando o caminho relativo com `fnmatch`). Como `web/img/` ainda não existe, o teste cria um arquivo temporário nessa subpasta com `tmp_path` simulado (monte a lista de caminhos em memória) para provar que `web/*` sozinho não cobre `web/img/x.png` e `web/img/*` cobre.
- [X] T009 Em `pyproject.toml`, mudar `cidadolandia = ["web/*"]` para `cidadolandia = ["web/*", "web/img/*"]` (research.md, item 2). Não mudar dependências. Rodar `.venv/bin/pytest tests/test_package_data.py`. Depende de T008.
- [X] T010 Criar `images-licenses.toml` na raiz, só com o comentário de cabeçalho em minúsculas (`# um bloco por arquivo de src/cidadolandia/web/img`) e nenhum registro ainda. Rodar `.venv/bin/pytest tests/test_image_licenses.py` e conferir que passa (pasta `img` vazia ou ausente). Depende de T007.

**Checkpoint**: `.venv/bin/pytest`, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .` passam. Commits sugeridos: `test: adiciona leitor de png para os testes` (T003, T004), `feat: gera png a partir de grades de texto` (T005, T006), `test: confere o registro de licenças das imagens` (T007, T010) e `chore: inclui web/img nos dados do pacote` (T008, T009).

---

## Phase 3: User Story 1 - Ver os projetos como uma pequena cidade (Priority: P1) 🎯 MVP

**Goal**: abrir `http://127.0.0.1:<porta>/` e ver o céu, o horizonte e um prédio por projeto, com calçada embaixo e uma placa com o nome e o estado em texto, tudo em pixel art nítido.

**Independent Test**: com três ou mais projetos cadastrados, abrir a página e conferir um prédio por projeto, na ordem do arquivo, com nome e estado em texto, em cima da calçada, com o horizonte atrás (quickstart, passo 4, primeira linha). Neste ponto só o estado `parado` tem desenho de prédio: os outros estados aparecem sem desenho, com a placa certa (os desenhos deles são da US2).

### Tests for User Story 1 (escrever primeiro, devem falhar) ⚠️

- [X] T011 [P] [US1] Escrever `tests/test_city_images.py` (deve falhar antes de T017), usando `png_reader`, com a lista `EXPECTED_IMAGES = {"stopped.png": (48, 48), "ground.png": (48, 8), "skyline.png": (96, 32)}` (as histórias seguintes acrescentam arquivos a ela, sem tirar nenhum) e, para cada arquivo, conforme [contracts/image-assets.md](./contracts/image-assets.md): existe em `src/cidadolandia/web/img/`; é PNG de 8 bits sem entrelaçamento, com o tamanho exato; `chunk_names` não tem `tEXt`, `zTXt`, `iTXt`, `eXIf` nem `tIME`; todo pixel é totalmente transparente (alfa 0) ou totalmente opaco (alfa 255); para os prédios (`*.png` menos `ground` e `skyline`): pelo menos três níveis de luminosidade (`0,2126·R + 0,7152·G + 0,0722·B`, com R, G e B de 0 a 1, arredondada a duas casas) e pelo menos 25% do quadro ocupado por pixels opacos; para `ground` e `skyline`: nenhum pixel transparente em `ground` na linha de baixo. Também um teste de que o nome de cada arquivo de `web/img/` está em `EXPECTED_IMAGES` (nada fora da lista).
- [X] T012 [P] [US1] Acrescentar a `tests/test_art_build.py` o teste de consistência com o repositório (deve falhar antes de T017): para cada grade `art/*.txt` (menos `palette.txt`), o PNG gerado em memória por `render_all` é idêntico, byte a byte, ao arquivo de mesmo nome em `src/cidadolandia/web/img/`; e toda grade tem o PNG correspondente. Um PNG sem grade é permitido (retoque feito à mão, ver o contrato). Depende de T005.
- [X] T013 [P] [US1] Acrescentar a `tests/test_state_endpoint.py` (deve falhar antes de T017), usando as fixtures do `conftest.py`: para cada arquivo de `EXPECTED_IMAGES` da US1, `GET /img/<nome>` responde `200` com `Content-Type` `image/png`, `Content-Security-Policy: default-src 'self'` e `X-Content-Type-Options: nosniff`; o corpo começa com a assinatura de PNG; `Host` `exemplo.com` responde `400`; `GET /img/nao-existe.png` responde `404`; `POST /img/stopped.png` responde `405`.
- [X] T014 [P] [US1] Atualizar `tests/test_web_files.py` para a cidade, sem apagar nem enfraquecer nada (ver a regra dos testes trocados): (a) `test_root_serves_the_page` passa a exigir `<ul id="city"` no lugar de `<ul` genérico, e continua exigindo `data:` e `rel="icon"` ausentes; (b) trocar `test_each_state_has_its_background_color_in_the_css` por um teste de que `[data-state="stopped"] .art-state` tem `background-image: url("img/stopped.png")` e que o arquivo existe (a US2 acrescenta os outros estados); (c) o teste do bloco desatualizado (`[data-connection="lost"] .block`) vira o da placa desatualizada (`[data-connection="lost"] .plate`, com `#e5e7eb`, `dashed` e nenhuma das quatro cores de estado), e o da marca `stale-tag` mantém a classe: a placa tracejada e a palavra `desatualizado` já valem desde a US1, como na feature 002 (a US3 acrescenta a troca do desenho); (d) novos testes: `#city` é uma grade que quebra em linhas; `.lot` usa `url("img/ground.png")` com `repeat-x`; o `body` usa `url("img/skyline.png")` com `repeat-x`; `.art` tem `width: 144px`, `height: 144px` e `image-rendering: pixelated`; `.plate` tem `background: #1f2937`, `color: #ffffff`, `overflow-wrap: anywhere` e uma altura mínima; o contraste entre `#ffffff` e `#1f2937`, calculado no teste pela fórmula do WCAG, é de pelo menos 7:1; nenhum `url(` do CSS usa `data:`, `http`, `//` nem `@import`; o CSS não tem `@keyframes`, `animation` nem `transition`; nenhum arquivo de `web/` tem `Audio`, `<audio` nem `<video`; (e) `main.js` cria a estrutura do contrato: contém as classes `building`, `lot`, `art`, `art-state`, `art-stale`, `plate`, `building-name`, `building-label` e `stale-tag`, e `aria-hidden` no `lot`; (f) os testes de varredura da feature 002 (sem controles, sem endereço externo, um único `fetch(` para `/state`, nada de `console.`, `localStorage` etc., sem estilo inline, `innerHTML` nem `.style.` no `main.js`) continuam como estão.

### Implementation for User Story 1

- [X] T015 [US1] Escrever a paleta e as três primeiras artes, olhando cada uma ampliada até ficar boa (regra da arte): `art/palette.txt` (até 24 cores, uma letra por cor, começando pelas do contrato: contorno `#1f2937`, cinzas, azul `#1d4ed8`, âmbar `#f59e0b`, amarelo claro `#fde68a`, verde `#15803d`, verde claro, vermelho escuro `#991b1b`, marrom `#78350f`, céu `#bfdbfe`, horizonte `#93c5fd`, rua `#6b7280`, branco), `art/stopped.txt` (48×48: casa baixa e larga, telhado de duas águas, janelas com venezianas fechadas, porta fechada, lua com "z", parede verde `#15803d`, em pé na base do quadro, fundo transparente), `art/ground.txt` (48×8: calçada e rua, emenda consigo mesma, sem transparência na linha de baixo) e `art/skyline.txt` (96×32: horizonte distante em azuis e cinzas, emenda consigo mesmo). Conferir a emenda de `ground` e `skyline` pelo preview repetido 3 vezes. Depois rodar `.venv/bin/python art/build.py` para gerar os três PNGs em `src/cidadolandia/web/img/`. Depende de T006.
- [X] T016 [US1] Registrar os três arquivos em `images-licenses.toml`, um `[[image]]` cada: `file` (`stopped.png`, `ground.png`, `skyline.png`), `author = "Claude (Anthropic), a pedido de Gabriel Azevedo"`, `source = "desenho original feito para este projeto, grade em art/<nome>.txt"`, `license = "CC0-1.0"` (decisão do mantenedor, research.md, item 7) e `notes = "feito com apoio de ia"`. Depende de T015.
- [X] T017 [US1] Conferir que os testes de imagem passam: `.venv/bin/pytest tests/test_city_images.py tests/test_art_build.py tests/test_image_licenses.py tests/test_package_data.py` e o teste de servir imagens de `tests/test_state_endpoint.py`. Se um desenho reprovar, corrigir a grade e gerar de novo, nunca o teste. Depende de T011, T012, T013 e T016.
- [X] T018 [US1] Em `src/cidadolandia/web/index.html`, trocar `<ul id="blocks">` por `<ul id="city">`. Manter título, `#connection-banner` (com `role="alert"` e `hidden`), `#status-message` e o `<script type="module" src="main.js">`. Nada de estilo, `data:`, ícone nem controle. Depende de T014.
- [X] T019 [US1] Reescrever `src/cidadolandia/web/screen.css` conforme [contracts/city-screen.md](./contracts/city-screen.md) (comentários em minúsculas, só o porquê): fundo do `body` com o céu `#bfdbfe` e `skyline.png` repetido no rodapé, fixo na janela; título legível sobre o céu; `#city` em grade que quebra em linhas e rola na vertical; `.building` sem estilo próprio além do necessário; `.lot` com a calçada `img/ground.png` repetida na base; `.art` com `144px` por `144px`, `image-rendering: pixelated` e as duas camadas empilhadas (`.art-state` e `.art-stale`, `.art-stale` com `visibility: hidden`); `[data-state="stopped"] .art-state` com `background-image: url("img/stopped.png")`; `.plate` com fundo `#1f2937`, texto `#ffffff` de pelo menos 16 px, `overflow-wrap: anywhere`, altura mínima fixa e o nome em negrito; `.stale-tag` com `display: none` (a US3 o mostra); manter `[hidden]`, `#connection-banner` e a faixa fixa no topo, e manter os estilos da conexão perdida na placa (`body[data-connection="lost"] .plate` com `border: 2px dashed #e5e7eb`, e `.stale-tag` visível só com a conexão perdida). Remover os estilos de `.block` e de `[data-state]` por cor de fundo (substituídos). Sem `@keyframes`, `animation`, `transition`, `data:` nem endereço externo. Depende de T018.
- [X] T020 [US1] Em `src/cidadolandia/web/main.js`, trocar `createBlock` por `createBuilding(project)`, criando o `<li class="building">` com `data-name`, o `<div class="lot" aria-hidden="true">` com os dois filhos `art art-state` e `art art-stale`, e o `<div class="plate">` com `building-name`, `building-label` e `stale-tag` (texto `desatualizado`), e usar `#city` no lugar de `#blocks`. `showState` continua escrevendo só `dataset.state` e o texto do rótulo. Só atributos, classes e `textContent`: nunca `innerHTML`, `.style.` nem `setAttribute("style")`. Não mexer em `state.js`, `watcher.js` nem na lógica de consulta e conexão. Depende de T014 e T018.
- [X] T021 [US1] Rodar tudo: `.venv/bin/pytest`, `node --test "tests/js/*.test.js"` (52), `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .`. Depois conferir no navegador: subir o servidor com a configuração de teste do scratchpad (porta 8799, três projetos), tirar uma captura de tela com o Firefox em modo sem janela, e abrir a imagem com a ferramenta Read. Esperado: céu, horizonte, três prédios de `parado` sobre a calçada, placas com nome e `parado`, pixels nítidos. Se a cena não parecer uma cidade, ajustar a arte e o CSS. Depende de T017, T019 e T020.

**Checkpoint**: a cidade aparece com os prédios de `parado`. Ainda não mesclar nada: a conexão perdida só ganha o visual novo na US3. Commits sugeridos: `feat: arte de parado, calçada e horizonte` (T015, T016), `test: confere as imagens e o servir delas` (T011 a T013), `test: adapta os testes da tela à cidade` (T014), `feat: mostra os projetos como prédios na cidade` (T018 a T020).

---

## Phase 4: User Story 2 - Reconhecer o estado pelo prédio, sem depender da cor (Priority: P1)

**Goal**: os quatro estados e o estado desconhecido têm prédios que se distinguem por forma e detalhe, mesmo em tons de cinza, com o nome e o estado sempre legíveis em texto.

**Independent Test**: converter uma captura da tela para tons de cinza e distinguir os cinco estados só pelo desenho (quickstart, passo 5), e o teste automático de distinção em cinza passar para todos os pares.

### Tests for User Story 2 (escrever primeiro, devem falhar) ⚠️

- [X] T022 [P] [US2] Em `tests/test_city_images.py`, acrescentar `working.png`, `waiting.png`, `no_signal.png` e `unknown.png` (todos 48×48) a `EXPECTED_IMAGES`, e escrever o teste de distinção em tons de cinza: para cada par entre os prédios presentes, montar a grade 48×48 de cada um (casa vazia ou cor), contar como diferente a casa em que só um tem pixel opaco ou em que os dois têm e a luminosidade (`0,2126·R + 0,7152·G + 0,0722·B`, de 0 a 1, sem correção de gama) difere em `0,2` ou mais, e exigir que pelo menos **20% das 2304 casas** sejam diferentes. A mensagem de falha diz qual par e quantos por cento. Limite fixado antes de os desenhos existirem (research.md, item 5). Deve falhar antes de T024 a T027.
- [X] T023 [P] [US2] Em `tests/test_web_files.py`, acrescentar: cada `data-state` entre `working`, `waiting`, `stopped`, `no_signal` e `unknown` tem a sua regra `[data-state="<estado>"] .art-state` com `background-image: url("img/<estado>.png")`, o arquivo existe, e os cinco arquivos são diferentes entre si; nenhuma dessas regras usa `data:`. Deve falhar antes de T029.

### Implementation for User Story 2

- [X] T024 [US2] Desenhar `art/working.txt` (48×48, regra da arte): oficina larga, telhado em dentes de serra, chaminé alta com fumaça, janelas acesas em amarelo claro `#fde68a`, parede azul `#1d4ed8`, em pé na base, fundo transparente. Acrescentar à paleta só as cores que faltarem (sem passar de 24). Rodar `art/build.py`.
- [X] T025 [US2] Desenhar `art/waiting.txt` (48×48): torre estreita e alta, a mais alta das cinco, farol no topo, placa com "!" na fachada, uma janela acesa, parede âmbar `#f59e0b`. Rodar `art/build.py`. Depois de T024 (a paleta é compartilhada).
- [X] T026 [US2] Desenhar `art/no_signal.txt` (48×48): prédio médio de telhado reto, mastro com antena parabólica, risco diagonal na fachada, janelas apagadas, parede cinza `#4b5563`. Rodar `art/build.py`. Depois de T025.
- [X] T027 [US2] Desenhar `art/unknown.txt` (48×48): prédio médio de topo reto, sem janelas, um "?" grande na fachada, parede cinza escuro `#374151`. Rodar `art/build.py`. Depois de T026.
- [X] T028 [US2] Registrar `working.png`, `waiting.png`, `no_signal.png` e `unknown.png` em `images-licenses.toml`, no mesmo formato da T016 (`license = "CC0-1.0"`). Depende de T024 a T027.
- [X] T029 [US2] Em `src/cidadolandia/web/screen.css`, acrescentar as regras `[data-state="working"] .art-state`, `[data-state="waiting"] .art-state`, `[data-state="no_signal"] .art-state` e `[data-state="unknown"] .art-state`, cada uma com `background-image: url("img/<estado>.png")`. Depende de T023 e T028.
- [X] T030 [US2] Rodar `.venv/bin/pytest` inteiro. Se algum par reprovar no teste de cinza, **mudar o desenho** (a forma ou o detalhe que falta, não só a cor), gerar de novo e rodar outra vez; nunca mexer no limite do teste. Depois conferir no navegador: com quatro projetos nos quatro estados mais um com estado desconhecido (usar o servidor de teste do scratchpad que devolve um estado fora dos quatro), tirar uma captura, gerar uma versão em tons de cinza com um script temporário no scratchpad (usando `tests/png_reader.py` e `art/build.py`, fora do repositório) e abrir as duas com a ferramenta Read. Esperado: os cinco estados se distinguem só pelo desenho, e as placas continuam legíveis. Depende de T022, T028 e T029.

**Checkpoint**: os cinco estados têm prédio e distinguem-se em cinza. Commits sugeridos: `feat: arte dos estados trabalhando, esperando, sem sinal e desconhecido` (T024 a T028), `test: exige distinção em tons de cinza` (T022, T023), `feat: mostra o prédio de cada estado` (T029).

---

## Phase 5: User Story 3 - Atualização e aviso de conexão como hoje (Priority: P2)

**Goal**: a cidade atualiza sozinha e avisa a perda de conexão exatamente como a tela da feature 002, com o prédio coberto de lona e andaime no lugar do estado enquanto a conexão está perdida.

**Independent Test**: com a cidade aberta, mudar o estado de um projeto e ver só o prédio dele mudar, sem recarregar; parar o servidor e ver o aviso, o desenho de desatualizado em todos os prédios e a palavra `desatualizado`; subir de novo e ver a recuperação sozinha (quickstart, passo 6).

### Tests for User Story 3 (escrever primeiro, devem falhar) ⚠️

- [ ] T031 [P] [US3] Em `tests/test_city_images.py`, acrescentar `stale.png` (48×48) a `EXPECTED_IMAGES`. O teste de distinção em cinza da T022 passa a cobrir os 15 pares entre os seis prédios, sem mudar o limite. Deve falhar antes de T033.
- [ ] T032 [P] [US3] Em `tests/test_web_files.py`, acrescentar (deve falhar antes de T035): `[data-state] .art-state` não é a regra de `stale`, e `.art-stale` tem `background-image: url("img/stale.png")` e o arquivo existe; `.art-stale` começa com `visibility: hidden` e, em `body[data-connection="lost"]`, fica `visibility: visible`, enquanto `.art-state` fica `visibility: hidden` (a camada que não aparece NUNCA usa `display: none`, para a imagem já estar carregada quando o servidor cair, research.md, item 4); nenhuma regra de `.art`, `.art-state` ou `.art-stale` contém `display: none`; a faixa `#connection-banner` continua com `#991b1b` e `#ffffff`. Os testes de texto de `main.js` (`desatualizado`, `Nenhum projeto cadastrado.`) continuam passando.

### Implementation for User Story 3

- [ ] T033 [US3] Desenhar `art/stale.txt` (48×48): a silhueta de um prédio coberta por lona clara listrada (`#e5e7eb` e `#d1d5db`) e andaime, com contorno tracejado, que não se pareça com nenhum dos outros cinco. Rodar `art/build.py`. Depende de T031.
- [ ] T034 [US3] Registrar `stale.png` em `images-licenses.toml`, no mesmo formato da T016. Depende de T033.
- [ ] T035 [US3] Em `src/cidadolandia/web/screen.css`, acrescentar: `.art-stale` com `background-image: url("img/stale.png")` e `visibility: hidden`; em `body[data-connection="lost"]`, `.art-state { visibility: hidden }` e `.art-stale { visibility: visible }`. Comentário em minúsculas explicando o porquê do `visibility` (o servidor fora do ar não serviria a imagem). Depende de T032 e T034.
- [ ] T036 [US3] Rodar `.venv/bin/pytest`, `node --test "tests/js/*.test.js"` (52 devem continuar passando, sem mudança em `state.js` nem `watcher.js`), `ruff check` e `ruff format --check`. Conferir no navegador, com o servidor de teste do scratchpad e o Firefox em modo sem janela, uma captura com a conexão perdida (usar o servidor de teste que responde só o necessário e a página aberta com `data-connection="lost"` aplicado pelo próprio fluxo de falha da consulta). Se não der para provocar a queda no modo sem janela, deixar essa conferência para a verificação manual com você (T043). Depende de T031 e T035.

**Checkpoint**: a cidade funciona por inteiro, com o desenho de desatualizado. Commits sugeridos: `feat: arte do prédio desatualizado` (T033, T034), `test: exige o desenho de desatualizado já carregado` (T031, T032), `feat: troca o desenho do prédio com a conexão perdida` (T035).

---

## Phase 6: User Story 4 - Só observar, só neste computador, com imagens próprias e licenciadas (Priority: P2)

**Goal**: garantir por teste e por documentação que a cidade só observa, só abre no computador, não busca nada fora, e que toda imagem tem licença registrada, sem personagens nem som.

**Independent Test**: conferir o registro de licenças contra os arquivos, abrir a cidade sem internet e recusar uma máquina de fora (quickstart, passo 7).

### Tests for User Story 4 (escrever primeiro) ⚠️

- [ ] T037 [P] [US4] Em `tests/test_image_licenses.py`, acrescentar o teste de completude: o conjunto de `file` do registro é exatamente os oito nomes de `EXPECTED_IMAGES` (`working`, `waiting`, `stopped`, `no_signal`, `unknown`, `stale`, `ground` e `skyline`, todos `.png`), e cada registro tem `license = "CC0-1.0"` (a decisão do mantenedor para a arte; para trocar, muda-se este teste de propósito, em revisão). Este teste falha se faltar ou sobrar um registro.
- [ ] T038 [P] [US4] Em `tests/test_privacy.py`, acrescentar: as respostas de `GET /`, de `GET /screen.css`, de `GET /main.js` e de cada `GET /img/<nome>.png` não contêm a pasta do projeto de teste nem o marcador secreto usado nos outros casos desse arquivo, depois de enviar um evento com esse marcador. Acrescentar também: nenhum PNG de `web/img/` contém `/Users/`, `/home/` nem o nome do usuário da máquina (`getpass.getuser()`) em seus bytes.

### Implementation for User Story 4

- [ ] T039 [US4] Em `CLAUDE.md`: na seção Stack, trocar a frase sobre "TypeScript e PixiJS (proposta...)" por uma que diga que a cidade em pixel art é HTML, CSS e PNG, sem build nem biblioteca; em Comandos, acrescentar `Gerar a arte: .venv/bin/python art/build.py (e --check para conferir que os PNGs batem com as grades)`; em Regras do projeto, acrescentar `Toda imagem de src/cidadolandia/web/img precisa de um registro em images-licenses.toml com origem, autor e licença (MIT ou CC0-1.0)`. Não mudar mais nada.
- [ ] T040 [US4] Em `NOTICE`, acrescentar uma seção curta, em português, dizendo que as imagens de `src/cidadolandia/web/img/` são dedicadas ao domínio público com a licença CC0 1.0 e que o detalhe de cada uma está em `images-licenses.toml`, e que o restante do repositório continua sob a licença MIT do `LICENSE`. Não mudar o texto do spec-kit que já está lá.
- [ ] T041 [US4] Rodar `.venv/bin/pytest` inteiro e conferir que T037 e T038 passam. Conferir também os passos de rede do quickstart que dá para fazer sem navegador: `curl` nas oito imagens (código `200` e `image/png`), com `Host: exemplo.com` (`400`) e na imagem que não existe (`404`), e `lsof -nP -iTCP -sTCP:LISTEN | grep python` mostrando o servidor só em `127.0.0.1`. Depende de T037 a T040.

**Checkpoint**: as regras do projeto estão garantidas por teste. Commits sugeridos: `test: exige os oito registros e a privacidade das imagens` (T037, T038), `docs: registra a arte em CC0 e o comando de arte` (T039, T040).

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: pacote, verificação final e documentação.

- [ ] T042 Conferir o pacote com as imagens: copiar o repositório para uma pasta temporária do scratchpad, construir a roda em ambiente isolado de build (como na feature 002, com `setuptools` baixado só lá, sem mexer no `.venv`) e listar o conteúdo: precisa conter os `web/*.html|css|js` e os oito `web/img/*.png`. Se faltar algum, corrigir o `package-data` e acrescentar o caso ao `tests/test_package_data.py`.
- [ ] T043 Verificação manual com o usuário, no navegador, seguindo [quickstart.md](./quickstart.md) passos 4 a 9 (a arte só se julga olhando): a cena parece uma cidade, o estado se reconhece de relance em cinza, o desenho de desatualizado aparece **com o servidor fora do ar** (o ponto do `visibility`), sem internet a cidade aparece completa, 20 projetos, nome longo, um projeto só, janela estreita, imagem faltando sem ícone quebrado, e com o Claude Code de verdade. Anotar os resultados em `specs/003-pixel-art-city/research.md`, num item novo de verificação (como na feature 002). Se a arte não agradar, voltar à grade, nunca ao teste.
- [ ] T044 Rodar a suíte final e mostrar a saída: `.venv/bin/pytest` (esperado: os 172 de antes mais os novos, todos passando), `node --test "tests/js/*.test.js"` (52), `.venv/bin/ruff check .`, `.venv/bin/ruff format --check .` e `.venv/bin/python art/build.py --check` (sai com 0). Conferir que `git status` não tem nada inesperado (nem `.vscode/`, nem arquivos do scratchpad) e que a CI do GitHub roda os mesmos comandos (`.github/workflows/ci.yml`, sem precisar mudar).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: sem dependências.
- **Foundational (Phase 2)**: depende da Setup. Bloqueia todas as histórias.
- **US1 (Phase 3)**: depende da Foundational. Entrega a cena e o estado `parado`.
- **US2 (Phase 4)**: depende da US1 (usa a paleta, o CSS e a estrutura da página).
- **US3 (Phase 5)**: depende da US1 (estrutura de duas camadas) e se apoia na US2 só no teste de cinza dos 15 pares.
- **US4 (Phase 6)**: depende de US1 a US3 para o teste de completude (T037), mas T038, T039 e T040 podem andar desde a US1.
- **Polish (Phase 7)**: depende de tudo.

### Within Each Story

- Testes escritos primeiro e vistos falhando.
- Arte (grade e PNG) antes do registro, e registro antes do teste de licenças passar.
- CSS depois do HTML e da arte; `main.js` depois do HTML.
- Cada história termina com a suíte inteira passando.

### Parallel Opportunities

- Foundational: T003, T005, T007 e T008 (arquivos de teste diferentes).
- US1: T011, T012, T013 e T014 (arquivos de teste diferentes, ou seções diferentes de arquivos que não conflitam).
- US2: T022 e T023. As artes T024 a T027 são em sequência porque dividem a paleta.
- US3: T031 e T032.
- US4: T037 e T038, e a documentação (T039, T040) em paralelo com os testes.

### Parallel Example: Foundational

```text
T003 tests/test_png_reader.py        T005 tests/test_art_build.py
T007 tests/test_image_licenses.py    T008 tests/test_package_data.py
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Setup e Foundational (T001 a T010).
2. US1 (T011 a T021): a cidade com o estado `parado`.
3. **Parar e validar**: olhar a cena no navegador. Não mesclar nada ainda, porque a conexão perdida só fica completa na US3.

### Incremental Delivery

1. US1: a cena e o estado `parado`.
2. US2: os outros estados e a prova de distinção em cinza.
3. US3: o desenho de desatualizado.
4. US4: licenças, documentação e privacidade.
5. Polish: pacote, verificação manual com você e suíte final. Só então abrir o PR, para a sua revisão (princípio V).

## Notes

- **A arte é feita por mim e julgada por você.** O teste de cinza garante que os desenhos são diferentes, não que são bonitos nem que se reconhecem de relance. Isso só se confere olhando (T030 e T043).
- Cada tarefa de arte termina com o PNG gerado e com a conferência visual do preview ampliado. Os previews vão para uma pasta temporária e nunca entram no repositório.
- O `main.js` não tem teste automático, como na feature 002. O que ele cria é coberto por varredura (T014, item e) e pela verificação no navegador (T021, T036 e T043).
