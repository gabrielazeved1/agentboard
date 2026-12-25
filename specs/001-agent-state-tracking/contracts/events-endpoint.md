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

Exemplo para o `settings.json` do usuário, que vale para todos os projetos. Os hooks usam timeout
curto e não usam `onFailure: "block"`, para que um servidor desligado ou lento não afete o Claude Code
(FR-015).

```json
{
  "hooks": {
    "SessionStart":      [{ "hooks": [{ "type": "http", "url": "http://127.0.0.1:8765/events", "timeout": 2 }] }],
    "UserPromptSubmit":  [{ "hooks": [{ "type": "http", "url": "http://127.0.0.1:8765/events", "timeout": 2 }] }],
    "PreToolUse":        [{ "hooks": [{ "type": "http", "url": "http://127.0.0.1:8765/events", "timeout": 2 }] }],
    "PostToolUse":       [{ "hooks": [{ "type": "http", "url": "http://127.0.0.1:8765/events", "timeout": 2 }] }],
    "PermissionRequest": [{ "hooks": [{ "type": "http", "url": "http://127.0.0.1:8765/events", "timeout": 2 }] }],
    "Notification":      [{ "hooks": [{ "type": "http", "url": "http://127.0.0.1:8765/events", "timeout": 2 }] }],
    "Stop":              [{ "hooks": [{ "type": "http", "url": "http://127.0.0.1:8765/events", "timeout": 2 }] }],
    "SessionEnd":        [{ "hooks": [{ "type": "http", "url": "http://127.0.0.1:8765/events", "timeout": 1 }] }]
  }
}
```

Esta configuração é feita pelo usuário. A feature não altera o `settings.json`.
