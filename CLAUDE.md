# Agentboard

Tela que mostra o estado dos agentes de cada projeto, uma pasta por projeto, com visual limpo e profissional.
Pode mostrar os painéis do tmux dos projetos e, com o controle ligado, enviar texto e teclas a eles.

## Stack

Python 3.12 no servidor, com FastAPI e Uvicorn. Estado em memória, projetos num arquivo TOML.
O estado aparece no terminal e numa página no navegador (HTML, CSS e JavaScript, sem build nem
biblioteca), servida pelo próprio servidor. A página mostra uma pasta por projeto. Os painéis do tmux são
lidos e controlados pelo servidor, que chama o tmux sem shell.
Ver os terminais usa o tmux 3.2 ou mais novo, a biblioteca `websockets` (o Uvicorn precisa dela para
WebSocket) e o xterm.js, copiado para `src/agentboard/web` sem CDN (licença em `THIRD_PARTY.md`).

## Comandos

- Instalar: `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`
- Rodar: `.venv/bin/python -m agentboard --config agentboard.toml` (copie `agentboard.example.toml`)
- Rodar com os terminais: acrescente `--view-terminals`. O servidor gera um token a cada início (e de novo a cada 8 horas),
  grava em `agentboard.token` e mostra na tela do terminal o link `http://127.0.0.1:<porta>/#token=…`. Abra o link ou cole o
  token na página: o acesso vale 8 horas neste navegador (botão Sair para encerrar antes). A tela cheia tem "Voltar às pastas"
  e "Ver o que já foi escrito" (lê o histórico com `capture-pane`, só leitura)
- Rodar com o controle (digitar na aba do terminal): acrescente `--control-terminals` a `--view-terminals`. Sozinha, ela não faz nada
- Testar: `.venv/bin/pytest`
- Testar a tela: `node --test "tests/js/*.test.js"` (precisa do Node 22.7 ou mais novo)
- Ver a tela: `http://127.0.0.1:8765/` com o servidor rodando (a porta é a da configuração)
- Lint e formato: `.venv/bin/ruff check . && .venv/bin/ruff format --check .`

## Regras do projeto

- Ver os painéis do tmux e controlá-los são opções separadas, e as duas vêm desligadas por padrão.
  Ver liga só com `--view-terminals`, e a visualização é somente leitura (`tmux attach -r`).
  Controlar liga só com `--control-terminals` (e exige `--view-terminals`). Só a aba de tela cheia digita, com o terminal em foco:
  o texto vai ao tmux por `send-keys -l`, em `keyboard.py`, e a visualização continua somente leitura (`tmux attach -r`).
  O painel da pasta nunca envia nada.
- Todo pedido de terminal leva o token ou um acesso aberto com ele (o token só em `POST /terminals/login`; depois, o
  cookie do acesso, inclusive no aperto de mão do WebSocket e no controle), e o servidor confere Host e Origin.
- `terminal.html` é a única página com política de segurança mais frouxa (só `style-src 'unsafe-inline'` e
  `connect-src` para o WebSocket da própria porta). O resto fica com `default-src 'self'`.
- O servidor só age em painéis que ele mesmo listou.
- Nenhum comando passa por shell: o tmux é chamado com lista de argumentos.
- Conteúdo de terminal, o que se digita e o acesso nunca são gravados em disco nem em log, e o token nunca vai a log. O token vive
  na memória do servidor e só serve para entrar: a página nunca o guarda. A única cópia em disco é `agentboard.token`, ao lado do
  arquivo de configuração: modo 0600, no `.gitignore`, trocado a cada início e a cada 8 horas e apagado quando o servidor para
  (`token_file.py`). O acesso vive na memória do servidor (só a impressão dele) e, no navegador, num cookie `HttpOnly`,
  `SameSite=Strict`, `Path=/terminals`, que vence em 8 horas.
- O servidor aceita conexões apenas da própria máquina (127.0.0.1).
- Não gravar código, comandos nem segredos vindos dos eventos.
- Falha na tela nunca pode atrapalhar o Claude Code.
- A constituição em `.specify/memory/constitution.md` prevalece sobre estas regras.
- Toda imagem de `src/agentboard/web/img` (hoje a tela não usa nenhuma) precisa de um registro em `images-licenses.toml` (origem, autor
  e licença `MIT` ou `CC0-1.0`).
- Código em inglês, textos da tela em português.
