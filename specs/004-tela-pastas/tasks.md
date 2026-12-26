---

description: "Lista de tarefas: tela de pastas"
---

# Tasks: Tela de pastas

**Input**: documentos de design em `specs/004-tela-pastas/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/folder-screen.md](./contracts/folder-screen.md), [test-changes.md](./test-changes.md), [quickstart.md](./quickstart.md)

**Tests**: obrigatórios. A constituição (princípio I) exige teste em toda feature. Em cada história, os testes são escritos antes da implementação e DEVEM falhar primeiro. Testes de Python rodam com `.venv/bin/pytest` e os da lógica da tela com `node --test "tests/js/*.test.js"`. Ponto de partida medido em 2026-12-26: `pytest` 304 passam, `node --test` 52 passam.

**Organization**: tarefas agrupadas por história de usuário (US1 a US6 da spec). A tela é uma página só, então as histórias mexem nos mesmos arquivos (`index.html`, `main.js`, `state.js`, `screen.css`). Por isso só há `[P]` entre arquivos diferentes, e as histórias são feitas na ordem. Dois grupos de commits: a tela nova (fases 1 a 8) e, separada, a remoção do pixel art (fase 9).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência de tarefa incompleta)
- **[Story]**: história da spec (US1 a US6)
- Todos os caminhos são relativos à raiz do repositório
- Comandos usam o ambiente virtual: `.venv/bin/pytest`, `.venv/bin/ruff`
- Nenhuma dependência nova (Python nem npm). Não criar `package.json`. Não mudar nada em `src/cidadolandia/*.py`.
- Comentários em código, CSS, HTML, TOML e Python só com letras minúsculas, e só o porquê do que não for óbvio. Código em inglês, textos da tela em português.
- **Regra dos testes trocados** ([test-changes.md](./test-changes.md)): nenhum teste sai sem o equivalente ao lado, e nenhuma verificação fica mais fraca. Quando o limite de um teste não passar, muda-se o desenho ou a cor, nunca o limite: contraste do texto 7, cor contra o fundo 3, distância entre cores 12, silhueta 20% das células, ícone ocupa um quarto da grade.
- **Regra da tela**: o JavaScript só escreve atributos, classes e texto (e o `setItem` do mapa de cores). Nunca `style`, `innerHTML`, `createElementNS`, `console.`, `fetch` além do `/state`. Sem animação, `transition`, `url()` no CSS nem arquivo de imagem novo.
- Commits: uma linha de até uns 50 caracteres, um por mudança lógica, com prefixo `feat`, `fix`, `test`, `refactor`, `docs` ou `chore`, sem `Co-Authored-By` nem link de sessão. Os pontos de commit sugeridos aparecem em cada checkpoint, e cada commit deixa os testes verdes.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: partir de um ponto conhecido

- [X] T001 Conferir o ponto de partida: `git branch --show-current` deve mostrar `feature/tela-pastas`. Rodar `.venv/bin/pytest` (esperado 304 passam), `node --test "tests/js/*.test.js"` (52), `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .` e anotar que passam antes de qualquer mudança. Se algo falhar, parar e avisar, sem tentar consertar nesta feature.
- [X] T002 Commitar os documentos da feature: `git add specs/004-tela-pastas` e `git commit -m "docs: especifica e planeja a tela de pastas"`. Não adicionar `.vscode/`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: trocar a cidade pelo esqueleto da tela de pastas, de uma vez, porque a página é uma só e o CSS novo derruba os testes antigos da cidade. Ao fim, a tela já mostra uma pasta por projeto, com nome, selo de estado (ícone e texto), aviso de conexão e marca de desatualizado, ainda sem cor própria, sem contagem e sem destaque. Inclui o sprite de ícones e o leitor de SVG dos testes, porque o modelo da pasta usa os ícones e dois testes antigos (os de arte por estado) só podem sair junto com os equivalentes.

**⚠️ CRITICAL**: nenhuma história começa antes desta fase.

### Tests (escrever antes, devem falhar)

- [X] T003 [P] Escrever `tests/test_svg_reader.py` com os testes de [test-changes.md](./test-changes.md), seção `test_svg_reader.py`: retângulo cheio cobre as células que contém; círculo cheio cobre área redonda e anel (`fill="none"` com `stroke-width`) cobre só a borda; linha com `stroke-width` cobre as células perto dela; caminho de polígono (`M`, `L`, `H`, `V`, `Z` absolutos) cobre o interior, e com `fill-rule="evenodd"` um buraco fica vazio; curva (`C`, `Q`, `A`) ou elemento desconhecido é recusado com `ValueError` que diz qual; o mesmo símbolo dá sempre a mesma grade; símbolo que não existe é erro claro. Mais os três testes de `silhouette_difference` que saem do antigo `test_city_images.py`: figuras idênticas não contam como diferentes, mesma silhueta não conta, silhueta diferente conta. Deve falhar porque `tests/svg_reader.py` não existe.
- [X] T004 Implementar `tests/svg_reader.py`, só com a biblioteca padrão (`re`, `xml.etree` ou `html.parser`), com `rasterize_symbol(html_text, symbol_id, size=16)` que devolve uma grade de booleanos (amostra no centro de cada célula, `viewBox="0 0 16 16"`) e `silhouette_difference(first, second)` que devolve a fração de células diferentes. Nenhum outro elemento além de `circle`, `rect`, `line` e `path` de polígono. Fazer T003 passar.
- [X] T005 Em `tests/test_web_files.py`, trocar os testes do esqueleto, mantendo o que não muda e seguindo [test-changes.md](./test-changes.md): (a) `test_root_serves_the_page` passa a exigir `<ul id="folders"` e `<template id="folder-template"`, mantendo `lang`, `title`, `data:`, ausência de ícone e `role="alert"`; (b) `test_the_city_is_a_wrapping_grid_of_buildings` vira `test_the_folders_are_a_wrapping_grid` (`#folders` com `display: grid` e `auto-fill`); (c) `test_the_main_script_builds_the_structure_of_the_contract` passa a procurar `getElementById("folders")`, `getElementById("folder-template")`, `"data-name"`, `"data-state"`, `"folder-name"`, `"badge-label"`, e continua exigindo `"blocks" not in main`; (d) `test_the_main_script_has_the_texts_of_the_blocks` vira `test_the_main_script_has_the_texts_of_the_folders` (`desatualizado` e `Nenhum projeto cadastrado.`); (e) `test_a_stale_plate_has_its_own_look_apart_from_the_four_states` vira `test_a_stale_folder_has_its_own_look_apart_from_the_states` na regra de `[data-connection="lost"] .folder` (com `dashed`, `#e5e7eb`, sem as cores `FOUR_STATE_COLORS`), mais a checagem de que nenhuma regra de `data-state` usa `dashed`; (f) novo `test_with_a_lost_connection_the_folders_and_the_counts_are_marked_stale` (regra de `body[data-connection="lost"]` para `.folder` e `.stale-tag`, e `.stale-tag` com `display: none` fora disso, o que o teste existente já cobre). Rodar e ver falhar.
- [X] T006 Em `tests/test_web_files.py`, acrescentar os testes novos do esqueleto: `test_the_css_has_no_scenery_and_no_image` (sem `url(`, `background-image`, `image-rendering`, `@import`), `test_the_page_shows_no_scenery_no_characters_and_no_pixel_art_words` (nenhuma das palavras `skyline`, `building`, `lot`, `plate`, `pixel`, como palavra inteira, nos arquivos html, css e js da tela), `test_the_sheet_and_the_badge_are_legible_and_wrap_long_names` (contraste ≥ 7 de `#111827` sobre `#ffffff` para o nome e o selo, `overflow-wrap: anywhere` e `min-height` na folha `.sheet`), `test_each_state_has_its_own_icon_symbol_in_the_sprite` (`icon-working`, `icon-waiting`, `icon-stopped`, `icon-no_signal`, `icon-unknown` em `index.html`, e `#icon-` no `main.js`), `test_the_icons_are_inline_in_the_page_so_they_are_loaded_before_the_connection_drops` (todo `<use>` do HTML e do JS aponta para `#icon-…`, nunca para arquivo) e, parametrizados pelos 10 pares dos cinco estados, `test_each_pair_of_icons_is_told_apart_by_silhouette` (diferença ≥ 20% das células, usando `tests/svg_reader.py`). Acrescentar `test_the_icons_are_silhouettes_of_one_color_that_fill_a_quarter_of_the_frame` (cada ícone cobre ≥ 25% da grade 16×16, e só tem `currentColor` ou nenhum `fill` de cor). Rodar e ver falhar.
- [X] T007 Em `tests/test_web_files.py`, apagar os testes cujo assunto acaba e que já têm o equivalente novo escrito em T005 e T006, conforme a tabela "Sai (assunto removido)" de [test-changes.md](./test-changes.md): `test_each_state_with_art_points_to_its_own_image_that_exists`, `test_the_five_states_use_five_different_images`, `test_each_lot_stands_on_a_repeating_sidewalk_and_the_sky_has_a_repeating_skyline`, `test_the_art_is_shown_at_whole_multiples_of_its_pixels_without_blurring`, `test_the_plate_is_legible_and_wraps_long_names`, `test_every_image_the_css_uses_is_a_local_png_that_exists`, `test_the_stale_art_has_its_own_image_that_exists_and_is_not_a_state_image`, `test_with_a_lost_connection_the_stale_art_replaces_the_state_art`, `test_the_hidden_art_layer_is_never_display_none_so_the_image_is_already_loaded`. Antes de apagar cada um, conferir no arquivo que o equivalente existe. Também tirar `STATES_WITH_ART` e o que ficar sem uso, mantendo `FOUR_STATE_COLORS` e `contrast_ratio`.

### Implementation

- [X] T008 Reescrever `src/cidadolandia/web/index.html` conforme o [contrato](./contracts/folder-screen.md): `lang="pt-BR"`, título "Cidadolândia", o `<svg class="sprite" width="0" height="0" aria-hidden="true" focusable="false">` com os cinco `<symbol>` (`icon-working` triângulo de "tocar", `icon-waiting` balão com exclamação, `icon-stopped` duas barras de pausa, `icon-no_signal` círculo com risco diagonal, `icon-unknown` interrogação), todos com `viewBox="0 0 16 16"`, `fill="currentColor"`, e só `circle`, `rect`, `line` e polígonos `M L H V Z` absolutos. Depois `<h1>`, `#connection-banner` (`role="alert"`, `hidden`, texto "Sem conexão com o servidor. Tentando reconectar…"), `#status-message` ("Conectando ao servidor…"), `<ul id="folders">` e o `<template id="folder-template">` com `li.folder[tabindex="0"] > span.sheet > (span.folder-name, span.badge > (svg.icon[aria-hidden, focusable="false"] > use[href="#icon-unknown"], span.badge-label), span.stale-tag "desatualizado")`. Sem `style=`, sem `<script>` inline, sem `<button>`, `<input>`, `<form>`, `<textarea>`, `<select>` nem `<a `. Ainda sem `#counts` (US4).
- [X] T009 Reescrever `src/cidadolandia/web/screen.css` do zero, sem nenhum `url()`: `[hidden]`; `body` (fundo `#f3f4f6`, texto `#111827`, `system-ui`); `#folders` em grade `display: grid` com `repeat(auto-fill, minmax(…))`; `.folder` com aba (`::before`) e corpo em `--folder` (padrão neutro `#6b7280` até a US1), borda de 1 px, tamanho mínimo fixo; `.sheet` com fundo `#ffffff`, texto `#111827`, `overflow-wrap: anywhere` e `min-height`; `.badge` e `.icon`; `#connection-banner` (sticky, `#991b1b` e `#ffffff`, como hoje); `body[data-connection="lost"] .folder` com borda tracejada `#e5e7eb`; `.stale-tag` com `display: none` e `display: inline` com a conexão perdida. Sem `@keyframes`, `animation` nem `transition`. Comentários em minúsculas.
- [X] T010 Reescrever `src/cidadolandia/web/main.js` para montar cada pasta clonando `#folder-template`: `data-name`, `data-state`, texto do nome e do `.badge-label` (o `label` do servidor), e `setAttribute("href", "#icon-" + estado)` no `<use>`. Manter `planUpdate`, `arrange`, `render`, `showStatusMessage`, `setConnection`, `fetchSnapshot` e o `visibilitychange` como estão (só os nomes `building` viram `folder`), e o `fetch("/state", { cache: "no-store", signal })` idêntico. Só alterar a pasta que mudou, e nunca recriar nem mover uma pasta já no lugar.
- [X] T011 Rodar `.venv/bin/pytest`, `node --test "tests/js/*.test.js"`, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .`. Esperado: tudo passa (o `art/`, as imagens e os testes delas ainda existem e passam, porque a remoção é a fase 9). Mostrar o resultado.

**Checkpoint**: a tela de pastas existe e o pixel art não aparece mais. Commits sugeridos: `test: troca os testes da cidade pelos das pastas`, `feat: troca a cidade por pastas`.

---

## Phase 3: User Story 1 - Ver cada projeto como uma pasta com cor própria (Priority: P1) 🎯 MVP

**Goal**: cada projeto tem uma cor da paleta, estável e distinta até 12 projetos, guardada no navegador.

**Independent Test**: cadastrar 12 projetos, anotar as cores, reiniciar o servidor e recarregar, e ver as mesmas cores; acrescentar um 13º sem que nenhum dos 12 mude.

### Tests for User Story 1 (escrever antes, devem falhar) ⚠️

- [X] T012 [P] [US1] Em `tests/js/state.test.js`, acrescentar os testes de `assignColors` e do hash de [test-changes.md](./test-changes.md), importando `assignColors` e `colorHash` de `state.js`: cor de 0 a 11 para todo nome; quem já tem cor não muda quando outro nome entra ou sai; projeto novo recebe a primeira cor livre a partir da que o hash indica; sem mapa guardado a ordem dos nomes não importa e o mesmo conjunto dá o mesmo resultado; até 12 nomes, todas distintas (incluindo um conjunto de 12 nomes cujo hash cai no mesmo módulo); da 13ª em diante pode repetir sem mudar quem já tinha cor; nomes que saíram da lista são descartados; duplicata de uma lista longa que encolhe para 12 ou menos é desfeita, só a de menor `(hash, nome)` mantém; entrada guardada que não é inteiro de 0 a 11 é ignorada; nomes `__proto__`, vazio e com acento funcionam; valores exatos de `colorHash` para três ou quatro nomes fixos. Calcular esses valores esperados **antes**, de fora do código novo (por exemplo com um `python3 -c` de FNV-1a de 32 bits sobre `ord` de cada caractere), para o teste não ser circular. Rodar e ver falhar.
- [X] T013 [P] [US1] Criar `tests/js/colors.test.js` com os testes da seção `colors.test.js` de [test-changes.md](./test-changes.md), usando um `storage` falso (objeto com `getItem` e `setItem`): ida e volta; `null` dá mapa vazio; `getItem` que lança dá mapa vazio; valor ausente, JSON inválido, lista ou texto dão mapa vazio; entrada com índice que não é inteiro de 0 a 11, ou nome que não é texto, é descartada; `saveColors` devolve `false` e não lança quando `setItem` lança; `saveColors` grava uma chave só, `cidadolandia.cores`, e só nomes com números. Rodar e ver falhar (o módulo não existe).
- [X] T014 [US1] Em `tests/test_web_files.py`: (a) `SCRIPTS` ganha `colors.js`; (b) `test_the_scripts_use_no_other_way_to_talk_to_the_network_or_to_store_things` tira só `"localStorage"` da lista e acrescenta `indexedDB`, `caches.` e `navigator.storage`; (c) novo `test_local_storage_is_only_used_by_the_color_scripts` (`localStorage` só em `colors.js` e `main.js`, nunca em `state.js` nem `watcher.js`); (d) novo `test_the_color_map_uses_one_key_and_only_get_item_and_set_item` (em `colors.js`, a chave `"cidadolandia.cores"` é a única, só `getItem` e `setItem`, nunca `removeItem`, `clear` nem `key(`, e cada acesso está dentro de `try`); (e) novo `test_the_palette_has_12_colors_that_stand_out_from_the_page_and_from_each_other` (12 regras `[data-color="0"]` a `"11"` com `--folder`, contraste ≥ 3 com `#f3f4f6`, distância CIE76 ≥ 12 entre qualquer par); (f) novo `test_the_folder_color_never_depends_on_the_state` (nenhuma regra com `data-state` define `--folder` nem o fundo do corpo); (g) `test_the_main_script_builds_the_structure_of_the_contract` também procura `"data-color"`, `loadSavedColors` e `saveColors`. Rodar e ver falhar.

### Implementation for User Story 1

- [X] T015 [US1] Em `src/cidadolandia/web/state.js`, acrescentar `colorHash(name)` (FNV-1a de 32 bits, `Math.imul`, sem sinal) e `assignColors(names, saved)` exatamente como em [data-model.md](./data-model.md), seção `assignColors`: manter quem está em `saved` com índice inteiro de 0 a 11, descartar quem saiu, com 12 nomes ou menos desfazer duplicata (fica quem tem menor `(hash, nome)`), e dar aos novos, em ordem de `(hash, nome)`, `hash % 12` ou a próxima cor livre com volta ao começo, repetindo `hash % 12` se as 12 estão em uso. Devolve um `Map`. Fazer T012 passar.
- [X] T016 [US1] Criar `src/cidadolandia/web/colors.js` com `loadSavedColors(storage)` e `saveColors(storage, colors)` conforme [data-model.md](./data-model.md), seção `ColorMap`: chave `"cidadolandia.cores"`, JSON `{ nome: índice }`, `getItem` e `setItem` cada um em `try`; leitura devolve `Map` vazio em qualquer falha e descarta entradas inválidas; gravação devolve `true` ou `false` em vez de lançar, com um comentário em minúsculas dizendo por que a tela não mostra nada quando o navegador não guarda. Fazer T013 passar.
- [X] T017 [US1] Em `src/cidadolandia/web/screen.css`, acrescentar as 12 regras `[data-color="0"]` a `[data-color="11"]` com `--folder` nas cores, nesta ordem: `#b91c1c`, `#c2410c`, `#a16207`, `#4d7c0f`, `#15803d`, `#0f766e`, `#0e7490`, `#1d4ed8`, `#4338ca`, `#7e22ce`, `#a21caf`, `#be185d`. A cor pinta só o corpo e a aba da pasta, nunca o nome nem o selo. Rodar o teste de T014 (e) e, se um limite não passar, trocar a cor, nunca o limite.
- [X] T018 [US1] Em `src/cidadolandia/web/main.js`: ao abrir, ler o mapa com `loadSavedColors(window.localStorage)` dentro de `try` (acessar `window.localStorage` também pode lançar), e sempre que o conjunto de nomes mudar, ler de novo, chamar `assignColors(nomes, mapa)`, escrever `data-color` só nas pastas cujo índice mudou, e chamar `saveColors` só se o mapa mudou. Se a leitura ou a gravação falhar, seguir com o mapa só em memória, sem mostrar nada. Fazer T014 passar.
- [X] T019 [US1] Rodar `.venv/bin/pytest`, `node --test "tests/js/*.test.js"`, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .`. Esperado: tudo passa. Mostrar o resultado.

**Checkpoint**: a tela mostra uma pasta por projeto, cada uma com a sua cor estável. Commits sugeridos: `test: cobre a escolha e a guarda das cores`, `feat: dá a cada projeto uma cor estável`.

---

## Phase 4: User Story 2 - Ler o estado num selo com ícone e texto (Priority: P1)

**Goal**: o estado nunca depende da cor da pasta: o selo é igual em todas as pastas e se lê pelo ícone e pelo texto.

**Independent Test**: converter uma captura para tons de cinza e ver que os estados se distinguem pelo selo, com o texto legível sobre qualquer cor de pasta.

### Tests for User Story 2 (escrever antes, devem falhar) ⚠️

- [X] T020 [US2] Em `tests/test_web_files.py`, acrescentar `test_the_badge_is_the_same_for_every_folder_color` (nenhuma regra com `data-color` define `background`, `color` ou `border` do `.badge`, `.sheet` ou `.folder-name`) e `test_the_badge_text_is_legible_on_the_sheet` (contraste ≥ 7 do texto do `.badge` com o fundo da `.sheet`, lidos do CSS). Em `tests/js/state.test.js`, conferir que já existe um teste de `planUpdate` com estado desconhecido virando `{ state: "unknown", label: "desconhecido" }` e outro para `no_signal`; se faltar algum, acrescentar. Rodar e ver falhar o que for novo.

### Implementation for User Story 2

- [X] T021 [US2] Em `src/cidadolandia/web/screen.css`, fechar o selo: `.badge` com borda e texto `#111827` sobre a folha branca, ícone em `currentColor`, igual em todas as pastas (nada do selo depende de `data-color`). Conferir no `main.js` que o texto do selo vem do `label` do servidor e, para `unknown`, de "desconhecido", e que o `<use>` leva `#icon-<estado>` para os cinco estados. Fazer T020 passar.
- [X] T022 [US2] Rodar `.venv/bin/pytest`, `node --test "tests/js/*.test.js"`, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .`. Esperado: tudo passa. Mostrar o resultado.

**Checkpoint**: a história funciona sozinha. A verificação em tons de cinza no navegador fica para a fase 8. Commit sugerido: `feat: deixa o selo igual em toda pasta`.

---

## Phase 5: User Story 3 - Notar quem está esperando por mim (Priority: P1)

**Goal**: a pasta de quem espera se destaca sem depender da cor, sem movimento e sem trocar de lugar.

**Independent Test**: com vários projetos, passar um para "esperando você" e ver o destaque aparecer nele sem nenhuma pasta mudar de posição, e sumir quando ele sai do estado.

### Tests for User Story 3 (escrever antes, devem falhar) ⚠️

- [X] T023 [US3] Em `tests/test_web_files.py`, acrescentar `test_the_waiting_folder_is_highlighted_without_using_color_alone_or_motion`: a regra de `.folder[data-state="waiting"]` tem `border-width` de 4 px e as demais pastas 1 px, a regra do `.badge` de `waiting` inverte o fundo (`#111827`) e o texto (`#ffffff`) com contraste ≥ 7, e nenhuma dessas regras tem `animation` nem `transition`. Em `tests/js/state.test.js`, o teste existente "planUpdate updates only the block whose state changed" já prova que a ordem não muda quando um projeto passa para `waiting`; conferir que ele continua cobrindo a ordem e, se não, acrescentar um caso com três projetos. Rodar e ver falhar o novo.

### Implementation for User Story 3

- [X] T024 [US3] Em `src/cidadolandia/web/screen.css`, acrescentar o destaque: `.folder[data-state="waiting"]` com borda de 4 px sólida em `#111827` e `.folder[data-state="waiting"] .badge` invertido (`#111827` e `#ffffff`). Nenhuma mudança no `main.js`, porque o `data-state` já é escrito e o destaque some sozinho quando ele muda. Fazer T023 passar.
- [X] T025 [US3] Rodar `.venv/bin/pytest`, `node --test "tests/js/*.test.js"`, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .`. Esperado: tudo passa. Mostrar o resultado.

**Checkpoint**: as três histórias P1 estão prontas. Commit sugerido: `feat: destaca a pasta de quem espera`.

---

## Phase 6: User Story 4 - Ver no topo quantos projetos há em cada estado (Priority: P2)

**Goal**: a faixa do topo mostra um número por estado, que bate com as pastas e soma o total.

**Independent Test**: cadastrar projetos em estados variados, ver os números baterem com as pastas, e ver dois números mudarem quando um projeto muda de estado.

### Tests for User Story 4 (escrever antes, devem falhar) ⚠️

- [X] T026 [P] [US4] Em `tests/js/state.test.js`, acrescentar os testes de `countByState` de [test-changes.md](./test-changes.md): todo projeto cai em exatamente um dos cinco (`working`, `waiting`, `stopped`, `no_signal`, `unknown`) e a soma é o total; estado desconhecido conta em `unknown`; lista vazia dá cinco zeros. Rodar e ver falhar.
- [X] T027 [US4] Em `tests/test_web_files.py`: (a) `test_root_serves_the_page` passa a exigir também `<ul id="counts"`, com `aria-label="Projetos por estado"` e `hidden`; (b) `test_the_count_labels_match_the_ones_the_server_sends` (os textos dos quatro primeiros itens de `#counts` no HTML são iguais aos de `display.LABELS`, na mesma ordem, e o quinto é "desconhecido", com `hidden`); (c) `test_the_main_script_builds_the_structure_of_the_contract` também procura `getElementById("counts")` e `"count-number"`; (d) `test_a_stale_folder_has_its_own_look_apart_from_the_states` passa a olhar também `[data-connection="lost"] #counts`. Rodar e ver falhar.

### Implementation for User Story 4

- [X] T028 [US4] Em `src/cidadolandia/web/state.js`, acrescentar `countByState(projects)` conforme [data-model.md](./data-model.md), seção `StateCount`. Fazer T026 passar.
- [X] T029 [US4] Em `src/cidadolandia/web/index.html`, acrescentar dentro do `<header>`, depois do `<h1>`, o `<ul id="counts" aria-label="Projetos por estado" hidden>` com cinco `<li class="count" data-state="…">`, cada um com `<svg class="icon" aria-hidden="true" focusable="false"><use href="#icon-…"/></svg>`, `<span class="count-label">` com o texto do estado ("trabalhando", "esperando você", "parado", "sem sinal", "desconhecido") e `<span class="count-number">0</span>`. O quinto fica com `hidden`.
- [X] T030 [US4] Em `src/cidadolandia/web/screen.css`, estilizar `#counts` (uma faixa em linha, que quebra em janelas estreitas) e `.count`, e dar a `body[data-connection="lost"] #counts` o mesmo contorno tracejado das pastas.
- [X] T031 [US4] Em `src/cidadolandia/web/main.js`, a cada resposta do servidor: calcular `countByState`, escrever o texto de cada `.count-number`, mostrar o item "desconhecido" só quando for maior que zero, e tirar o `hidden` de `#counts` só depois da primeira resposta (antes disso, e sem projetos, a faixa fica escondida). Fazer T027 passar.
- [X] T032 [US4] Rodar `.venv/bin/pytest`, `node --test "tests/js/*.test.js"`, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .`. Esperado: tudo passa. Mostrar o resultado.

**Checkpoint**: a tela tem a contagem. Commits sugeridos: `test: cobre a contagem por estado`, `feat: mostra a contagem por estado no topo`.

---

## Phase 7: User Story 5 - Ler 12 projetos e usar só o teclado (Priority: P2)

**Goal**: 12 pastas legíveis numa janela de 1280×720 sem rolagem, alcançáveis pelo teclado com foco visível, sem perder o foco nas atualizações.

**Independent Test**: com 12 projetos, ver todas as pastas inteiras; percorrer todas com Tab, ver o foco em cada uma e conferir que ele não sai quando um estado muda.

### Tests for User Story 5 (escrever antes, devem falhar) ⚠️

- [X] T033 [US5] Em `tests/test_web_files.py`, acrescentar `test_every_folder_can_be_reached_by_the_keyboard` (o template tem `tabindex="0"` e nenhum arquivo da tela tem `tabindex` positivo), `test_the_folder_has_a_visible_focus_ring_apart_from_the_waiting_border` (`.folder:focus-visible` com `outline` de 3 px em `#2563eb` e `outline-offset` de 4 px, e esse seletor sem `border`), `test_the_main_script_never_recreates_a_folder_that_only_changed_state` (em `main.js`, a criação da pasta só acontece a partir de `plan.create`, e a mudança de estado só escreve atributos e texto na pasta que existe) e `test_the_folders_fit_twelve_in_a_1280_wide_window` (do CSS: a largura mínima de `minmax(…)` ≤ 14rem, o espaço entre pastas e o `min-height` somados deixam 12 pastas em até 3 linhas de 5 colunas dentro de 720 px com o cabeçalho; mostrar a conta no teste). Rodar e ver falhar o que for novo.

### Implementation for User Story 5

- [X] T034 [US5] Em `src/cidadolandia/web/screen.css`, acrescentar `.folder:focus-visible` (anel de 3 px sólido em `#2563eb`, `outline-offset: 4px`) e ajustar `minmax(…)` da grade, o `gap` e o `min-height` da pasta para o teste de 12 pastas passar, sem `transition` nem `animation`. Confirmar que um nome longo quebra dentro da folha sem esticar a pasta. Fazer T033 passar.
- [X] T035 [US5] Rodar `.venv/bin/pytest`, `node --test "tests/js/*.test.js"`, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .`. Esperado: tudo passa. Mostrar o resultado.

**Checkpoint**: a verificação de 12 projetos e de teclado no navegador fica para a fase 8. Commit sugerido: `feat: mostra o foco do teclado nas pastas`.

---

## Phase 8: User Story 6 - Atualização, conexão e regras como hoje, sem cenário (Priority: P2)

**Goal**: nada do que já funcionava piora: atualização, aviso de conexão, só observar, só local, sem internet.

**Independent Test**: seguir os passos 8 a 10 do [quickstart](./quickstart.md) com o servidor real.

### Tests for User Story 6 (escrever antes, devem falhar) ⚠️

- [X] T036 [US6] Em `tests/test_privacy.py`, acrescentar `"/colors.js"` à lista `paths` do teste `test_the_state_and_the_page_never_show_the_marker_or_the_project_folder`, sem tirar mais nada (as imagens saem na fase 9). Em `tests/test_web_files.py`, acrescentar `test_with_a_lost_connection_the_folders_and_the_counts_are_marked_stale` (junta o que T005 (f) e T027 (d) já olham, mais o aviso `#connection-banner` sem `hidden` no CSS da conexão perdida) e conferir que continuam passando, sem mudança, `test_the_page_has_no_controls_to_send_anything`, `test_nothing_in_the_page_points_to_an_outside_address`, `test_the_scripts_only_make_one_get_to_state`, `test_nothing_in_the_page_moves_or_makes_sound`, `test_root_refuses_a_host_that_is_not_local` e `test_root_does_not_accept_post`. Rodar e ver falhar só o que for novo.

### Implementation for User Story 6

- [X] T037 [US6] Se T036 achar algo faltando, corrigir em `src/cidadolandia/web/screen.css` ou `src/cidadolandia/web/main.js`; senão, anotar que não houve mudança. Fazer T036 passar.
- [X] T038 [US6] Rodar `.venv/bin/pytest`, `node --test "tests/js/*.test.js"`, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .`. Esperado: tudo passa. Mostrar o resultado.
- [X] T039 [US6] Verificação no navegador, seguindo o [quickstart](./quickstart.md) passos 3 a 10, com 12 projetos em `cidadolandia.toml` e `silence_seconds = 10`, no servidor real (`.venv/bin/python -m cidadolandia --config cidadolandia.toml`) e num navegador no mesmo computador. Registrar no fim de `specs/004-tela-pastas/quickstart.md`, seção "Resultado", a data e o que viu em cada passo, no estilo das verificações das features 002 e 003. O que o ambiente não deixar fazer (tons de cinza, leitor de tela, navegador anônimo, desligar a rede) se registra como **não verificado**, e não se marca como feito. Parar o servidor ao terminar. Se algo falhar, voltar à tarefa da história responsável e abrir uma tarefa de correção, com teste, antes de seguir.

**Checkpoint**: a tela nova está pronta. Commits sugeridos: `test: cobre a privacidade do script das cores`, `docs: registra a verificação da tela de pastas`.

---

## Phase 9: Remoção do pixel art (commit separado)

**Purpose**: tirar do projeto o que sobrou da cidade, **em commits separados dos da tela nova**, conforme [plan.md](./plan.md), seção "Ordem do trabalho e commits". Só arquivos versionados no git. Mensagens curtas, sem co-autor.

- [X] T040 Conferir antes de apagar: rodar `git ls-files art src/cidadolandia/web/img tests/test_art_build.py tests/test_city_images.py tests/test_png_reader.py tests/png_reader.py` (esperado 10 + 8 + 4 = 22 arquivos) e `git status --short art src/cidadolandia/web/img tests` (esperado: nada solto nessas pastas, fora `__pycache__`). **Se algum arquivo a apagar não estiver versionado, parar e avisar antes de continuar.**
- [X] T041 Em `tests/test_web_files.py`, acrescentar `test_web_has_no_image_file` (nenhum arquivo em `src/cidadolandia/web/` com sufixo `.png`, `.svg`, `.jpg`, `.jpeg`, `.gif`, `.webp` ou `.ico`, e nenhuma pasta `img`). Em `tests/test_image_licenses.py`, trocar `test_the_repository_registry_lists_exactly_the_expected_images_under_cc0` (e o `from test_city_images import EXPECTED_IMAGES`) por `test_the_repository_registry_is_empty_because_the_screen_uses_no_image_file` (registro sem nenhuma entrada `[[image]]`, e `web/` sem arquivo de imagem). Em `tests/test_package_data.py`, apagar `test_the_package_data_covers_the_images_folder`, cujo equivalente é o `test_web_has_no_image_file`. Em `tests/test_privacy.py`, tirar `image_paths` e a conferência dos bytes das imagens, deixando o resto igual. Rodar e ver falhar `test_web_has_no_image_file` e o do registro vazio.
- [X] T042 Apagar, com `git rm`: `art/` inteira, `src/cidadolandia/web/img/` inteira, `tests/test_art_build.py`, `tests/test_city_images.py`, `tests/test_png_reader.py` e `tests/png_reader.py`. Esvaziar `images-licenses.toml`, deixando só um comentário em minúsculas explicando que a tela não usa arquivo de imagem e que qualquer imagem nova precisa de registro com origem, autor e licença `MIT` ou `CC0-1.0`. Em `pyproject.toml`, trocar `cidadolandia = ["web/*", "web/img/*"]` por `cidadolandia = ["web/*"]`. Fazer T041 passar.
- [X] T043 No `NOTICE`, tirar só o parágrafo "As imagens de src/cidadolandia/web/img/ são dedicadas ao domínio público…". No `CLAUDE.md`, tirar só o que fala da arte: a linha "Gerar a arte" de Comandos (com a continuação), o parágrafo "A tela antiga era uma cidade em pixel art…" do Stack e a frase "A arte é CC0." da regra de imagens. A regra de que toda imagem precisa de registro em `images-licenses.toml` com licença `MIT` ou `CC0-1.0` fica. Em `specs/003-pixel-art-city/spec.md`, trocar o `**Status**: Draft` por `**Status**: Substituída pela feature 004 (specs/004-tela-pastas)`.
- [X] T044 Rodar `.venv/bin/pytest`, `node --test "tests/js/*.test.js"`, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .`, e `git grep -n -i "pixel\|skyline\|prédio\|art/build\|web/img" -- . ':!specs' ':!.specify' ':!.claude'`. Esperado: tudo passa, e o `grep` não acha nada fora do `images-licenses.toml` (que cita `web/img` no comentário da regra) e dos comentários de `tests/test_image_licenses.py`. Mostrar o resultado.

**Checkpoint**: o pixel art saiu. Commits sugeridos, nesta ordem: `test: troca os testes das imagens da cidade`, `chore: remove o pixel art`, `docs: tira a arte do NOTICE e do CLAUDE.md`.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T045 [P] Reler `specs/004-tela-pastas/spec.md`, `plan.md` e `contracts/folder-screen.md` contra o que ficou no código e anotar qualquer diferença. Se houver, corrigir o documento ou abrir uma tarefa de correção com teste, e dizer qual.
- [ ] T046 Rodar de novo `.venv/bin/pytest`, `node --test "tests/js/*.test.js"`, `.venv/bin/ruff check .` e `.venv/bin/ruff format --check .` na ponta final, com contagem de testes comparada à de T001 (o `pytest` cai pelos testes removidos, o `node` sobe). Mostrar o resultado.
- [ ] T047 Marcar as tarefas feitas neste arquivo e commitar o que sobrar com `docs: marca a tela de pastas como feita`. Não abrir pull request nem fazer push sem você pedir.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: sem dependência.
- **Phase 2 (Foundational)**: depende da fase 1. **Bloqueia todas as histórias.**
- **Phases 3 a 8 (US1 a US6)**: dependem da fase 2 e vão na ordem, porque mexem nos mesmos arquivos. US2 depende da paleta da US1 (o teste de selo igual em toda cor). US6 por último, porque a verificação no navegador cobre tudo.
- **Phase 9 (Remoção)**: depende de todas as anteriores, e fica em commits separados. Só depois de a fase 8 estar verde, porque o CSS novo já não usa nenhuma imagem.
- **Phase 10 (Polish)**: depende da fase 9.

### Within Each User Story

- Testes primeiro, vistos falhando, depois a implementação, depois a rodada completa de testes.
- Dentro de `tests/test_web_files.py` as tarefas são sequenciais, porque é um arquivo só.

### Parallel Opportunities

- T003 `[P]` (arquivo novo `tests/test_svg_reader.py`) pode ser escrito junto com T001 e T002, e T004 depende dele.
- T012 `[P]` (`tests/js/state.test.js`) e T013 `[P]` (`tests/js/colors.test.js`) rodam juntos, em arquivos diferentes.
- T026 `[P]` (`tests/js/state.test.js`) é independente de T027 (`tests/test_web_files.py`), mas T012 e T026 mexem no mesmo arquivo e não rodam juntos.
- T045 `[P]` é só leitura.

### Parallel Example: User Story 1

```text
Juntas:  T012 (tests/js/state.test.js)  +  T013 (tests/js/colors.test.js)
Depois:  T014 (tests/test_web_files.py)
Depois:  T015 (state.js) -> T016 (colors.js) -> T017 (screen.css) -> T018 (main.js) -> T019
```

---

## Implementation Strategy

### MVP First (US1 + US2 + US3)

1. Fases 1 e 2: a tela de pastas existe, sem a cidade.
2. Fase 3 (US1): a cor estável. **Parar e conferir**: abrir a tela, reiniciar, ver as mesmas cores.
3. Fases 4 e 5 (US2, US3): o selo fechado e o destaque. As três histórias P1 já entregam o que você pediu para olhar.

### Incremental Delivery

4. Fase 6 (US4): a contagem. Fase 7 (US5): teclado e 12 pastas. Fase 8 (US6): regras e verificação no navegador.
5. Fase 9: a remoção do pixel art, em commits separados, só com a tela nova verde.

### O que não entra

- Nada de servidor: `src/cidadolandia/*.py`, o `GET /state` e o cálculo de estado não mudam.
- Nada de terminal, de painéis do tmux nem de controle: ficam para outra feature, sob o princípio II da constituição.
- Nada de escolher a cor pela configuração.

## Notes

- `[P]` só entre arquivos diferentes. Cada tarefa tem o caminho do arquivo que mexe.
- Um teste que falha no passo "ver falhar" tem de falhar pelo motivo certo (arquivo ou regra que falta), e não por erro de sintaxe do teste.
- Se um limite de teste não passar, muda-se a cor, o ícone ou o desenho, nunca o limite.
- Marcar `- [X]` cada tarefa ao terminar, como nas features anteriores.
