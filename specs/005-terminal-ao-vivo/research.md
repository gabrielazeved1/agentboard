# Research: Terminal ao vivo (somente leitura)

Cada item traz **Decisão**, **Por quê** e **Alternativas**. Itens marcados com **(verificar com tmux real)** dependem
de um comportamento do tmux que não pude conferir: o tmux não está instalado nesta máquina. Eles têm teste só com o tmux
falso e uma etapa no quickstart.

## 1. A dependência `websockets`

**Decisão**: acrescentar `websockets>=13.0` em `dependencies` do `pyproject.toml`. É a única dependência nova de produção.

**Por quê**: o Uvicorn só fala o protocolo WebSocket por uma biblioteca instalada à parte. Sem ela, ele responde ao
pedido de upgrade sem aceitá-lo e avisa "No supported WebSocket library detected". Ele aceita `websockets` ou `wsproto`
(conferi nos metadados do `uvicorn` 0.58.0, que lista `websockets>=13.0` no extra `standard`). Escolhi `websockets`:

- é a biblioteca que o Uvicorn usa por padrão quando as duas existem, então é o caminho mais testado;
- licença BSD-3, mantida (versão 17.4 hoje), com roda pura em Python e aceleração em C opcional;
- não puxa nenhum outro pacote;
- o piso `>=13.0` é o mesmo que o `uvicorn[standard]` exige, então nenhuma combinação nova de versões.

Os testes comuns (`TestClient` do Starlette) falam com o aplicativo sem passar pelo Uvicorn e **não precisam** da
biblioteca. Por isso um teste à parte (`test_terminal_uvicorn.py`) sobe o Uvicorn de verdade numa porta livre e abre o
WebSocket com o cliente da própria `websockets`. É ele que garante que a dependência está declarada e que o
Uvicorn aceita a conexão e recusa a `Origin` errada ainda no aperto de mão.

**Alternativas**:

- `uvicorn[standard]`: traz `httptools`, `uvloop`, `watchfiles`, `python-dotenv` e `pyyaml`, nenhum com uso aqui. Seis
  pacotes para precisar de um.
- `wsproto`: serve, mas é menos usada e o Uvicorn a trata como segunda opção.
- Sem WebSocket (consulta repetida de `GET`): o terminal ao vivo em 1 s com cores e cursor viraria uma consulta por
  segundo por terminal, com a tela inteira em cada resposta. Foge do que você pediu e gasta mais.

**Aprovação**: seu CLAUDE.md pede aprovação antes de dependência nova. O plano só propõe. Nenhum arquivo do projeto
mudou ainda.

## 2. Listar as sessões e associá-las ao projeto

**Decisão**: `tmux list-sessions -F "#{session_name}\t#{window_width}\t#{window_height}\t#{pane_current_path}"`.
Tabulação como separador, com o caminho por último e a leitura dividindo em no máximo 4 partes.

**Por quê**:

- O tmux troca por `_` os caracteres de controle e os `:` e `.` no nome da sessão, então o nome nunca tem tabulação
  nem quebra de linha. O caminho pode ter tabulação, por isso fica no fim.
- Num `list-sessions`, `pane_current_path` vem do painel ativo da janela atual da sessão. É exatamente "a pasta de
  trabalho atual dela" da spec.
- `window_width` e `window_height` dão o tamanho do desenho (item 3).
- Linha que não tem as 4 partes, tamanho que não é número positivo ou caminho vazio é descartada, e a sessão não
  aparece em projeto nenhum.
- A associação usa o mesmo cálculo de `find_project`: caminho resolvido (`Path.resolve`, que desfaz links
  simbólicos como o `/var` → `/private/var` do macOS), `is_relative_to` e o projeto de caminho mais fundo. Extraio
  `deepest_containing(places, projects)` de `projects.py` e uso nos dois lados. **Não** sigo worktrees do git: a spec
  (FR-002) fala só de pasta dentro de pasta, e o usuário pediu "pelo diretório, incluindo subdiretórios".
- Comandos que falham: `FileNotFoundError` (tmux ausente), saída com código 1 e "no server running" ou "error connecting"
  (sem servidor) e o tempo de 2 s estourado viram a mesma resposta tratada, sem erro técnico e sem derrubar a tela.
  Um código de saída com outra mensagem vira a explicação de "sem sessão", e o servidor registra só o tipo do erro, nunca a saída do tmux.

**Alternativas**: `list-panes -a` (mais linhas, mesma informação) e ler `/proc` ou `lsof` (frágil, não existe no macOS).

## 3. Como o tmux é chamado e o que "só leitura" garante

**Decisão**: o cliente do terminal é

```text
tmux -u -T 256,RGB attach-session -r -f ignore-size -t =<nome>
```

executado por `asyncio.create_subprocess_exec` (lista de argumentos, sem shell), com `stdin`, `stdout` e `stderr` ligados ao
lado escravo de um PTY, `start_new_session=True` e um ambiente limpo.

- `-r`: cliente só de leitura. Teclas, mouse e comandos do cliente são recusados pelo tmux.
- `-f ignore-size` (tmux 3.2+): o cliente não conta para o tamanho da janela. Sem isso, abrir a tela
  poderia encolher a janela de quem usa a sessão (FR-021).
- `-t =<nome>`: o `=` pede o nome exato. Sem ele o tmux aceita prefixo ("api" casaria com "api-2"), e o servidor
  agiria numa sessão que não listou (FR-017). O nome vem da lista do tmux e é conferido contra ela antes de qualquer uso.
- `-u -T 256,RGB` e `TERM=xterm-256color`, `COLORTERM=truecolor`: UTF-8 forçado (sem isso o tmux troca o que não é ASCII por `_`
  quando a localidade não é UTF-8) e cores de 256 e de 24 bits.
- Ambiente: `PATH`, `HOME`, `LANG`, `LC_ALL` e `TMUX_TMPDIR` herdados, `TMUX` **removido**. Se o servidor roda dentro de um tmux, o `TMUX`
  faria o `attach` recusar ("sessions should be nested with care") e mudaria o socket. Fica valendo o socket padrão.
  Quem usa `-L` ou `-S` fica fora desta feature (assunção a registrar no quickstart).
- Versão: `tmux -V` na partida e a cada consulta de sessões (barata e com cache de 30 s). Menos que 3.2 vira a resposta
  "tmux antigo" (FR-023), sem tentar o `attach`. A leitura aceita `3.4`, `3.3a`, `next-3.5` e `master`
  (este último vale como novo).
- Barra de status: o PTY tem `window_height` mais as linhas de `status`, lidas por
  `tmux -u show-options -v -A -t =<nome>: status` (valores `off`, `on`, `2` a `5`). Assim a barra aparece como no
  terminal (FR-003) e a janela cabe inteira. **(verificar com tmux real)**
- Tamanho: o `ioctl(TIOCSWINSZ)` ajusta o PTY antes de iniciar o cliente. Sem terminal de controle, o kernel não manda
  `SIGWINCH` ao cliente, então uma mudança de tamanho **reinicia o cliente** com o tamanho novo (a página recebe
  `resize`, limpa o terminal e redesenha). A mudança é detectada pelo servidor, que repete o `list-sessions` a cada 2 s
  para cada terminal aberto. Tornar o PTY o terminal de controle exigiria `preexec_fn`, que a documentação do Python
  desaconselha com threads, e o servidor usa threads (`asyncio.to_thread` no `display`).

**Efeitos que o tmux não deixa evitar** (anotados no quickstart): um cliente anexado aparece em `list-clients` e
soma em `session_attached`, e o tmux zera os alertas de atividade e campainha da janela atual (a janela passa a estar "à
vista"). Conteúdo, tamanho, janela e painel ativos não mudam. **(verificar com tmux real)**

**Alternativas**: `capture-pane -e` repetido (sem cursor, sem programas de tela cheia, sem cores bem resolvidas,
custo por quadro); modo de controle `tmux -C` (entrega eventos de saída por painel, mas sem a tela montada: seria preciso
refazer o que o cliente já faz); `pipe-pane` (precisa alterar a sessão).

## 4. xterm.js, CSP e como entra no repositório

**Decisão**: copiar de `@xterm/xterm@6.0.0` (MIT) só `lib/xterm.mjs` (345 KB), `css/xterm.css` (7 KB) e `LICENSE`,
**sem alterar** os bytes, para `web/xterm.mjs`, `web/xterm.css` e `web/xterm.LICENSE`. O `THIRD_PARTY.md` registra origem,
versão, licença e o sha256 de cada arquivo, e um teste confere que os bytes batem:

| Arquivo | sha256 |
| --- | --- |
| `xterm.mjs` | `b336ec65a086c056d4804b3d4c2347da5663d3f23c3f25be866467bd8857ad59` |
| `xterm.css` | `854a7c0fb70e8b1a083c16797ab827299fb18744f5ad34f227b48337e33293c6` |
| `LICENSE` | `b569f629d00f2626a8100df2a1798210535621e42164dfd426a6fe5aac7b0ccd` |

Eu os baixei com `npm pack` para uma pasta temporária só para inspecioná-los. Nenhum arquivo do projeto foi tocado.
O pacote não tem dependências. O `.mjs.map` (1,7 MB) não vem: o navegador só o pede com as ferramentas de desenvolvedor
abertas, e a resposta 404 é inofensiva.

**Por quê**:

- O arquivo `.mjs` é um módulo ES de uma peça só (`export{Dl as Terminal}`), sem `import`, sem `fetch`, sem endereço
  externo fora de comentários. Entra com `import { Terminal } from "./xterm.mjs"`, sem build.
- A extensão `.mjs` é servida como `text/javascript` (o `mimetypes` do Python 3.12 a conhece) e **fica fora do alcance
  dos testes que varrem `*.js`**. Esses testes proíbem `WebSocket`, `console.` e outros nomes que o código do xterm tem
  por dentro. Os arquivos copiados ganham uma checagem própria (o sha256 e a ausência de `fetch(`, `XMLHttpRequest` e
  `import(` dinâmico), e `test_nothing_in_the_page_points_to_an_outside_address` passa a ignorar os dois comentários
  com `http://` do `xterm.css` (`bellard.org` e `github.com/chjj`), que são texto de comentário, e a conferir que não
  há `@import` nem `url(`.
- O leiaute precisa ser plano: `test_web_has_no_image_file` proíbe subpastas em `web/`.
- **A CSP é o problema real.** O `xterm.mjs` cria `<style>` e escreve nele `textContent` (a cor de cada classe do tema,
  as dimensões da célula). Com `default-src 'self'`, o navegador bloqueia isso e o terminal fica sem cores. O código
  do xterm não tem `nonce` nem `insertRule`, então não há como evitar pelo lado dele. A solução é a CSP da `terminal.html`:
  `default-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self' ws://127.0.0.1:<porta> ws://localhost:<porta>`.
  Os scripts continuam só `'self'`. A página principal não carrega o xterm, e por isso mantém `default-src 'self'`
  (a `terminal.html` aparece nela num `<iframe>`, ver item 8). O `connect-src` nomeia o WebSocket porque nem todo
  navegador trata `'self'` como valendo para `ws:`. **(verificar no navegador)**
- Opções do terminal: `cols` e `rows` fixos (os da sessão), sem o addon de ajuste à janela;
  `scrollback: 0` (sem histórico, conforme a spec); `disableStdin: true`; `cursorBlink: false`; `cursorStyle: "block"` e
  `cursorInactiveStyle: "block"` (o terminal nunca tem foco, e o contorno do cursor inativo não é o desenho que o
  usuário vê no tmux); `allowProposedApi: false`; renderizador padrão (DOM), sem addon de WebGL.
  A página não registra `onData`, `onBinary` nem `onKey`, e por isso o xterm nunca produz uma resposta enviada.
- Cores: o tema é o padrão do xterm. As 16 cores dependem do tema do terminal de quem olha, que o servidor não tem como
  saber. As de 256 e de 24 bits saem iguais. Isso é um limite conhecido e vai para a Assumptions da spec ao implementar.
- A janela é a do tmux: o `<div>` do xterm tem `overflow: auto` e o tamanho em pixels das `cols` × `rows` fica por conta do
  próprio xterm. Não há ampliação nem redução do texto.

**Alternativas**: addon `fit` (ajusta o tamanho do terminal à janela do navegador, o oposto do que você pediu);
addon `webgl` (outro arquivo copiado, depende de WebGL, e não há prova de que dispense os `<style>`); `hterm`, `term.js`
(sem manutenção); CDN (proibido por você e pela regra de não buscar nada fora do computador, FR-034).

## 5. O PTY e a saída em tempo real

**Decisão**: `pty.openpty()` ou `os.openpty()`, o lado escravo vai para o `tmux` e o mestre é lido sem bloqueio com
`loop.add_reader`. Cada leitura (até 64 KiB) vira um quadro binário do WebSocket, e o próximo só é lido depois que o
envio termina.

**Por quê**:

- O Python 3.12 tem `pty`/`os.openpty` na biblioteca padrão, sem dependência. Windows fica fora (o tmux também).
- Esperar o envio antes de ler cria contrapressão sozinha. Se o navegador é lento, o PTY enche e o tmux, que já
  trata clientes lentos redesenhando a tela inteira em vez de acumular, não cresce sem limite. O servidor guarda no
  máximo um pedaço de 64 KiB por terminal, e esse pedaço só existe enquanto é enviado (FR-028).
- Ao fechar o WebSocket (qualquer motivo): fechar o mestre do PTY (o tmux recebe `SIGHUP` e sai), esperar até 1 s, `terminate()`
  se não saiu e `kill()` se ainda não, e então `wait()`. Isso encerra **o cliente**, e não a sessão: o servidor do tmux
  segue com a sessão (FR-022), e um teste confere que a sessão falsa continua depois.
- Se o cliente do tmux sair sozinho (a sessão acabou, ou o `kill-session` de outra pessoa), o servidor manda
  `{"type":"ended"}` e fecha com 1000. A página marca "encerrada" e **não** reconecta.
- Se o cliente não nascer (binário sumiu entre a listagem e o `attach`), manda `{"type":"error","code":"tmux"}` e fecha 4500.

**Alternativas**: `pty.fork()` (o Python 3.12 avisa que `fork` com threads pode travar); `ptyprocess`/`pexpect`
(dependência nova sem necessidade); ler em `asyncio.to_thread` (uma thread parada por terminal).

## 6. O protocolo, o token e a conferência de origem

**Decisão**: três rotas, detalhadas em [contracts/terminal-api.md](./contracts/terminal-api.md).

- `GET /terminals/status`: sem token, só `{"enabled": bool}` (FR-011).
- `GET /terminals/sessions?project=<nome>`: token em `Authorization: Bearer <token>`. Devolve as sessões do projeto
  e o estado do tmux (`ok`, `missing`, `old`, `no_server`).
- `WS /terminals/ws`: a primeira mensagem de texto é `{"token", "project", "session"}`. Só depois dela o servidor
  lista as sessões, confere que a sessão é do projeto, abre o PTY e começa a mandar. A primeira mensagem tem de chegar
  em 5 s e ter até 1 KiB, ou o servidor fecha. **Depois dela, o servidor não aceita mais nenhuma mensagem do navegador**:
  qualquer uma fecha com 1008 (FR-014, FR-018).

Ordem das conferências, que importa para não vazar nada: visualização desligada (403, mesmo corpo para tudo) →
`Host` (já feito pelo `TrustedHostMiddleware`, que também vale para WebSocket) → `Origin` → token → alvo. Cada recusa tem
corpo fixo e curto, sem repetir o que foi enviado.

- `Origin`: aceito só `http://127.0.0.1:<porta>` e `http://localhost:<porta>`. No WebSocket ela é **obrigatória** (todo navegador a
  manda) e a recusa acontece antes do `accept`, então o aperto de mão termina em 403. No HTTP, se vier, tem de ser uma
  dessas; o `fetch` do mesmo site em `GET` não a manda, e o cabeçalho `Authorization` já exige pré-voo (CORS) de qualquer outro
  site, que o servidor não responde, então o pedido nem sai.
- Token: `secrets.token_urlsafe(32)` a cada partida e `secrets.compare_digest` na conferência. 256 bits dispensam limite de
  tentativas. O token nunca passa por `logging`, nem aparece em resposta, nem em exceção (o texto da mensagem de erro
  nunca o cita).
- Por que o token não vai na URL do WebSocket: ele iria para o `Request line`, para o histórico e para qualquer log de
  proxy. A primeira mensagem não vai.

**Alternativas**: cookie de sessão (precisaria de `Set-Cookie` e proteção contra CSRF, e a spec veda cookie); token na
query (vaza em log); subprotocolo `Sec-WebSocket-Protocol` como portador (funciona, mas some a clareza e o corpo da mensagem de erro).

## 7. O token na tela do terminal

**Decisão**: o `render` ganha um aviso opcional, e o `run_display` o repete a cada redesenho:

```text
Cidadolândia - 14:32:05
Terminais ao vivo ligados. Abra: http://127.0.0.1:8765/#token=<token>
```

**Por quê**: o `write_to_terminal` apaga a tela a cada segundo (`\x1b[2J`). Um `print` na partida sumiria no primeiro redesenho.
O aviso fica dentro do que a tela já redesenha, e só vai ao `sys.stdout`, nunca ao `logging`. O fragmento (`#`) nunca chega
ao servidor, então não aparece em log de acesso nem em `Referer`. Sem `--view-terminals`, o aviso não existe e a
saída fica igual à de hoje. Se o tmux faltar ou for antigo, o aviso diz isso na partida (uma linha a mais).

**Limite honesto**: o histórico do navegador guarda a URL que ele visitou. `history.replaceState` troca o endereço da
entrada atual, mas não há como a página garantir o que o navegador grava no banco de histórico dele. Por isso o token
vale só até o servidor reiniciar, e a spec (FR-015) deixou de prometer "nem no histórico". Dentro da página ele fica
só em uma variável de módulo, nunca em `localStorage`, `sessionStorage`, cookie nem `history.state`.

## 8. A aba de tela cheia e o quadro da página

**Decisão**:

- O quadro do terminal da pasta contém um `<iframe src="terminal.html#…">`. A `terminal.html` é a **mesma página** da tela cheia.
  No quadro ela roda em modo `embed` (um parâmetro do fragmento): sem cabeçalho, com o terminal em rolagem.
- Os botões de sessão ficam na página principal. Clicar num deles troca o fragmento do `iframe`, e a `terminal.html` ouve
  `hashchange` e reconecta (o `iframe` mantém a página, só troca a sessão).
- O clique no terminal é tratado **dentro** da `terminal.html` (um clique num `iframe` não chega ao pai) e chama
  `window.open(url, nome)`. Há também um botão "Abrir em tela cheia" na página principal para o teclado (FR-006, FR-031).
- Nome da aba: `cidadolandia:<projeto>/<sessão>` (ambos com `encodeURIComponent`). O mesmo nome faz o `window.open`
  seguinte **navegar a aba que já existe** em vez de abrir outra, desde que ela esteja no mesmo grupo de navegação do
  site que a abriu. Por isso **não** uso `noopener` (ele põe a aba num grupo à parte, e o nome deixaria de achá-la). A
  `terminal.html` zera `window.opener` ao abrir. A URL muda só no fragmento, então não há recarga: a página ouve
  `hashchange`, lê o token novo, tira-o do endereço e reconecta se estiver desconectada ou encerrada. Em seguida, quem chamou
  usa `focus()` na janela devolvida.
- Se `window.open` devolver `null` (o navegador bloqueou), o quadro mostra a mensagem do FR-008 em um `role="alert"`.
- Fragmento: `#project=<nome>&session=<nome>&token=<token>` (valores com `encodeURIComponent`, lidos com
  `URLSearchParams`). Ao ler, a página reescreve o endereço para `#project=…&session=…` (sem o token) com
  `history.replaceState`. Recarregar essa aba pede o token (o formulário aceita o token puro ou o link inteiro que o servidor mostra).
- Título: `<projeto> · <sessão> — Cidadolândia`, escrito com `document.title` (texto puro).

**Por que o `iframe`**: é o que confina a CSP frouxa (item 4) a uma página só e mantém `index.html` sem `style=` e sem script
inline, como os testes de hoje exigem. O custo é que o `iframe` não enxerga o token da página principal. O token vai
nele pelo próprio fragmento da URL do `iframe` (o mesmo mecanismo da aba nova), e nunca para o `localStorage`.

**Alternativas**: xterm direto na página principal (obriga a CSP frouxa em tudo); `postMessage` entre páginas (mais
peças, e o fragmento já resolve); `BroadcastChannel`/`localStorage` para repassar o token (proibido: fora da memória).

## 9. As consultas das sessões e o laço de atualização

**Decisão**: enquanto o quadro está aberto, a página principal consulta `GET /terminals/sessions` com o `startWatcher`
de hoje (intervalo 1 s contado do fim, limite de 2 s por consulta), com um parâmetro novo `parse` (o padrão continua
`parseSnapshot`), e o fecha ao fechar o quadro ou trocar de pasta (FR-025). O tempo de uma sessão nova aparecer fica em
até 1 s mais o do `list-sessions`, dentro dos 5 s do FR-024.

**Por quê**: reaproveita o laço testado, com o aviso de falha e o "um por vez" prontos. A consulta nunca acontece com a
visualização desligada (a página pergunta `GET /terminals/status` uma vez, ao abrir a primeira pasta) nem sem token.

## 10. O tmux falso dos testes

**Decisão**: `tests/fake_tmux.py` é um script Python que um fixture copia para uma pasta temporária como `tmux`
executável (shebang com `sys.executable`), e o servidor o chama pelo caminho. O cenário vem de um arquivo JSON indicado na variável
`FAKE_TMUX_SCENARIO` (sessões, tamanhos, `status`, a versão, saídas de erro). O falso:

- responde `-V`, `list-sessions -F …` (renderizando o `-F` só para as 4 variáveis usadas) e `show-options -v -A -t =x status`;
- recusa qualquer outra coisa com código 2 (assim um argumento inesperado quebra o teste);
- em `attach-session`, valida `-u -T 256,RGB … -r -f ignore-size -t =nome`, exige `isatty(0)`, escreve no PTY uma saída
  conhecida (cores, cursor, texto acentuado, o tamanho recebido por `os.get_terminal_size()`), grava o `argv`, o `TMUX` do ambiente
  (tem de estar ausente) e **tudo o que chegar na entrada** num arquivo de registro, e só sai com `SIGTERM`, `SIGHUP`, fim do arquivo ou
  quando o cenário diz que a sessão acabou.

Assim os testes provam que: os argumentos são os certos e sem shell; nada que o navegador mande chega ao `stdin` do cliente;
o cliente é encerrado ao fechar a conexão; e a sessão (o cenário) segue existindo.

**Alternativas**: simular `subprocess` com mocks (não testa o PTY, a leitura sem bloqueio nem o encerramento);
exigir um tmux de verdade nos testes (não está nesta máquina e deixaria o teste lento e dependente do ambiente).
