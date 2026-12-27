# Agentboard

Uma página no navegador que mostra, numa pasta por projeto, **o que o Claude Code está fazendo** em cada um. Se você quiser, ela também mostra os **terminais do tmux** de cada projeto ao vivo e deixa você **digitar neles**.

Tudo roda na sua máquina, em `127.0.0.1`. Nada sai dela.

```
 Claude Code ──hook──▶ curl ──▶ POST /events ─┐
                                              ├──▶ servidor (FastAPI) ──▶ página das pastas
 tmux (sessões do projeto) ◀── tmux attach -r ┘          │
                              send-keys -l (só com controle) ◀── WebSocket ◀── terminal no navegador (xterm.js)
```

## O que ele faz

- **Estado dos agentes.** Cada projeto vira uma pasta com um selo: *trabalhando*, *esperando você*, *parado* ou *sem sinal*. A página se atualiza sozinha.
- **Terminais ao vivo (opcional).** Clique numa pasta para ver as sessões do tmux dela, com cores e cursor. Só leitura.
- **Digitar no terminal (opcional, outra opção).** Na tela cheia, você digita direto, como num terminal normal.

## Requisitos

- Python 3.12 ou mais novo
- Claude Code (é de onde vêm os eventos)
- tmux **3.2 ou mais novo** (`tmux -V`), só se for usar os terminais
- Node 22.7 ou mais novo, só para rodar os testes da página

## Instalar

```sh
git clone https://github.com/gabrielazeved1/agentboard.git
cd agentboard
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
cp agentboard.example.toml agentboard.toml
```

## Dizer quais são os seus projetos

Edite o `agentboard.toml`. Ele fica fora do git, porque tem caminhos da sua máquina.

```toml
[server]
port = 8765              # opcional, padrão 8765

[tracking]
silence_seconds = 300    # sem eventos por esse tempo, o projeto vira "sem sinal"

[[project]]
name = "meu-projeto"
path = "~/projects/meu-projeto"
```

`name` é o que aparece na pasta da tela. `path` é a pasta do projeto: uma sessão do Claude Code ou do tmux aberta nela, ou numa subpasta, conta para esse projeto.

## O hook do Claude Code

É por aqui que o Claude Code conta ao Agentboard o que está fazendo. Cada evento vira um `curl` para `http://127.0.0.1:8765/events`.

- O `|| true` e o tempo limite curto (`-m 2`) garantem que, **com o Agentboard desligado, o Claude Code não sente nada**: sem erro, sem aviso, sem espera.
- O servidor lê só 4 campos do evento (`session_id`, `cwd`, `hook_event_name` e `notification_type`) e **descarta o resto**. Prompts, comandos e código nunca são gravados.
- A resposta é um `204` vazio de propósito: um corpo JSON seria lido pelo Claude Code como decisão do hook, e o Agentboard só observa.

Coloque o bloco abaixo em `~/.claude/settings.json` (vale para **todos** os projetos) ou em `.claude/settings.local.json` de um projeto (só nele). Se você mudar a porta no `agentboard.toml`, mude aqui também.

```json
{
  "hooks": {
    "SessionStart":      [{ "hooks": [{ "type": "command", "command": "curl -s -m 2 -o /dev/null -X POST -H 'Content-Type: application/json' --data-binary @- http://127.0.0.1:8765/events || true", "timeout": 3 }] }],
    "UserPromptSubmit":  [{ "hooks": [{ "type": "command", "command": "curl -s -m 2 -o /dev/null -X POST -H 'Content-Type: application/json' --data-binary @- http://127.0.0.1:8765/events || true", "timeout": 3 }] }],
    "PreToolUse":        [{ "hooks": [{ "type": "command", "command": "curl -s -m 2 -o /dev/null -X POST -H 'Content-Type: application/json' --data-binary @- http://127.0.0.1:8765/events || true", "timeout": 3 }] }],
    "PostToolUse":       [{ "hooks": [{ "type": "command", "command": "curl -s -m 2 -o /dev/null -X POST -H 'Content-Type: application/json' --data-binary @- http://127.0.0.1:8765/events || true", "timeout": 3 }] }],
    "PermissionRequest": [{ "hooks": [{ "type": "command", "command": "curl -s -m 2 -o /dev/null -X POST -H 'Content-Type: application/json' --data-binary @- http://127.0.0.1:8765/events || true", "timeout": 3 }] }],
    "Notification":      [{ "hooks": [{ "type": "command", "command": "curl -s -m 2 -o /dev/null -X POST -H 'Content-Type: application/json' --data-binary @- http://127.0.0.1:8765/events || true", "timeout": 3 }] }],
    "Stop":              [{ "hooks": [{ "type": "command", "command": "curl -s -m 2 -o /dev/null -X POST -H 'Content-Type: application/json' --data-binary @- http://127.0.0.1:8765/events || true", "timeout": 3 }] }],
    "SessionEnd":        [{ "hooks": [{ "type": "command", "command": "curl -s -m 1 -o /dev/null -X POST -H 'Content-Type: application/json' --data-binary @- http://127.0.0.1:8765/events || true", "timeout": 2 }] }]
  }
}
```

Se você já tem `"hooks"` no arquivo, junte os eventos em vez de repetir a chave. O Claude Code lê os hooks quando a sessão começa: abra uma sessão nova depois de mudar.

## Rodar

São três jeitos, do mais fechado ao mais aberto. Ver e controlar são **opções separadas** e vêm **desligadas**.

| Quero… | Comando |
| --- | --- |
| Só o estado dos agentes | `.venv/bin/python -m agentboard --config agentboard.toml` |
| Estado e **ver** os terminais | acrescente `--view-terminals` |
| Estado, ver e **digitar** nos terminais | acrescente `--view-terminals --control-terminals` |

`--control-terminals` sozinha não faz nada: o servidor avisa e ignora. Para parar, Ctrl+C.

Abra `http://127.0.0.1:8765/`. O terminal onde o servidor roda também mostra o estado de cada projeto.

## Os terminais (tmux)

O Agentboard usa o **tmux** para mostrar e controlar os terminais. Ele nunca abre sessões nem encerra as suas.

### Qual sessão aparece em qual pasta

A sessão aparece na pasta do projeto em que o painel dela **está agora**. Abra a sessão dentro da pasta do projeto:

```sh
cd ~/projects/meu-projeto && tmux new-session -s trabalho
```

Se você fizer `cd` para fora do projeto, a sessão some da pasta (a página avisa "Fora do projeto") e volta quando você retornar. Sem sessão, a página explica como abrir uma.

### Ver (`--view-terminals`)

- Clique na pasta: aparece um botão por sessão, e o terminal ao vivo.
- Clique no terminal: a **tela cheia abre numa janela** separada do navegador. Clicar de novo na mesma sessão traz a mesma janela para a frente.
- A visualização é **somente leitura** (`tmux attach -r`): ela nunca escreve na sessão e não muda o tamanho dela.
- **← Voltar às pastas** fecha a janela.
- **Ver o que já foi escrito** abre o histórico da sessão (até 3.000 linhas), em texto, para ler com calma. Lê com `tmux capture-pane`, só leitura. O que já rolou para fora da tela continua lá.
- Fechar a janela **não** encerra a sessão do tmux.

### Digitar (`--control-terminals`)

**Só a janela de tela cheia digita.** O quadro da pasta continua só para ver.

- **Para digitar, clique no terminal.** Antes disso, nada é enviado. A barra diz `Digitando em projeto · sessão`, e o terminal ganha um contorno.
- **Para sair do terminal, aperte Shift+Esc.** Tab, Esc, Enter, setas, Ctrl+C, F1 a F12 e Alt+tecla vão para a sessão, por isso a saída é Shift+Esc.
- Colar (Cmd+V) funciona até 20.000 caracteres. Caracteres de controle escondidos são tirados antes de enviar.
- O mouse nunca chega à sessão.
- Perdeu a conexão? **O que você digita durante a queda nunca é enviado depois.**
- O texto vai ao tmux por `send-keys -l`, como texto literal: o que parece um comando (`;`, `$`, `Enter`, `kill-session`) chega como texto comum, e nenhum comando passa por shell.

A barra de cima diz sempre onde suas teclas vão: *digitando*, *sem foco*, *só para ver*, *sem conexão*, *sessão encerrada*, *fora do projeto* ou *aguardando a conexão*.

## O token

Todo pedido de terminal precisa de um **token**. O servidor gera um novo:

- **a cada início**, e
- **a cada 8 horas**, enquanto roda.

Ele é mostrado no terminal do servidor, junto de um link, e gravado em **`agentboard.token`**, ao lado do `agentboard.toml`. O arquivo é só seu (modo 0600), **nunca vai ao git** e some quando o servidor para.

```sh
cat agentboard.token
```

Cole o token no campo da página, ou abra o link `http://127.0.0.1:8765/#token=…`. Daí em diante vale um acesso de **8 horas** naquele navegador (cookie `HttpOnly`, `SameSite=Strict`). O botão **Sair** encerra antes. Trocar o token não derruba acessos já abertos: eles vencem no prazo deles.

**Quem tiver o token pode ver, e com `--control-terminals` digitar, nas suas sessões.** Não o compartilhe.

## Segurança, em resumo

- O servidor só aceita conexões da própria máquina (`127.0.0.1`) e confere `Host` e `Origin` de todo pedido. Outro site aberto no navegador é recusado.
- Ver e controlar são opções separadas, desligadas por padrão.
- O servidor só age em sessões que o tmux acabou de listar e que estão na pasta de um projeto cadastrado.
- O tmux é chamado com lista de argumentos, nunca por shell.
- Conteúdo de terminal, o que você digita e o acesso nunca são gravados em disco nem em log. O token só existe em disco no `agentboard.token`, que o `.gitignore` protege.
- Falha na tela nunca atrapalha o Claude Code.

## Problemas comuns

| Sintoma | O que fazer |
| --- | --- |
| A pasta fica sempre em "parado" | O hook está ligado? A porta é a mesma do `agentboard.toml`? Abriu uma sessão **nova** do Claude Code depois de configurar? O Claude Code está numa pasta cadastrada? |
| A pasta não mostra o terminal | Rodou com `--view-terminals`? A sessão do tmux está dentro da pasta do projeto? Veja `tmux ls` e `tmux -V` (3.2 ou mais novo). |
| A página pede o token | O servidor reiniciou e gerou outro. Pegue o novo em `agentboard.token`. |
| Digitar não faz nada | Está na janela de tela cheia? Clicou no terminal? O servidor tem `--control-terminals`? Leia a barra. |
| A porta está em uso | Outro servidor está rodando. Mude `port` no `agentboard.toml` e nos hooks. |

## Desenvolvimento

| Tarefa | Comando |
| --- | --- |
| Testes do servidor | `.venv/bin/pytest` |
| Testes da página | `node --test "tests/js/*.test.js"` |
| Lint e formato | `.venv/bin/ruff check . && .venv/bin/ruff format --check .` |

Stack: Python 3.12, FastAPI, Uvicorn e `websockets` no servidor. A página é HTML, CSS e JavaScript puros, sem build nem CDN, com o [xterm.js](https://xtermjs.org/) copiado para o repositório. As regras do projeto estão em [`CLAUDE.md`](CLAUDE.md) e [a constituição](.specify/memory/constitution.md), e cada feature tem a sua especificação em [`specs/`](specs/). O projeto usa o [Spec Kit](https://github.com/github/spec-kit).

## Licença

MIT, em [`LICENSE`](LICENSE). Material de terceiros (xterm.js e Spec Kit) em [`NOTICE`](NOTICE) e [`THIRD_PARTY.md`](THIRD_PARTY.md).
