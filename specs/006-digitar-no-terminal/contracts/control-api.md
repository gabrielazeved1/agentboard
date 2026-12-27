# Contrato: o servidor do controle

O que muda no que o servidor expõe e no que ele pede ao tmux. Parte do [contrato da 005](../../005-terminal-ao-vivo/contracts/terminal-api.md),
que continua valendo em tudo o que não está aqui. As rotas HTTP (`/terminals/status`, `/terminals/sessions`) **não mudam**.

## Linha de comando

```text
python -m cidadolandia --config cidadolandia.toml [--view-terminals] [--control-terminals]
```

| Opções | O que acontece |
| --- | --- |
| nenhuma | como hoje: nenhum terminal |
| `--view-terminals` | como na 005: só ver. Nenhuma tecla é aceita |
| `--view-terminals --control-terminals` | ver e digitar na aba do terminal. A tela do servidor mostra o link com o token e `Controle ligado: quem tiver o token pode digitar nas sessões.` |
| `--control-terminals` sozinha | **não liga nada**. Nenhum terminal é servido nem aceita tecla. A tela do servidor mostra `O controle não tem efeito sem --view-terminals.` O servidor sobe normalmente |

- A opção não está no arquivo de configuração: é só de linha de comando, como `--view-terminals`.
- Com `--control-terminals` (e `--view-terminals`), o Uvicorn sobe com `ws_max_size=131072` (128 KiB). Sem ela, continua `2048`.
  A primeira mensagem continua limitada a 1 KiB pelo código.
- Nenhuma dessas linhas vai a `logging`.

## `WS /terminals/ws`: o que muda

### A primeira mensagem

```json
{ "type": "open", "token": "<token>", "project": "api", "session": "api-dev", "mode": "control" }
```

`mode` é **opcional**, de tipo texto, `"view"` ou `"control"`. Os quatro campos de antes continuam obrigatórios, e nenhum outro é aceito.
`mode` com outro valor, ou com outro tipo, fecha com 4400, como qualquer primeira mensagem inválida.
Sem `mode` a conexão é `view`, e **nada** abaixo é enviado a ela: o protocolo é o da 005, quadro por quadro.

### Quadros novos do servidor (só se o `open` trouxe `mode`)

| Quadro | Quando |
| --- | --- |
| `{"type":"control","enabled":true}` ou `…false` | uma vez, depois do primeiro `ready`. `enabled` é se o controle está ligado no servidor |
| `{"type":"left"}` | a sessão saiu da pasta do projeto, mas ainda existe no tmux. Em seguida o servidor fecha com 1000 |
| `{"type":"input_failed"}` | um lote de teclas não foi entregue. Sem texto, sem motivo |

`ended` continua como era (a sessão acabou) e fecha com 1000. Quem abriu sem `mode` recebe `ended` também no caso de `left`.

### A mensagem nova do navegador

```json
{ "type": "input", "data": "ls -la\r" }
```

Aceita **só** se a conexão abriu com `mode: "control"` e o servidor tem o controle ligado. Texto, até 20.100 caracteres, `data` não vazio, sem `\x00`, UTF-8 válido, e
nenhum outro campo. `data` são os bytes que um terminal mandaria (`\r` para Enter, `\x1b[A` para a seta, `\x03` para Ctrl+C).

| Situação | O servidor |
| --- | --- |
| conexão `view`, ou controle desligado, ou mensagem binária, ou formato inválido, ou maior que o limite | fecha com **1008**. Nada é entregue |
| fila de entrega com mais de 200.000 caracteres | fecha com 1008 |
| `input` válido | entrega à sessão (abaixo) e **não responde** (sem eco, sem confirmação) |
| entrega que falha | manda `input_failed`, descarta o resto do lote e **não tenta de novo** |

Qualquer mensagem de uma conexão `view`, depois da primeira, continua sendo 1008 (história 4 da 005 para o painel da pasta).
O token vale pela conexão: é conferido na primeira mensagem, e cada `input` herda a conexão. Sem token certo não há conexão.

### Códigos de fechamento

Os da 005 não mudam. 1008 passa a cobrir também o `input` que o servidor não aceita. Nenhum código novo.

## A entrega de teclas

Para cada lote, na ordem:

1. **Conferir a sessão**: se a última conferência tem mais de 1 s, o servidor lê a lista do tmux e exige que a sessão da conexão continue sendo do projeto
   (a mesma regra da 005). Se não, o lote é descartado e vem `input_failed`.
2. **Dividir** em pedaços de até 8.000 bytes UTF-8, sem partir um caractere.
3. **Enviar** cada pedaço, um por vez, esperando o anterior. O resto do lote é descartado se um pedaço falhar.

Se a conexão fecha no meio, o que falta **não é enviado**.

## O que o servidor pede ao tmux

Sempre por `asyncio.create_subprocess_exec` com lista de argumentos, sem shell, no mesmo ambiente limpo da 005 (sem `TMUX`). A tabela da 005 ganha uma linha:

| Para quê | Argumentos (depois do executável `tmux`) | Limite |
| --- | --- | --- |
| digitar | `-u send-keys -c "" -t =<nome>: -l -- <texto>` | 2 s por pedaço |

- `-c ""` não nomeia cliente nenhum. Sem ele o tmux toma como alvo o cliente `attach -r` da visualização, ligado à mesma sessão, e
  recusa com `client is read-only` (medido no tmux 3.8a, ver research.md, item 1).
- `<nome>` vem da conexão, e já foi conferido contra a lista. `<texto>` vem da mensagem. Nenhum dos dois passa por shell nem é montado numa linha de comando.
- `-l` entrega o texto como está. `--` impede que um texto que começa com `-` seja lido como opção.
- `-t =<nome>:` é a janela ativa, o painel ativo: o mesmo que o terminal mostra com o cursor.
- O verbo `send-keys` aparece **só** em `keyboard.py`. O cliente de ver continua `attach-session -r -f ignore-size` e não recebe nada.
- Continuam sem existir: `kill-session`, `kill-server`, `new-session`, `resize-*`, `select-*`, `detach-client`, `run-shell`, `pipe-pane`, `load-buffer`, `paste-buffer`.

## O que o servidor nunca faz com o que se digita

- Gravar em disco, em log, na saída do terminal onde ele foi iniciado ou numa exceção. O registro de uma falha diz `tmux send-keys failed with exit code N` e mais nada.
- Devolver ao navegador (eco, confirmação, texto de erro).
- Guardar além da fila da conexão. A fila some quando a conexão fecha, entregue ou não.
- Agir em sessão que não esteja na lista que ele leu há no máximo 1 s, como do projeto da conexão.
- Mudar o tamanho, a janela ou o painel ativo da sessão, ou encerrá-la.
