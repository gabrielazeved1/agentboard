# Quickstart: validar a feature

Guia para provar que a cidade funciona de ponta a ponta. Os formatos estão em [contracts/](./contracts/) e
as regras dos dados em [data-model.md](./data-model.md). Os passos de servidor, eventos de exemplo e conexão
são os do [quickstart da feature 002](../002-browser-state-screen/quickstart.md), que continuam valendo.

## Pré-requisitos

- Tudo do quickstart da feature 002 (Python 3.12, `.venv` instalado, Node 22.7 ou mais novo).
- Um navegador atual no mesmo computador.
- Nenhuma dependência nova (ver [research.md](./research.md), item 1).
- Em `cidadolandia.toml`, pelo menos três projetos cadastrados e `silence_seconds = 10` para ver "sem sinal"
  sem esperar. Nos passos abaixo, `enviar <evento> <sessão>` é a função do passo 4 do quickstart da feature 001.

## 1. Testes, lint e formato

```sh
.venv/bin/pytest
node --test "tests/js/*.test.js"
.venv/bin/ruff check .
.venv/bin/ruff format --check .
```

Esperado: tudo passa, sem avisos. O número de testes de `pytest` aumenta em relação à feature 002 (172), e os do
`node --test` continuam 52.

## 2. Subir o servidor e conferir as imagens sem navegador

```sh
.venv/bin/python -m cidadolandia --config cidadolandia.toml
```

Em outro terminal:

```sh
for f in working waiting stopped no_signal unknown stale ground skyline; do
  curl -s -o /dev/null -w "$f %{http_code} %{content_type}\n" http://127.0.0.1:8765/img/$f.png
done
curl -s -i http://127.0.0.1:8765/img/working.png | head -12
curl -s -o /dev/null -w "%{http_code}\n" -H 'Host: exemplo.com' http://127.0.0.1:8765/img/working.png
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8765/img/nao-existe.png
```

| Esperado |
| --- |
| `200` e `image/png` para os oito arquivos |
| nos cabeçalhos, `Content-Security-Policy: default-src 'self'` e `X-Content-Type-Options: nosniff` |
| `400` para o `Host` não local |
| `404` para a imagem que não existe |

## 3. Os registros de licença

```sh
ls src/cidadolandia/web/img
grep -c '^\[\[image\]\]' images-licenses.toml
```

Esperado: oito arquivos e oito registros. Abra o `images-licenses.toml` e leia `author`, `source`, `license` e
`notes` de cada um e confirme que a licença da arte é `CC0-1.0` (ver
[research.md](./research.md), item 7).

Prova de que o PNG vem da grade (desfaça depois):

```sh
.venv/bin/python art/build.py --check
```

Esperado: sai com 0 e diz que os oito PNGs são iguais aos gerados das grades.

Prova de que o teste reprova a falta de registro (desfaça depois):

```sh
cp src/cidadolandia/web/img/ground.png src/cidadolandia/web/img/sem-registro.png
.venv/bin/pytest tests/test_image_licenses.py -q
rm src/cidadolandia/web/img/sem-registro.png
```

Esperado: o teste falha dizendo que `sem-registro.png` não tem registro, e volta a passar depois do `rm`.

## 4. A cidade e os quatro estados

Abra `http://127.0.0.1:8765/` no navegador.

| Passo | Esperado |
| --- | --- |
| Abrir a página | em até 2 s, o céu, o horizonte e um prédio por projeto, na ordem do arquivo, todos o de `parado` (casa baixa de janelas fechadas), com a calçada embaixo e a placa com nome e `parado` |
| `enviar user_prompt_submit a` | em até 2 s, só o prédio do projeto vira a oficina com chaminé (`trabalhando`), sem recarregar |
| `enviar permission_request a` | o prédio vira a torre com farol e placa "!" (`esperando você`) |
| `enviar stop a` | volta à casa de `parado` |
| esperar o tempo limite depois de um `user_prompt_submit` | o prédio vira o de antena com risco (`sem sinal`) sozinho |
| comparar com o terminal do servidor | tela e terminal mostram o mesmo estado para cada projeto |
| olhar de perto | os pixels estão nítidos, sem borrão |

Você aprova o desenho de cada prédio olhando: reconhece o estado de relance? O desenho é bonito o bastante? Se
não, o desenho muda e o teste de cinza roda de novo (ele não muda).

## 5. Sem depender da cor

1. No macOS, ative o filtro de cinza: Ajustes do Sistema, Acessibilidade, Monitor, Filtros de cor, Escala
   de cinza.
2. Com um projeto em cada estado (use `enviar` em quatro projetos), olhe a página sem ler as placas.
   Esperado: você distingue os quatro estados só pelo desenho de cada prédio, em menos de 3 segundos por prédio.
3. Leia as placas. Esperado: o nome e o estado em texto estão legíveis em todas.
4. Desligue o filtro de cinza.

## 6. Perda e volta da conexão

Com a página aberta e um projeto `trabalhando`:

1. Pare o servidor (Ctrl+C). Esperado: em até 5 s aparece a faixa vermelha
   `Sem conexão com o servidor. Tentando reconectar…`, **todos os prédios trocam para o desenho coberto de lona e
   andaime** (o servidor está fora, e a imagem tem de aparecer mesmo assim) e as placas ganham a palavra
   `desatualizado` com contorno tracejado.
2. Deixe parado por 1 minuto. Esperado: o aviso continua à vista, e nenhum prédio parece atual.
3. Suba o servidor de novo. Esperado: em até 10 s, sem recarregar, o aviso some e os prédios voltam ao desenho do
   estado atual (todos `parado`, porque o estado recomeça vazio).
4. No Firefox, com a conexão perdida, abra as ferramentas, aba Rede. Esperado: nenhuma imagem pedida durante
   a queda (a de desatualizado já estava carregada).

## 7. Sem internet, só observar, só local

1. Desligue o Wi-Fi (e a VPN, se houver) e recarregue a página. Esperado: a cidade aparece completa, com as oito
   imagens.
2. Aba Rede: os únicos pedidos são `GET /`, os arquivos da página (`screen.css`, `state.js`, `watcher.js`,
   `main.js`), os desenhos de `/img/`, o `GET /favicon.ico` com `204` e o `GET /state` a cada segundo. Nenhum
   pedido a outro endereço, e nenhum `data:`.
3. Procure na página botão, campo, link, personagem em movimento ou som. Esperado: não há nada disso, e nada se
   move. Troque o estado de um projeto e confirme que não toca som.
4. Em outra máquina da mesma rede, abra `http://<ip-do-seu-computador>:8765/` e `http://<ip>:8765/img/working.png`.
   Esperado: a conexão é recusada nos dois.
5. Procure nos logs do servidor qualquer prompt, comando, pasta de projeto ou segredo. Esperado: nada.

## 8. Muitos projetos, nome longo, um só, janela estreita, imagem faltando

1. Cadastre 20 projetos (nomes de 3 a 15 letras) e reinicie. Esperado: todos os prédios, nomes e estados
   legíveis, sem sobreposição, e a página rola se preciso (SC-012).
2. Cadastre um projeto com nome de mais de 60 caracteres. Esperado: o nome quebra em linhas dentro da placa,
   e os outros prédios não se mexem.
3. Deixe só um projeto. Esperado: ainda parece uma cidade (céu, horizonte e calçada aparecem), e não um
   prédio solto numa tela vazia.
4. Estreite a janela até uns 320 px. Esperado: os prédios se reorganizam, e nada fica cortado nem sobreposto.
5. Imagem faltando: renomeie `src/cidadolandia/web/img/working.png` para `working.png.bak`, reinicie o
   servidor, deixe um projeto `trabalhando` e recarregue. Esperado: o prédio fica sem desenho, **sem ícone de
   imagem quebrada**, e a placa continua mostrando o nome e `trabalhando`. Devolva o nome do arquivo e confira
   com `git status` que nada ficou alterado.

## 9. Com o Claude Code de verdade

Com os hooks da feature 001 configurados e a página aberta, use o Claude Code numa pasta cadastrada. Esperado:
o prédio do projeto acompanha `trabalhando`, `esperando você` e `parado` ao mesmo tempo que o terminal do servidor,
sem você tocar na página. Com o servidor desligado, o Claude Code continua funcionando sem erro e sem demora.

## O que este guia cobre que os testes automáticos não cobrem

O `main.js` (criar os prédios e trocar texto e atributos) não tem teste automático, e a arte só se confere
olhando: se parece uma cidade (passo 4), se os estados se reconhecem em cinza (passo 5), se o desenho de
desatualizado aparece com o servidor fora do ar (passo 6.1, que é o ponto em que a imagem poderia faltar), e se
nada quebra com 20 projetos, nome longo, janela estreita ou imagem faltando (passo 8). São os passos 4 a 8.
