# Contrato: endpoint de eventos

Único endpoint do servidor. É chamado pelos hooks do Claude Code, que enviam o JSON do evento.

## `POST /events`

- **Endereço**: `http://127.0.0.1:<porta>/events` (porta padrão `8765`, configurável)
- **Cabeçalho**: `Content-Type: application/json`
- **Cabeçalho `Host`**: só `127.0.0.1` ou `localhost` (com ou sem porta). Outros valores recebem `400`.

### Corpo

O JSON completo do evento do hook. O servidor lê apenas estes campos e ignora o resto:

| Campo | Tipo | Obrigatório | Observação |
| --- | --- | --- | --- |
| `session_id` | texto | sim | |
| `cwd` | texto | sim | |
| `hook_event_name` | texto | sim | |
| `notification_type` | texto | não | só em `Notification` |

### Respostas

| Status | Quando | Corpo |
| --- | --- | --- |
| `204` | evento válido, seja de projeto cadastrado, de pasta não cadastrada ou de tipo ignorado | vazio |
| `422` | faltou um campo obrigatório ou o JSON é inválido | `{"detail": "evento inválido"}` (mensagem fixa, sem repetir o que foi enviado) |
| `400` | `Host` não local | texto fixo |

Eventos de pastas não cadastradas respondem `204` como os outros e não deixam rastro (FR-010). O
`204` sem corpo é de propósito: um corpo JSON seria lido pelo Claude Code como decisão do hook, e a
cidade só observa (FR-014).

## Configuração dos hooks (fora do servidor)

Exemplo para o `settings.json` do usuário (todos os projetos) ou para o `.claude/settings.local.json`
de um projeto. Cada hook roda um `curl` que termina sempre com sucesso (`|| true`) e tem limite de tempo
(`-m 2`), para que um servidor desligado ou lento não afete o Claude Code nem mostre aviso de falha
(FR-015). O motivo de não usar o hook do tipo `http` está em [research.md](../research.md), item 1.

O comando recebe o JSON do evento na entrada padrão (`--data-binary @-`) e não imprime nada.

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

Esta configuração é feita pelo usuário. A feature não altera o `settings.json`.
