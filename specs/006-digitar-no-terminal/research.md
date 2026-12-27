# Research: Digitar no terminal (controle)

Nenhuma dúvida da Technical Context ficou aberta. O que segue é cada decisão, o porquê e o que foi descartado. Onde está escrito
"medido", o teste foi feito com o **tmux 3.8a de verdade** desta máquina, num servidor isolado (`TMUX_TMPDIR` próprio, que foi derrubado depois).

## 1. Como as teclas chegam à sessão

**Decisão**: `tmux -u send-keys -t =<sessão>: -l -- <texto>`, chamado com lista de argumentos. O `<texto>` são os bytes que o xterm.js
produz para cada tecla (`\x1b[A` para a seta, `\x03` para Ctrl+C, `\r` para Enter, o caractere para o resto), e não nomes de teclas.

**Por quê**:
- `-l` diz ao tmux que o argumento é texto, sem procurar nome de tecla. `Enter`, `C-c` e `kill-session` chegam como letras (FR-006).
- `send-keys` entrega ao painel, **sem passar pela tabela de teclas do cliente**, então Ctrl+B não é o prefixo do tmux.
- O xterm.js já sabe o que cada tecla vira (modo de cursor da aplicação, modificadores, Shift+Tab, F1 a F12, Alt). O servidor não precisa de tabela de teclas.
- O alvo `=nome:` é o mesmo que o `show-options` da 005 já usa: nome exato, janela ativa, painel ativo (FR-021).
- Funciona no tmux 3.2: `-l` é muito mais antigo que isso.

**Medido** (cada item num painel rodando `cat -v`):

| Enviado com `send-keys -l` | Resultado |
| --- | --- |
| `-n Enter C-c kill-session $(x) \`y\` ;&\|>"'\` (começa com hífen) | chegou igual, sem apertar tecla nem rodar comando |
| `\x1b[A\x1b[B\x1b[C\x1b[D`, `\x1b[Z`, `\x1bb` | chegaram como `^[[A…`, `^[[Z`, `^[b` |
| `ação ñ 🙂` (com `-u`) | chegou igual |
| `\r` | virou Enter |
| `\x02d` (Ctrl+B, d) | a sessão **não** foi solta: o painel recebeu os dois bytes. Sem prefixo |
| `\x03` (Ctrl+C) | o `cat` terminou, como num terminal |
| tamanho da janela antes e depois | `80x20` nos dois |

**Alternativas descartadas**:
- *Escrever no PTY de um cliente sem `-r`*: o tmux leria Ctrl+B como prefixo, e `Ctrl+B :` abre a linha de comandos dele, que roda o que eu digitar
  (inclusive `run-shell`). Contraria o FR-006 e o princípio II. O `viewer.py` também passaria a ter escrita.
- *`send-keys` com nomes de teclas* (`Enter`, `Up`, `C-c`): exigiria uma tabela de teclas própria e erraria o modo de cursor da aplicação.
- *`send-keys -H` (hexadecimal)*: só aceita ASCII, então acentos e emoji não passam.

**Correção na implementação (2026-12-27)**: o teste acima foi feito sem cliente ligado à sessão. Com o cliente de ver da 005
(`attach -r -f ignore-size`) ligado, que é sempre o caso quando se digita pela aba, o tmux 3.8a toma esse cliente como alvo do
`send-keys` e recusa com `client is read-only`, qualquer que seja o alvo (`=nome:`, `%id`, `@id`). Com `-c ""` (nenhum cliente:
o nome vazio não casa com cliente algum) o tmux segue sem cliente alvo e entrega ao painel. A forma final é
`tmux -u send-keys -c "" -t =<sessão>: -l -- <texto>`. Conferido no tmux 3.8a com um cliente `-r` ligado
(`tests/test_real_tmux.py::test_typing_works_while_the_read_only_viewer_is_attached`). O changelog do tmux não diz desde quando
o `send-keys` aceita `-c` nem desde quando recusa cliente somente leitura: num tmux entre 3.2 e 3.7 falta conferir. Se lá o `-c`
não existir, o envio falha, a página avisa e nada chega à sessão.

## 2. O texto aparece em `ps`

O argumento do processo `tmux` pode ser lido por outros usuários da máquina enquanto o processo vive (alguns milissegundos). Para uma senha digitada
na sessão isso é um vazamento local.

**Decisão**: aceitar e registrar. A constituição (II) manda texto e teclas irem **como argumentos**, e o projeto é de um usuário só, no
próprio computador.

**Alternativa descartada**: `tmux load-buffer -b <nome> -` (texto pelo stdin) seguido de `paste-buffer -b <nome> -d -r`. Esconde do `ps`, mas o
texto passa a existir num buffer do servidor do tmux (visível em `show-buffer`) por um instante, são dois comandos por envio (e um buffer nomeado
que pode colidir), e a colagem tem regras próprias para quebras de linha. Troca um vazamento por outro, dobra as chamadas e foge da constituição.

## 3. O tamanho do pedido ao tmux

**Medido**: `send-keys -l` com 4.000, 8.000 e 16.000 caracteres ASCII passa. Com 20.000, o tmux responde `command too long` (o cliente fala com o servidor por
mensagens de até 16 KiB). Com 3.000 emojis (12.000 bytes) passa, com 4.500 (18.000 bytes) falha.

**Decisão**: o servidor divide o que recebe em pedaços de **até 8.000 bytes UTF-8**, sem partir um caractere ao meio, e os envia em
sequência, um pedido do tmux por vez. A margem de 8 KiB cobre o nome da sessão e os outros argumentos. A colagem de 20.000 caracteres vira, no pior caso (4 bytes cada), dez pedidos em ordem.

**Limite de uma mensagem**: `MAX_PASTE_CHARS = 20.000` (a página recusa mais que isso) e `MAX_MESSAGE_CHARS = 20.100` no servidor (margem para as marcas de colagem, que a página
acrescenta). 20.000 cumpre o mínimo de 10.000 do FR-005 e cabe numa mensagem de até ~80 KB de UTF-8. O servidor recusa o que passar disso (fecha a conexão) e a página nunca o envia.

## 4. O protocolo: o mesmo WebSocket, com um campo `mode`

**Decisão**: a primeira mensagem ganha o campo **opcional** `mode`, com `"view"` ou `"control"`. Sem `mode`, vale a 005, sem nenhum quadro novo.
Com `mode`, o servidor manda, logo depois do primeiro `ready`, o quadro `{"type":"control","enabled":<bool>}`: se o controle está ligado no servidor.
A conexão só aceita mensagens `input` quando abriu com `mode: "control"` **e** o controle está ligado.

**Por quê**:
- Uma só rota, uma só conferência de token, origem e sessão. Nada para duplicar nem para esquecer (FR-011 a FR-013).
- O quadro `control` só sai depois do token aceito, então a tela só sabe se o controle está ligado depois dele (FR-010).
- O painel da pasta abre com `mode: "view"` e recebe `enabled: true` para poder dizer "para digitar, abra em tela cheia" (FR-007). Se ele mandar `input`, é 1008.
- Os testes da 005 não mudam: sem `mode`, os quadros são os mesmos, byte a byte.

**Recusas** (todas fecham a conexão, sem texto de motivo): `input` em conexão `view`, ou com o controle desligado, ou binário, ou fora do formato → **1008**.
Mensagem maior que o limite → 1008. Fila acima de 200.000 caracteres sem ser entregue → 1008.

**Alternativa descartada**: uma rota `/terminals/control`. Duplicaria origem, token, busca da sessão e vigia, e abriria um segundo cliente do tmux para a mesma sessão.

## 5. O que o navegador pode e não pode mandar

O xterm.js 6.0.0 copiado foi lido (`xterm.mjs`) para saber o que ele gera sozinho:

| O que o xterm faz | Efeito | O que a página faz |
| --- | --- | --- |
| Com `disableStdin: true` não emite nada em `onData`. | É como hoje a visualização é muda. | `disableStdin: !control`: o terminal da aba com controle ligado emite dados, o do quadro e o sem controle continuam mudos. |
| Sem histórico de rolagem (`scrollback: 0`), a **roda do mouse vira setas** (`ESC [ A`/`B`) em `onData`. | A rolagem chegaria à sessão (FR-008). | `attachCustomWheelEventHandler(() => false)`: o xterm ignora a roda. A rolagem da página continua nativa. |
| Com o mouse ligado pelo programa (o tmux o liga com `set -g mouse on`), clique e arrasto viram relatórios de mouse em `onData` (e `onBinary`). | O mouse chegaria à sessão. | Não assina `onBinary` e **descarta** em `onData` o que for, por inteiro, um relatório de mouse (SGR, urxvt, X10) ou de foco (`ESC[I`, `ESC[O`). |
| `terminal.paste(texto)` converte `\n` em `\r` e põe as marcas de colagem se o programa as pediu. | É a colagem certa para a sessão. | A página intercepta o evento `paste`, valida e limpa o texto, e chama `terminal.paste(limpo)`. |
| `attachCustomKeyEventHandler` roda antes do xterm tratar a tecla. | Dá para tirar uma tecla do caminho. | Usado só para o atalho de sair do terminal (item 6). |

**Colagem**: a página recusa de uma vez (aviso, nada enviado) o texto com mais de 20.000 caracteres. Antes de colar, remove os caracteres de controle exceto
`\t`, `\n` e `\r` (faixas `U+0000–0008`, `U+000B`, `U+000C`, `U+000E–001F`, `U+007F–009F`). Isso fecha o ataque em que um texto copiado de uma página traz `ESC[201~` e fecha a
marca de colagem para soltar comandos. Vale só para colar (a spec registra isso em Assumptions).

**Alternativa descartada**: parar os eventos de mouse e roda na fase de captura do contêiner. Tiraria também a seleção de texto com o mouse. O filtro em `onData` mantém a seleção.

## 6. Foco, saída do terminal e "sem foco"

**Decisão**: o terminal só envia com o foco do `textarea` do xterm. A aba não pede foco ao abrir. Entra-se com clique ou com Tab até o `textarea` do xterm (que só é parada de Tab com o controle ligado).
**Sair é Shift+Esc**, escrito na barra, tratado em `attachCustomKeyEventHandler` (a tecla não chega à sessão): tira o foco do `textarea` e leva o foco ao texto de estado.

**Por quê Shift+Esc**: um terminal não distingue Shift+Esc de Esc, então nenhum programa da sessão perde uma tecla que já tinha. Tab e Esc têm de ir à sessão, então não servem de saída (FR-018).
A constante fica num lugar só (`EXIT_KEY` em `terminal-keyboard.js`), para trocar se algum navegador a tomar.

**Voltar ao primeiro plano**: o navegador devolve o foco ao último elemento quando a janela volta, e a aba voltaria a enviar teclas sem eu pedir. Por isso o módulo tira o
foco do `textarea` em `window blur` e em `visibilitychange` para oculto (FR-017, cenário 7 da história 6).

**Campos da própria página**: o campo do token é um `<input>` fora do xterm, e o xterm só ouve o próprio `textarea`, então o que se digita ali nunca vira dado de terminal (FR-019).

## 7. A sessão é conferida antes de enviar

O vigia da 005 relê a lista a cada 2 s. Uma sessão pode sair do projeto (um `cd`) entre duas leituras, e as teclas iriam a uma sessão que já não é do projeto.

**Decisão**: a entrega confere que a sessão **ainda é do projeto** antes de enviar, relendo a lista se a última conferência tem mais de **1 s**
(`VALIDATION_SECONDS`). Digitar sem parar custa uma leitura por segundo, e a primeira tecla depois de uma pausa custa uma leitura (~10 ms).
Se a conferência falha ou a sessão não está mais lá, o lote é descartado, a página recebe `input_failed`, e o vigia encerra a conexão em até 2 s.

**Alternativa descartada**: confiar só no vigia de 2 s (a janela seria de 2 s). Conferir toda tecla (dobra os processos do tmux por tecla).

## 8. Ordem, fila e falhas

**Decisão**: cada conexão com controle tem uma fila e **uma** tarefa de entrega. Ela junta o que está na fila, divide em pedaços (item 3), confere a sessão (item 7) e
chama o tmux **um pedaço por vez**. Teclas seguradas e colagens saem na ordem, e a junção reduz os processos do tmux quando se digita rápido.

- A tarefa vive enquanto a conexão vive (não é reiniciada quando a janela muda de tamanho e o cliente de ver recomeça).
- Falha de um pedaço (tmux com erro, tempo esgotado, sessão que sumiu): o resto do lote é descartado, o servidor manda `{"type":"input_failed"}`
  (sem texto) e registra só `tmux send-keys failed with exit code N`. **Sem nova tentativa.** O próximo `input` é tratado normalmente.
- A conexão fecha: o que estava na fila **não é entregue**. Nada digitado numa queda é enviado depois (FR-020).
- Fila acima de 200.000 caracteres: 1008.

## 9. Sessão encerrada e sessão fora do projeto

Hoje o vigia dá a sessão por encerrada quando ela some da lista **do projeto**, o que mistura as duas coisas. **Decisão**: quando o vigia conclui isso, ele relê a lista do tmux uma vez:
se o nome ainda existe fora do projeto, manda `{"type":"left"}`; senão, `{"type":"ended"}` como hoje. Em ambos fecha com 1000. Só conexões abertas com `mode` recebem `left`: as sem `mode` continuam
recebendo `ended`, e os testes da 005 não mudam.

## 10. A opção de linha de comando e o aviso

**Decisão**: `--control-terminals`, ao lado de `--view-terminals`. `TerminalAccess` ganha `control: bool`, que só pode ser verdadeiro com `enabled`. O aviso da tela do servidor (que se redesenha a cada segundo)
ganha uma linha: `Controle ligado: quem tiver o token pode digitar nas sessões.` Sem `--view-terminals`, a tela do servidor ganha `O controle não tem efeito sem --view-terminals.`
e nenhum terminal é servido (FR-009).

**`ws_max_size`**: 2 KiB como hoje, e **128 KiB** só com o controle ligado (cabe uma colagem de 20.100 caracteres em UTF-8 e JSON). A primeira mensagem continua limitada a 1 KiB pelo código.

## 11. O tmux falso e os testes

O `tests/fake_tmux.py` ganha o verbo `send-keys`: confere que o argv é exatamente `-u send-keys -c "" -t =<nome>: -l -- <texto>`, que a sessão existe, anota o texto em hexadecimal
(`{"event":"keys","hex":…}`) e aceita `send_failure` e `send_delay` no cenário. O cliente de ver que ele imita continua anotando o `stdin`: o teste de que ele fica vazio vale também com digitação.
O tmux de verdade entra em `tests/test_real_tmux.py` (já pula sem tmux): texto literal, Ctrl+B sem efeito, Ctrl+C, tamanho igual, e uma colagem acima de 16 KiB em pedaços.
A parte de navegador (xterm de verdade: roda, mouse, colagem, foco) só se confere à mão, no quickstart, porque o xterm precisa de um DOM.
