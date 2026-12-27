# Quickstart: validar o controle (digitar no terminal)

Dois blocos: o que roda sozinho (com o tmux falso e, onde há tmux, com o de verdade) e o que se confere à mão com um navegador.
Os contratos estão em [contracts/](./contracts/) e as entidades em [data-model.md](./data-model.md).

## Pré-requisitos

- Python 3.12, Node 22.7 ou mais novo, o ambiente do projeto (`.venv`). **Nenhuma dependência nova.**
- Para a parte manual: tmux 3.2 ou mais novo (`tmux -V`) e um navegador atual. Os atalhos abaixo assumem macOS (Cmd copia e cola).
  Chrome, Safari, Firefox, leitor de tela e Windows ou Linux ficam por conferir.

## 1. Testes automáticos

```sh
.venv/bin/pytest
node --test "tests/js/*.test.js"
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

Esperado: tudo verde, com `test_keyboard.py`, `test_terminal_control.py` e `terminal-keyboard.test.js` entre os executados, e os testes de `test_real_tmux.py`
rodando se há tmux (senão, pulados). Nenhum teste de servidor precisa de rede nem de navegador.

## 2. Subir o servidor com o controle (manual)

```sh
cp cidadolandia.example.toml cidadolandia.toml      # ajuste os caminhos para pastas reais
.venv/bin/python -m cidadolandia --config cidadolandia.toml --view-terminals --control-terminals
```

Esperado na tela do servidor: o link `Terminais ao vivo ligados. Abra: http://127.0.0.1:8765/#token=…` e a linha
`Controle ligado: quem tiver o token pode digitar nas sessões.`

Com só `--control-terminals`: a tela mostra `O controle não tem efeito sem --view-terminals.` e nenhum terminal é servido.
Só com `--view-terminals`: como na 005, e sem a linha de controle.

Abra duas sessões do tmux em pastas de projetos diferentes:

```sh
cd ~/projects/projeto-a && tmux new-session -d -s sessao-a
cd ~/projects/projeto-b && tmux new-session -d -s sessao-b
```

## 3. Roteiro por história

**História 1, digitar.** Abra o link, clique na pasta do `projeto-a`, clique no terminal do quadro (abre a tela cheia). Na aba nova:

- Nada é enviado até você clicar no terminal. Digite sem clicar: a sessão não muda e a barra diz `O teclado não está indo ao terminal…`.
- Clique no terminal. A barra diz `Digitando em projeto-a · sessao-a…` e a área ganha o contorno contínuo.
- Digite `echo oi` e Enter: o resultado aparece em até 1 s. Rode `sleep 100` e aperte Ctrl+C: o comando para.
- Abra `vim`: setas, Esc, `:q` e Enter funcionam. No shell, Tab completa um nome, Shift+Tab e F1 a F12 chegam (confira com `cat -v`), e Alt+B anda uma palavra (zsh/bash).
- Digite `ação ñ 🙂`: aparece certo. Segure uma letra: a repetição chega na ordem.
- Em `tmux display -p '#{window_width}x#{window_height}'` o tamanho é o mesmo de antes de digitar.
- Cmd+T abre uma aba do navegador, e nada vai à sessão.

**História 2, controle e token.**

- Reinicie só com `--view-terminals`: a aba mostra o terminal, o texto `…: só para ver, o controle está desligado…` e a tag `Somente leitura`. Digitar não chega à sessão.
- Com o controle ligado, a aba pede o token a cada recarga. Um token errado é recusado.
- No quadro da pasta (iframe), digitar, colar, rolar e clicar não chegam à sessão, e a dica `O controle está ligado: clique no terminal para abrir em tela cheia e digitar.` aparece.
- Sem cabeçalho de origem certo, o servidor recusa. Confira com `curl` e um `Origin` de outro site:

```sh
curl -si -H "Origin: http://evil.example" -H "Connection: Upgrade" -H "Upgrade: websocket" \
  -H "Sec-WebSocket-Version: 13" -H "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==" \
  http://127.0.0.1:8765/terminals/ws | head -1
```

Esperado: `HTTP/1.1 403`.

**História 3, onde estou digitando.** Abra as duas sessões em duas abas. Cada uma mostra o seu `projeto · sessão` na barra e no título. Clique numa, depois na outra: só a que está em foco diz `Digitando`.
Dê nomes longos às sessões (60 letras): a barra continua legível.

**História 4, nada gravado.**

Na aba, digite e cole `MARCADOR-DIGITADO-123` e uma senha falsa. Depois:

```sh
grep -rl "MARCADOR-DIGITADO-123" . --exclude-dir=.git --exclude-dir=.venv
```

Esperado: nenhum arquivo. A tela do servidor e o armazenamento do navegador (Ferramentas do desenvolvedor, Armazenamento) também não têm o texto.

**História 5, colar.**

- Cole `echo '$(whoami)' "a;b" | cat; Enter C-c kill-session` seguido de Enter: a sessão mostra o texto igual, sem rodar `whoami` nem apertar nada.
- Cole 3 linhas: chegam as 3, na ordem.
- Cole um texto com 20.001 caracteres (`python3 -c "print('a'*20001)" | pbcopy`): aparece `Texto grande demais para colar…` e a sessão não muda.
- Cole um texto com Esc escondido (`printf 'ls\033[201~; echo X' | pbcopy`): o Esc não chega.

**História 6, entrar e sair.**

- Clique no terminal, aperte Shift+Esc: o estado vira `O teclado não está indo ao terminal…`, Tab volta a andar pela página, e nada chegou à sessão.
- Tab e Esc, com o terminal em foco, vão à sessão (num `cat -v`).
- Com o terminal em foco, troque de aba do navegador e volte: o estado é `unfocused` e as teclas não chegam até você clicar.
- Digite o token no campo da página: não vai à sessão.

**História 7, sem sessão e sem conexão.**

- `tmux kill-session -t sessao-a` com a aba em foco: `…: sessão encerrada, nada que você digitar será enviado.` Digitar não vai a lugar nenhum.
- Mude a pasta da sessão para fora do projeto (`cd /tmp`): `…: a sessão saiu da pasta do projeto…`
- Pare o servidor, digite na aba (aparece `Sem conexão…`), religue e a aba se reconecta: nada do que você digitou durante a queda aparece na sessão.

## 4. O que só se confere à mão (o xterm precisa de um DOM)

Estes três pontos dependem do comportamento do xterm.js no navegador, e os testes automáticos só provam que a página o configura:

1. **Roda do mouse**: no `vim` (tela alternativa) ou no `less`, rolar sobre o terminal da aba **não** move nada na sessão.
2. **Mouse do tmux**: com `tmux set -g mouse on`, clicar e arrastar na aba **não** muda o painel nem seleciona nada na sessão. Selecionar texto com o mouse na página continua funcionando.
3. **Colagem**: Cmd+V cola. Um programa que liga a colagem protegida (`printf '\e[?2004h'; cat -v`) recebe `^[[200~…^[[201~` em volta do texto.

## 5. Limpar

```sh
tmux kill-session -t sessao-a; tmux kill-session -t sessao-b
```

Pare o servidor com Ctrl+C no terminal dele.
