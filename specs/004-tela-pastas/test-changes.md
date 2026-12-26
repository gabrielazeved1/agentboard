# Test changes: o que sai, o que entra no lugar

Regra deste plano, pedida por você: **nenhum teste sai sem o equivalente novo ao lado, e nenhuma verificação
fica mais fraca.** Cada linha diz o que sai, o que entra no lugar e se o novo é **igual**, **mais forte** ou
**sem par porque o assunto acabou**. Para cada "sem par" está dito por que a verificação não faz mais sentido, e
onde o requisito que ela protegia passou a ser conferido.

Tudo isto é plano. Nenhum teste foi apagado nem escrito ainda. Os nomes dos novos testes são os que vão para
o código, e podem mudar de redação na hora de escrever.

## Limites que continuam fixos

Os limites dos testes antigos que valem para o desenho novo **não baixam**:

| Antigo | Novo |
| --- | --- |
| contraste do texto da placa de pelo menos 7 (`#ffffff` sobre `#1f2937`) | contraste de pelo menos 7 para o nome e para o selo (`#111827` sobre `#ffffff`), e para o selo do destaque (`#ffffff` sobre `#111827`) |
| pares de desenhos diferem em pelo menos 20% dos pixels (`MIN_DIFFERENT_SHARE = 0.20`) | pares de ícones diferem em pelo menos 20% das células da grade 16×16 |
| desenho ocupa pelo menos um quarto do quadro | ícone ocupa pelo menos um quarto da grade 16×16 |
| como as cores dos estados da 002 (`FOUR_STATE_COLORS`) não podem aparecer na regra de desatualizado | continua: nenhuma dessas cores aparece na regra de desatualizado |

Os limites ficam fixos antes de desenhar os ícones: se um par não passar, muda-se o ícone, nunca o número.

## `tests/test_web_files.py`

### Fica como está (com o ajuste de nome ou de lista, sem mudar o que verifica)

| Teste | Ajuste |
| --- | --- |
| `test_the_stylesheet_is_served_as_css` | nenhum |
| `test_the_scripts_are_served_as_javascript` | `SCRIPTS` ganha `colors.js` |
| `test_unknown_path_answers_404` | nenhum |
| `test_root_does_not_accept_post` | nenhum |
| `test_root_refuses_a_host_that_is_not_local` | nenhum |
| `test_the_page_writes_no_inline_style_or_inline_script` | nenhum (o sprite e o `<template>` não têm `style=` nem `<script>` inline) |
| `test_the_main_script_only_changes_classes_attributes_and_text` | nenhum (`.style.` e `innerHTML` continuam proibidos) |
| `test_the_banner_starts_hidden_with_the_exact_texts` | nenhum |
| `test_the_banner_has_its_colors_and_the_lost_connection_has_a_rule` | nenhum |
| `test_the_stale_tag_is_hidden_unless_the_connection_is_lost` | nenhum |
| `test_the_page_has_no_controls_to_send_anything` | nenhum (a pasta é `<li tabindex>`, sem `<button>`, `<input>`, `<form>`, `<textarea>`, `<select>` nem `<a `) |
| `test_nothing_in_the_page_points_to_an_outside_address` | nenhum |
| `test_the_scripts_only_make_one_get_to_state` | nenhum (`colors.js` não tem `fetch(`) |
| `test_favicon_answers_204_without_content_so_there_is_no_404` | nenhum |
| `test_nothing_in_the_page_moves_or_makes_sound` | nenhum |

### Muda (mesmo assunto, novo desenho)

| Antes | Depois | Força |
| --- | --- | --- |
| `test_root_serves_the_page`: confere `<ul id="city"` | mesmo teste, confere `<ul id="folders"`, `<ul id="counts"` e o `<template id="folder-template"`, e mantém `lang`, `title`, `data:`, ícone e `role="alert"` | mais forte |
| `test_a_stale_plate_has_its_own_look_apart_from_the_four_states`: regra de `[data-connection="lost"] .plate` com `#e5e7eb`, `dashed`, sem as cores da 002 | `test_a_stale_folder_has_its_own_look_apart_from_the_states`: a mesma checagem em `[data-connection="lost"] .folder` e em `[data-connection="lost"] #counts`, e confere que nenhuma regra de estado usa `dashed` | mais forte |
| `test_the_main_script_has_the_texts_of_the_blocks` | `test_the_main_script_has_the_texts_of_the_folders`: mesmos dois textos (`desatualizado`, `Nenhum projeto cadastrado.`) | igual |
| `test_the_scripts_use_no_other_way_to_talk_to_the_network_or_to_store_things`: `localStorage` proibido em todo script | mesmo teste, com `localStorage` fora da lista; e dois testes novos, abaixo | ver abaixo |
| `test_the_main_script_builds_the_structure_of_the_contract`: procura `'"building"'`, `'"lot"'`, `'"art art-state"'` e outras peças da cidade | mesmo teste, procura as peças da pasta: `getElementById("folders")`, `getElementById("counts")`, `getElementById("folder-template")`, `data-color`, `data-state`, `data-name`, `"count-number"`, `"badge-label"`, `"folder-name"`, e mantém `"blocks" not in main` | mesmo número de checagens ou mais |
| `test_the_city_is_a_wrapping_grid_of_buildings` | `test_the_folders_are_a_wrapping_grid`: `#folders` com `display: grid` e `auto-fill` | igual |
| `test_the_plate_is_legible_and_wraps_long_names` (contraste ≥ 7, `overflow-wrap: anywhere`, `min-height`) | `test_the_sheet_and_the_badge_are_legible_and_wrap_long_names`: contraste ≥ 7 do nome e do selo sobre a folha, do selo invertido do destaque, `overflow-wrap: anywhere` e `min-height` na folha | mais forte (inclui o selo e o destaque) |

### Sai (assunto removido), e o que entra no lugar

| Sai | Entra no lugar | Força |
| --- | --- | --- |
| `test_each_state_with_art_points_to_its_own_image_that_exists`: cada estado aponta para a sua imagem, que existe | `test_each_state_has_its_own_icon_symbol_in_the_sprite`: o `index.html` tem um `<symbol>` para cada um dos cinco estados, com os ids do contrato, e o `main.js` escreve `#icon-<estado>` no `<use>` | igual |
| `test_the_five_states_use_five_different_images`: cinco arquivos de nome diferente | `test_each_pair_of_icons_is_told_apart_by_silhouette`: desenha os cinco ícones numa grade 16×16 (ver `svg_reader.py`) e exige que cada par difira em pelo menos 20% das células. Os 10 pares viram casos parametrizados | **mais forte** (antes só os nomes dos arquivos eram diferentes) |
| `test_each_lot_stands_on_a_repeating_sidewalk_and_the_sky_has_a_repeating_skyline`: calçada e céu repetidos | `test_the_css_has_no_scenery_and_no_image`: o CSS não tem `url(`, `background-image`, `image-rendering`, céu nem calçada | **mais forte** (prova a ausência, que é o requisito FR-025) |
| `test_the_art_is_shown_at_whole_multiples_of_its_pixels_without_blurring`: 144 px e `image-rendering: pixelated` | o mesmo teste acima (`image-rendering` proibido). Sem par direto: não há mais pixel art para mostrar nítido; os ícones são vetoriais | sem par: assunto acabou |
| `test_every_image_the_css_uses_is_a_local_png_that_exists`: todo `url()` é PNG local que existe | `test_the_css_has_no_scenery_and_no_image` (zero `url()`) e `test_web_has_no_image_file` (nenhum arquivo de imagem em `web/`) | **mais forte** |
| `test_the_stale_art_has_its_own_image_that_exists_and_is_not_a_state_image`: arte de desatualizado própria | `test_a_stale_folder_has_its_own_look_apart_from_the_states` (acima), que prova que o visual de desatualizado não é de nenhum estado | igual |
| `test_with_a_lost_connection_the_stale_art_replaces_the_state_art`: com conexão perdida, a arte de desatualizado substitui a do estado | `test_with_a_lost_connection_the_folders_and_the_counts_are_marked_stale`: regras de `body[data-connection="lost"]` para `.folder`, `#counts` e `.stale-tag`, e o aviso aparece | igual |
| `test_the_hidden_art_layer_is_never_display_none_so_the_image_is_already_loaded`: camada escondida nunca usa `display: none`, para a imagem já estar carregada | `test_the_icons_are_inline_in_the_page_so_they_are_loaded_before_the_connection_drops`: os cinco `<symbol>` estão no `index.html`, e nenhum `<use>` aponta para outro arquivo (`href` sempre `#icon-…`) | igual: o objetivo (nada a baixar depois que o servidor cai) é o mesmo |

### Novos (requisitos que a pasta traz)

| Teste | Requisito |
| --- | --- |
| `test_the_palette_has_12_colors_that_stand_out_from_the_page_and_from_each_other` | FR-003, FR-005: 12 regras `[data-color]`, contraste ≥ 3 com `#f3f4f6`, distância CIE76 ≥ 12 entre qualquer par |
| `test_the_folder_color_never_depends_on_the_state` | FR-006: nenhuma regra com `data-state` define `--folder` nem `background` do corpo |
| `test_the_waiting_folder_is_highlighted_without_using_color_alone_or_motion` | FR-012: regra de `waiting` com `border-width` maior que o das demais e selo invertido, sem `animation` nem `transition` |
| `test_the_folder_has_a_visible_focus_ring_apart_from_the_waiting_border` | FR-023: `.folder:focus-visible` com `outline` de 3 px e `outline-offset`, e o foco não usa o seletor do destaque |
| `test_every_folder_can_be_reached_by_the_keyboard` | FR-023: o template tem `tabindex="0"`, e não há `tabindex` positivo em nenhum arquivo |
| `test_the_count_labels_match_the_ones_the_server_sends` | FR-007, FR-014: os textos dos itens de `#counts` no HTML são iguais aos de `display.LABELS`, mais "desconhecido" |
| `test_the_icons_are_silhouettes_of_one_color_that_fill_a_quarter_of_the_frame` | par do antigo "ocupa pelo menos um quarto do quadro", com o mesmo limite |
| `test_the_page_shows_no_scenery_no_characters_and_no_pixel_art_words` | FR-025: nenhuma das palavras da cidade (`skyline`, `building`, `lot`, `plate`, `pixel`), como palavra inteira, nos arquivos da tela |

### Armazenamento (decisão 1)

| Teste | O que prova |
| --- | --- |
| `test_the_scripts_use_no_other_way_to_talk_to_the_network_or_to_store_things` (muda) | mantém **toda** a lista proibida (`POST`, `PUT`, `DELETE`, `PATCH`, `XMLHttpRequest`, `WebSocket`, `EventSource`, `sendBeacon`, `sessionStorage`, `document.cookie`, `console.`) e só tira `localStorage` dela. Acrescenta `indexedDB`, `caches.` e `navigator.storage`, que antes ninguém testava |
| `test_local_storage_is_only_used_by_the_color_scripts` | `localStorage` só aparece no `main.js`, uma vez (o `colors.js` recebe o armazenamento por parâmetro), nunca em `state.js`, `watcher.js` nem `colors.js` |
| `test_the_color_map_uses_one_key_and_only_get_item_and_set_item` | em `colors.js`, a chave é `"cidadolandia.cores"` e é a única, só `getItem` e `setItem`, nunca `removeItem`, `clear` nem `key(`, e cada acesso está dentro de `try` |

Com isso a verificação sobre armazenamento fica **mais forte** que a antiga para tudo o que não é o mapa de cores
(uma proibição por script e por API), e fica estreita e explícita para o mapa.

## `tests/js/state.test.js` (acrescenta, não remove)

Todos os testes de `parseSnapshot`, `planUpdate` e `nextConnection` continuam como estão. Entram:

| Teste | O que prova |
| --- | --- |
| `assignColors gives a color from 0 to 11 to every name` | FR-003 |
| `assignColors keeps the color a project already has when another one enters or leaves` | FR-005, SC-002 |
| `assignColors gives a new project the first free color from the one its hash points to` | FR-005 |
| `assignColors with no saved map gives the same colors in any order of names` | FR-004 |
| `assignColors gives distinct colors to up to 12 names, for many sets of names` | FR-005 (conjuntos fixos de 1 a 12 nomes, incluindo 12 nomes que o hash manda para a mesma cor) |
| `assignColors lets a color repeat from the 13th project and keeps who already had one` | FR-005 |
| `assignColors drops the names that left the list` | FR-032 |
| `assignColors frees a duplicate from a long list when the list shrinks to 12 or fewer` | FR-005 |
| `assignColors ignores a saved entry that is not a whole number from 0 to 11` | FR-032 |
| `assignColors works with names like __proto__, empty and with accents` | robustez |
| `the hash of known names is fixed` | valores exatos para nomes de exemplo, para avisar se a função mudar |
| `countByState counts every project in exactly one state and the counts add up to the total` | FR-014 |
| `countByState puts a state it does not know in unknown` | FR-010, FR-014 |

## `tests/js/colors.test.js` (novo)

| Teste | O que prova |
| --- | --- |
| `loadSavedColors reads back what saveColors wrote` | ida e volta |
| `loadSavedColors returns an empty map when the storage is null` | FR-032 |
| `loadSavedColors returns an empty map when getItem throws` | FR-032, SC-013 |
| `loadSavedColors returns an empty map for a missing value, bad JSON, a list or a text` | FR-032 |
| `loadSavedColors drops entries whose index is not a whole number from 0 to 11` | FR-032 |
| `saveColors returns false and does not throw when setItem throws` | FR-032 |
| `saveColors writes one key and only names and numbers` | FR-032, privacidade |

## `tests/test_svg_reader.py` e `tests/svg_reader.py` (novos)

Pedem pouco código, só com a biblioteca padrão, e fazem o mesmo papel do `png_reader.py`: deixar o teste olhar
o desenho sem navegador. Substituem os testes do `test_png_reader.py`.

| Entra | Cobre |
| --- | --- |
| `test_a_filled_rectangle_covers_the_cells_it_contains` | retângulo |
| `test_a_filled_circle_covers_a_round_area` e `test_a_ring_covers_only_the_edge` | círculo e anel |
| `test_a_line_with_a_width_covers_the_cells_near_it` | linha |
| `test_a_polygon_path_covers_its_inside_and_a_hole_with_evenodd_stays_empty` | caminho de polígono |
| `test_a_curve_or_an_unknown_element_is_refused_and_says_which` | recusa o que não consegue desenhar |
| `test_the_same_symbol_always_gives_the_same_grid` | determinismo |
| `test_a_missing_symbol_is_an_error` | erro claro |

Também entram os três testes do antigo `test_city_images.py` que provavam a função de comparação, agora sobre
`silhouette_difference`: figuras idênticas não contam como diferentes; mesma silhueta não conta; silhueta
diferente conta.

## `tests/test_image_licenses.py`

| Teste | O que acontece |
| --- | --- |
| `test_a_consistent_registry_has_no_problems`, `test_a_missing_registry_file_is_a_problem`, `test_an_image_without_a_record_is_reported`, `test_a_repeated_record_is_reported`, `test_a_record_without_a_file_is_reported`, `test_an_empty_or_missing_field_is_reported`, `test_any_license_other_than_mit_or_cc0_is_reported`, `test_an_image_outside_web_img_is_reported` | **ficam iguais**. Provam a regra do projeto para qualquer imagem futura |
| `test_the_repository_registry_matches_its_images` | fica. Passa a valer com `web/img` inexistente e registro vazio |
| `test_the_repository_registry_lists_exactly_the_expected_images_under_cc0` (importa `EXPECTED_IMAGES` de `test_city_images.py`) | sai, e entra `test_the_repository_registry_is_empty_because_the_screen_uses_no_image_file`: o registro não tem entrada e `web/` não tem arquivo de imagem. **Mais forte**: antes só a licença era conferida |

## `tests/test_package_data.py`

| Teste | O que acontece |
| --- | --- |
| `test_a_star_pattern_does_not_reach_into_a_subfolder` | fica |
| `test_every_file_under_web_is_covered_by_the_package_data` | fica. Continua pegando qualquer arquivo novo em `web/`, inclusive o `colors.js` |
| `test_the_package_data_covers_the_images_folder` | sai (a pasta `img` não existe mais). Entra `test_web_has_no_image_file` (acima), que também pega uma pasta `img` que voltasse sem empacotar |

## `tests/test_privacy.py`

O teste `test_the_state_and_the_page_never_show_the_marker_or_the_project_folder` fica, com a lista de caminhos
passando a incluir `/colors.js`. Saem a lista `image_paths` e a conferência dos bytes das imagens, porque não há
mais imagem. O que ela provava (nenhuma imagem leva o marcador nem o caminho da pasta) fica coberto por
`test_web_has_no_image_file`: sem imagem, não há o que vazar. O resto do teste, que olha a página, os scripts, o
`/state`, o log e a saída do terminal, não muda.

## Acrescentados depois da revisão

| Teste | O que prova |
| --- | --- |
| `tests/js/main.test.js` (14 testes) | o `main.js` de verdade num DOM de mentira: pasta atualizada no lugar, sem recriar nem mover; cor só muda quando os nomes mudam; mapa gravado só quando mudou; valor de outra aba vence o da memória; projeto removido libera a cor; contagem e item "desconhecido" escondidos; mensagem de estado; conexão perdida e recuperada; armazenamento nulo, bloqueado ou cheio. Conferido quebrando o `main.js` de cinco jeitos, e cada um fez teste falhar |
| `test_the_waiting_folder_keeps_the_same_size_as_the_others` | a borda mais grossa é compensada no padding, e nenhuma pasta muda de lugar (FR-013) |
| `test_the_sprite_takes_no_room_in_the_page` | o sprite fica fora do fluxo |
| `test_the_palette_size_in_the_script_is_the_number_of_colors_in_the_css` | `PALETTE_SIZE` do JS, o do teste e as regras do CSS são o mesmo número |
| `test_the_folder_sizes_in_the_css_estimate_that_twelve_fit_in_1280_by_720` (era `test_the_folders_fit_twelve_in_a_1280_by_720_window`) | mesmo limite, agora com a altura da pasta tirada do CSS; o nome diz que é estimativa |

## `tests/test_state_endpoint.py` (não estava no plano: também testava as imagens servidas)

| Teste | O que acontece |
| --- | --- |
| `test_each_image_is_served_as_png_with_the_security_headers` (8 casos, um por imagem) | sai, e entra `test_each_web_file_is_served_with_the_security_headers`, um caso por arquivo que sobrou em `web/` (6). Os mesmos cabeçalhos, agora sobre os arquivos que existem |
| `test_an_image_refuses_a_host_that_is_not_local` | sai, e entra `test_a_web_file_refuses_a_host_that_is_not_local`, com `/main.js` |
| `test_an_image_that_does_not_exist_answers_404` | sai, e entra `test_a_path_that_used_to_be_an_image_answers_404`, que confere `/img/working.png` (a imagem que existia) e `/img/nao-existe.png` |
| `test_an_image_does_not_accept_post` | sai, e entra `test_a_web_file_does_not_accept_post`, com `/main.js` |

Também em `tests/test_privacy.py`: `test_the_images_carry_no_folder_of_the_machine_or_user_name` sai (não há imagem)
e entra `test_the_web_files_carry_no_folder_of_the_machine_or_user_name`, que faz a mesma conferência (pasta da
máquina e nome de usuário) em **todos** os arquivos de `web/`. Cobre o que sobrou, em vez de só deixar de olhar.

## Removidos por inteiro (assunto removido)

| Arquivo | Testes | Por que não há par |
| --- | --- | --- |
| `tests/test_art_build.py` | `test_palette_maps_each_letter_to_its_color_and_the_dot_to_transparent`, `test_palette_refuses_bad_lines_and_says_where`, `test_palette_refuses_more_than_24_colors`, `test_grid_turns_text_into_rows_of_colors`, `test_grid_refuses_bad_input_and_says_where`, `test_png_has_only_the_three_basic_chunks_and_reads_back_the_same`, `test_encoding_twice_gives_identical_bytes`, `test_render_all_makes_one_png_per_grid_and_skips_the_palette`, `test_build_all_writes_the_pngs_and_creates_the_folder`, `test_check_passes_when_the_pngs_match_the_grids`, `test_check_fails_and_names_the_png_that_differs_or_is_missing`, `test_check_ignores_a_png_that_has_no_grid`, `test_without_options_main_writes_into_the_output_folder`, `test_preview_enlarges_8_times_and_repeats_ground_and_skyline_3_times`, `test_main_reports_a_bad_grid_and_exits_with_2`, `test_every_grid_has_its_png_and_the_png_is_the_one_the_grid_builds` | todos testam `art/build.py`, o gerador de PNG, que sai. Sem gerador não há o que provar. O requisito que ele protegia ("a imagem vem da fonte e não foi mexida à mão") não existe sem imagem |
| `tests/test_city_images.py` | `test_the_image_exists_and_has_the_exact_size`, `test_the_image_has_no_metadata_chunks`, `test_every_pixel_is_fully_transparent_or_fully_opaque`, `test_a_building_has_at_least_three_levels_of_luminance`, `test_a_building_fills_at_least_a_quarter_of_the_frame`, `test_the_ground_has_no_gap_in_its_bottom_row`, `test_there_is_no_image_outside_the_expected_list`, `test_two_identical_drawings_do_not_count_as_different`, `test_same_silhouette_with_the_same_gray_does_not_count_as_different`, `test_a_different_gray_or_a_different_silhouette_counts_as_different`, `test_each_pair_of_buildings_is_told_apart_in_grayscale` | cada um já tem par acima, exceto os de pixel (`every_pixel_is_fully_transparent_or_fully_opaque`, `ground_has_no_gap`) e de luminância (`three_levels_of_luminance`), que só fazem sentido para pixel art. Os ícones têm uma cor só (`currentColor`) por desenho, e o estado também vai escrito em texto no selo |
| `tests/test_png_reader.py` | `test_reads_rgba_pixels_row_by_row`, `test_reads_rgb_pixels_as_fully_opaque`, `test_reads_palette_pixels_with_and_without_transparency`, `test_undoes_every_row_filter` (5 casos), `test_rejects_data_that_is_not_a_png`, `test_rejects_interlaced_images`, `test_rejects_other_bit_depths`, `test_rejects_color_types_without_support`, `test_rejects_truncated_data`, `test_rejects_a_chunk_whose_checksum_is_wrong`, `test_rejects_pixel_data_with_the_wrong_size`, `test_lists_the_chunk_names_in_file_order` | testam o leitor de PNG, usado só pelos testes das imagens da cidade. O leitor novo, de SVG, tem os testes da seção anterior |
| `tests/png_reader.py` | (não é teste, é o leitor) | sai com os testes dele |

## Resumo

- **Testes que ficam sem mudança:** os 15 listados no início de `test_web_files.py`, os 9 de
  `test_image_licenses.py` que provam a regra de imagem, 2 de `test_package_data.py`, o de `test_privacy.py`
  (com `/colors.js` na lista), e todos os de `parseSnapshot`, `planUpdate`, `nextConnection` e `watcher`.
- **Testes trocados por um igual ou mais forte:** os da tabela "Sai (assunto removido)", com a coluna de
  força.
- **Verificações que perdem o objeto, sem par:** o gerador de PNG, o leitor de PNG, os pixels e a luminância
  de pixel art, e o tamanho exato em 48×48. O requisito de fundo de cada uma (estados distinguíveis sem a cor,
  imagem sem metadado, imagem só com registro de licença, nada solto em `web/`) continua com teste.
- **Contagem:** os números de testes exatos só se sabem na implementação. O `pytest` perde as 16 + 11 + 12 funções de
  teste dos três arquivos removidos (e os casos parametrizados delas) e ganha os novos, e o `node --test` só ganha.
