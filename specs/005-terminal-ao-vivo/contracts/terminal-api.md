# Contrato: o servidor dos terminais

O que o servidor expõe a quem fala com `http://127.0.0.1:<porta>/`, e o que ele pede ao tmux. Vale só com `--view-terminals`.
Sem a opção, todas as rotas de terminal respondem "desligada" e nada de terminal sai do servidor. As rotas de hoje
(`/events`, `/state`, `/favicon.ico` e os arquivos da página) **não mudam**, com uma exceção: a CSP de `/terminal.html`
(abaixo).

## Linha de comando

```text
python -m cidadolandia --config cidadolandia.toml [--view-terminals]
```

- `--view-terminals`: liga a visualização. Sem ela, nada muda em relação a hoje. Não existe opção de controle.
- Com a opção, o servidor gera o token e a tela do terminal (a que se redesenha a cada segundo) ganha uma linha:
  `Terminais ao vivo ligados. Abra: http://127.0.0.1:<porta>/#token=<token>`. A linha não vai a `logging`.
- Com a opção e sem tmux (ou com tmux antigo), a tela ganha uma segunda linha avisando (`tmux não encontrado` ou
  `tmux 3.2 ou mais novo é necessário`) e o servidor continua de pé.
- O Uvicorn sobe com `ws_max_size=2048`, e por isso uma primeira mensagem maior fecha a conexão com 1009 antes de chegar ao código.

## Conferências comuns (ordem fixa)

Toda rota `/terminals/*`, exceto `/terminals/status`, faz isto, nesta ordem, e para na primeira que falhar:

1. **Desligada** → recusa. HTTP 403 `{"detail":"visualização desligada"}`. No WebSocket, o aperto de mão termina em 403.
2. **Host**: o `TrustedHostMiddleware` de hoje (`127.0.0.1` e `localhost`, qualquer porta) já recusa os outros, inclusive no WebSocket.
3. **Origin** (só `http://127.0.0.1:<porta>` e `http://localhost:<porta>`): no HTTP, se o cabeçalho vier e for outro →
   403 `{"detail":"origem não permitida"}`. No WebSocket ele é obrigatório, e faltando ou sendo outro o aperto de mão termina em 403.
4. **Token**: HTTP 401 `{"detail":"token inválido"}`. No WebSocket, fecha com 4401 (ver abaixo).
5. **Alvo**: projeto que não está na configuração → 404 `{"detail":"projeto não encontrado"}`. Sessão que não está na lista do projeto →
   WebSocket 4404.

Corpos de erro são fixos: nunca repetem o que o pedido trouxe. A conferência do token usa `secrets.compare_digest`.

## `GET /terminals/status`

Sem token. É a única resposta sobre terminais que não exige token.

```json
{ "enabled": true }
```

`Cache-Control: no-store`. Ligado ou não, o corpo tem só esse campo.

## `GET /terminals/sessions?project=<nome>`

Cabeçalho `Authorization: Bearer <token>`. O `Authorization` não é um cabeçalho simples de CORS: qualquer outro site só o enviaria
depois de um pré-voo `OPTIONS`, que o servidor não responde. Resposta `200`, `Cache-Control: no-store`:

```json
{
  "tmux": "ok",
  "sessions": [
    { "name": "api-dev", "columns": 200, "rows": 50 },
    { "name": "api-testes", "columns": 120, "rows": 40 }
  ]
}
```

- `tmux`: `ok`, `missing` (sem o executável), `old` (menor que 3.2) ou `no_server` (sem servidor do tmux ou sem sessão).
  Qualquer valor diferente de `ok` vem com `sessions` vazia.
- `sessions` na ordem do `list-sessions`, só as do projeto (a pasta de trabalho dentro da do projeto, a de caminho mais
  fundo vence entre projetos aninhados). `columns` e `rows` são os da janela da sessão (sem a barra de status).
- O caminho da sessão **nunca** aparece.
- Cada consulta chama o tmux de novo. O servidor não guarda a lista (fora a versão do tmux, com cache de 30 s).

## `WS /terminals/ws`

### Do navegador (uma única mensagem)

Primeira mensagem, texto, em até 5 s, com até 1 KiB:

```json
{ "type": "open", "token": "<token>", "project": "api", "session": "api-dev" }
```

Os quatro campos são obrigatórios e de tipo texto, e não pode haver outros. Qualquer outra forma fecha com 4400.

**Depois dela, o servidor não aceita mais nada do navegador.** Qualquer mensagem (texto ou binária) fecha a
conexão com 1008, e nada é escrito no PTY. É assim que "o que eu digito não chega à sessão" vale mesmo para um cliente que não
seja a nossa página (FR-014, FR-018).

### Do servidor

| Quadro | Quando | Conteúdo |
| --- | --- | --- |
| texto `{"type":"ready","columns":C,"rows":R}` | depois do `attach`, antes da saída | o tamanho do terminal que a página tem de criar. `R` já inclui a barra de status. |
| binário | sempre que o tmux escreve | bytes da saída do terminal (UTF-8 e sequências de escape), até 64 KiB cada. Vai direto ao `Terminal.write`. |
| texto `{"type":"resize","columns":C,"rows":R}` | o tamanho da janela mudou | a página limpa (`reset`), redimensiona e segue com os quadros binários do cliente novo. |
| texto `{"type":"ended"}` | o cliente do tmux saiu (a sessão acabou) | em seguida o servidor fecha com 1000. |

### Códigos de fechamento

| Código | Quando | A página |
| --- | --- | --- |
| 1000 | depois de `ended` | marca "encerrada" e não reconecta |
| 1008 | mensagem do navegador depois da primeira, ou política violada | mostra erro, não reconecta |
| 1009 | primeira mensagem grande demais | mostra erro, não reconecta |
| 4400 | primeira mensagem inválida ou fora do prazo | mostra erro, não reconecta |
| 4401 | token errado | pede o token e reconecta com o novo |
| 4404 | projeto desconhecido, sessão que não é do projeto, ou tmux sem sessão | "sessão não encontrada", não reconecta |
| 4500 | o cliente do tmux não pôde iniciar | "não foi possível abrir o terminal", tenta de novo como numa queda |
| qualquer outro, ou sem fechamento limpo | queda de rede, servidor reiniciado | marca "desatualizado" e reconecta (1 s, dobrando até 8 s) |

O fechamento nunca traz texto de motivo com dado do pedido.

## O que o servidor pede ao tmux

Sempre por `asyncio.create_subprocess_exec` com lista de argumentos. Nunca há shell, nem `shell=True`, nem uma linha de
comando montada. O ambiente é `PATH`, `HOME`, `LANG`, `LC_ALL`, `TMUX_TMPDIR`, mais `TERM=xterm-256color` e `COLORTERM=truecolor`, e **sem** `TMUX`.

| Para quê | Argumentos (depois do executável `tmux`) | Limite |
| --- | --- | --- |
| versão | `-V` | 2 s |
| listar | `-u list-sessions -F #{session_name}\t#{window_width}\t#{window_height}\t#{pane_current_path}` | 2 s |
| barra de status | `-u show-options -v -A -t =<nome>: status` | 2 s |
| ver | `-u -T 256,RGB attach-session -r -f ignore-size -t =<nome>` | até a conexão fechar |

Não existe nenhum outro comando do tmux no servidor: nada de `send-keys`, `kill-session`, `new-session`, `resize-*`, `select-*`.
Um teste confere que o conjunto de verbos que o código usa é exatamente esse.

## Cabeçalhos de segurança

| Caminho | `Content-Security-Policy` | `X-Content-Type-Options` |
| --- | --- | --- |
| todos, menos `/terminal.html` | `default-src 'self'` (como hoje) | `nosniff` |
| `/terminal.html` | `default-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self' ws://127.0.0.1:<porta> ws://localhost:<porta>` | `nosniff` |

## O que o servidor nunca faz

- Gravar em disco, em log ou na saída o conteúdo dos terminais, o token (fora da linha da tela do terminal) ou o caminho de uma sessão.
- Escrever no PTY, ou ler o que o navegador manda depois da primeira mensagem.
- Agir em sessão que não esteja na lista que ele acabou de ler do tmux.
- Passar nome de projeto ou de sessão por shell.
- Encerrar uma sessão do tmux. Só o cliente dele, que ele mesmo abriu.
