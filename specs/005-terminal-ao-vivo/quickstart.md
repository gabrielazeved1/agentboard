# Quickstart: validar o terminal ao vivo

Dois blocos: o que roda sozinho (com o tmux falso) e o que se confere à mão com um tmux de verdade e um navegador.
Os contratos estão em [contracts/](./contracts/) e as entidades em [data-model.md](./data-model.md).

## Pré-requisitos

- Python 3.12, Node 22.7 ou mais novo, o ambiente do projeto (`.venv`) e, **depois da sua aprovação**, `websockets` instalado
  (`.venv/bin/pip install -e ".[dev]"` já traz).
- Para a parte manual: **tmux 3.2 ou mais novo** (`tmux -V`) e um navegador atual. A parte manual já foi feita uma vez, com o tmux 3.8a e
  o Firefox, contra o servidor real (a tabela está em [checklists/requirements.md](./checklists/requirements.md), seção `## Cobertura`).
  Falta conferir Chrome, Safari, leitor de tela, uso só pelo teclado e um tmux entre 3.2 e 3.7.

## 1. Testes automáticos

```sh
.venv/bin/pytest
node --test "tests/js/*.test.js"
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

Resultado esperado: tudo verde, e os arquivos novos de `tests/` (lista em [test-changes.md](./test-changes.md)) entre os executados.
Nenhum teste precisa de tmux, de rede ou de navegador.

## 2. Subir o servidor com a visualização (manual)

```sh
cp cidadolandia.example.toml cidadolandia.toml      # ajuste os caminhos para pastas reais
.venv/bin/python -m cidadolandia --config cidadolandia.toml --view-terminals
```

Esperado: a tela do terminal mostra os projetos e a linha
`Terminais ao vivo ligados. Abra: http://127.0.0.1:8765/#token=…`. Rodar de novo troca o token.
Sem `--view-terminals`, a linha não aparece.

Em outro terminal, abra duas sessões na pasta de um projeto cadastrado (a segunda numa subpasta):

```sh
cd ~/projects/meu-projeto && tmux new-session -d -s api-dev
cd ~/projects/meu-projeto/src && tmux new-session -d -s api-testes
```

## 3. Roteiro por história

**História 1, ver ao vivo.**
Abra o link da tela do servidor (o `#token=` some da barra de endereço na hora). Clique na pasta `meu-projeto`.
Esperado: dois botões (`api-dev`, `api-testes`) e o terminal de `api-dev`.

- Na sessão, rode `ls --color`, `printf '\e[38;2;255;100;0mlaranja\e[0m\n'`, `printf 'ação 🙂 漢字\n'` e `vim`. Esperado: o mesmo texto, as cores
  de 256 e de 24 bits, acentos, emoji e caracteres largos alinhados, a barra de status do tmux e o cursor no lugar certo, em até 1 s.
- Clique em `api-testes`: o terminal troca. Crie `tmux new-session -d -s outra` na pasta do projeto: o botão aparece em até 5 s.
- `tmux resize-window -t api-dev -x 100 -y 30` (ou redimensione o terminal que a usa): o desenho acompanha o tamanho novo.
- A janela do navegador menor que o terminal: rolagem na tela, sem reorganizar linhas.

**História 2, tela cheia.**
Clique no terminal (ou use "Abrir em tela cheia" com o teclado). Esperado: uma aba nova com o terminal ocupando a página toda, título
`meu-projeto · api-dev — Cidadolândia`, e a barra de endereço **sem** `token=`. Clique de novo no terminal da mesma sessão: a mesma aba vem
à frente, e nenhuma nova abre. Clique em `api-testes` e no terminal dela: abre outra aba. Recarregue uma aba de tela cheia: pede o token.
Bloqueie pop-ups para o endereço e clique: aparece o aviso do bloqueio.

**História 3, ligado e token.**
Reinicie sem `--view-terminals` e clique na pasta: aparece "desligada". Com a opção, abra `http://127.0.0.1:8765/` sem `#token`: pede o token.
Um token errado dá a mensagem de erro. Reinicie o servidor com a página aberta: a tela pede o token novo.
Outro site: com o servidor ligado, abra qualquer página `file://` ou de outro endereço e rode no console
`new WebSocket("ws://127.0.0.1:8765/terminals/ws")`. Esperado: recusado (403 no aperto de mão), mesmo que você cole o token na mensagem.
`curl -i http://127.0.0.1:8765/terminals/sessions?project=meu-projeto` dá 401, e com `-H "Origin: https://exemplo.com"` dá 403.

**História 4, só leitura.**
Com o terminal à vista, digite, cole, aperte Enter, Ctrl+C, Esc e setas, role o mouse e clique. Esperado: nada muda na sessão
(`tmux capture-pane -p -t api-dev` igual ao de antes) e o servidor não registra nada. Confira também `tmux list-clients`: aparece um cliente
com `read-only`, e `tmux display -p -t api-dev '#{window_width}x#{window_height}'` não mudou.

**História 5, fechar não encerra.**
Feche a aba de tela cheia, depois o quadro (`Fechar terminal`), depois o navegador. `tmux ls` ainda lista as sessões e o programa roda.
`tmux list-clients` não lista mais o cliente do servidor.

**História 6, projeto sem sessão.**
Clique numa pasta sem sessão: aparece a explicação com `tmux new-session -s nome-da-sessão`, sem o caminho da pasta. Abra a sessão na pasta:
o botão aparece sozinho em até 5 s. Rode com o tmux fora do `PATH`: a mesma explicação, sem erro técnico.

**História 7, sessões e conexão.**
`tmux kill-session -t api-dev` com o terminal à vista: a marca "encerrada" e o último conteúdo, sem reconexão.
Pare o servidor: aparecem o aviso e a marca de desatualizado em até 5 s. Religue **sem** reiniciar a página: o aviso some e o terminal volta
em até 10 s (como o token mudou, a tela pede o novo, e isso é o esperado, porque o servidor reiniciou).

## 4. Itens do tmux que o plano não pôde conferir

Se algum falhar, ajusta-se o código, e não o contrato (as funções são pequenas e testadas com o falso):

| Item | Como conferir | Se falhar |
| --- | --- | --- |
| `attach-session -r -f ignore-size` não mexe no tamanho da janela de quem usa a sessão | `tmux display -p -t api-dev '#{window_width}x#{window_height}'` antes e depois de abrir a tela | trocar por `-f ignore-size,read-only` ou conferir a versão |
| `-T 256,RGB` dá 24 bits | `printf '\e[38;2;255;100;0mx'` aparece laranja puro | usar `COLORTERM` e `terminal-features` |
| `show-options -v -A -t =x status` devolve `on`, `off` ou número | rodar à mão | ler `#{status}` no `list-sessions` |
| `pane_current_path` no `list-sessions` | `tmux list-sessions -F '#{pane_current_path}'` mostra a pasta | trocar por `display-message -p -t =x` |
| O cliente funciona sem terminal de controle e sem `SIGWINCH` (por isso o reinício no tamanho novo) | a história 1 (resize) | usar `preexec_fn` com `setsid` e `TIOCSCTTY` |
| CSP da `terminal.html` libera o xterm e o WebSocket em Chrome, Firefox e Safari | console do navegador sem erros de CSP, com cores | ajustar o `connect-src` |

## 5. Limites conhecidos, para o leitor

- As 16 cores básicas seguem o tema do xterm, e não o do seu terminal. As de 256 e de 24 bits são idênticas.
- Só o socket padrão do tmux (`-L` e `-S` ficam fora). O servidor remove `TMUX` do ambiente do cliente.
- Um cliente anexado zera os alertas de atividade e campainha da janela atual e aparece em `list-clients`.
- Enquanto um terminal está à vista, um `tmux send-keys` vindo de um processo **sem terminal** (script, cron) pode responder
  `client is read-only`, porque o tmux usa o cliente anexado mais recente como alvo. Quem roda o comando num terminal próprio, ou com um
  cliente normal anexado, não é afetado. Foi visto no tmux 3.8a.
- Quando a sessão acaba, o tmux limpa a tela antes de sair. O servidor para de repassar bytes a partir daí, então a tela mantém o último
  quadro desenhado, sem o `[exited]`.
- O histórico do navegador pode guardar o endereço com `#token=` da primeira abertura. O token vale só até o servidor reiniciar.
