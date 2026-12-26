# Contrato: página e endpoint de estado

Duas rotas novas, as duas só de leitura. O `POST /events` da feature 001 continua como está, em
[../../001-agent-state-tracking/contracts/events-endpoint.md](../../001-agent-state-tracking/contracts/events-endpoint.md).

Todas as rotas passam pelo mesmo filtro de `Host`: só `127.0.0.1` ou `localhost` (com ou sem porta).
Outro valor recebe `400`.

## `GET /state`

Devolve o estado atual de todos os projetos cadastrados. É chamado pela página a cada segundo.

- **Endereço**: `http://127.0.0.1:<porta>/state`
- **Corpo da requisição**: nenhum.

### Resposta `200`

Cabeçalhos: `Content-Type: application/json`, `Cache-Control: no-store`.

```json
{
  "projects": [
    { "name": "cidadolandia", "state": "working", "label": "trabalhando" },
    { "name": "outro-projeto", "state": "stopped", "label": "parado" }
  ]
}
```

| Campo | Tipo | Observação |
| --- | --- | --- |
| `projects` | lista | um item por projeto cadastrado, na ordem do arquivo de configuração. Vazia só se não houver projeto cadastrado. |
| `projects[].name` | texto | nome do projeto |
| `projects[].state` | texto | `working`, `waiting`, `stopped` ou `no_signal` |
| `projects[].label` | texto | `trabalhando`, `esperando você`, `parado` ou `sem sinal` |

Nada além disso: nenhuma pasta, sessão, identificador nem horário.

### Outras respostas

| Status | Quando |
| --- | --- |
| `400` | `Host` não local |
| `405` | método diferente de `GET` (e `HEAD`) |
| `500` | falha inesperada ao montar a resposta. A página trata como conexão perdida. Não afeta o `POST /events`. |

## `GET /`

Entrega a página. Também respondem `GET` as páginas e arquivos abaixo, todos estáticos:

| Caminho | Tipo de conteúdo |
| --- | --- |
| `/` (e `/index.html`) | `text/html` |
| `/screen.css` | `text/css` |
| `/favicon.ico` | sem conteúdo (`204`): a página não tem ícone, e a resposta evita um `404` |
| `/state.js`, `/watcher.js`, `/main.js` | `text/javascript` |

Qualquer outro caminho recebe `404`. Qualquer método que não seja `GET` ou `HEAD` recebe `405`.

## Cabeçalhos de todas as respostas

| Cabeçalho | Valor | Para quê |
| --- | --- | --- |
| `Content-Security-Policy` | `default-src 'self'` | a página só carrega o que vem do próprio servidor (FR-021) |
| `X-Content-Type-Options` | `nosniff` | o navegador respeita o tipo de conteúdo declarado |

Não há cabeçalhos CORS: outra origem não consegue ler o `/state`.

## Garantias

- O `/state` não faz I/O: lê o `Tracker` em memória. Responde em milissegundos e não bloqueia o `POST /events`.
- O estado devolvido é o mesmo que o terminal mostra no mesmo instante, porque os dois leem
  `Tracker.project_states()`.
- Nada do que chega nos eventos (código, comandos, prompts, segredos) é lido, guardado nem devolvido.
- O log de acesso continua desligado, então os pedidos por segundo não deixam rastro.
