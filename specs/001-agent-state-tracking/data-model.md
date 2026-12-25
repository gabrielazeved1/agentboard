# Data Model: Estado dos agentes por projeto

Tudo fica em memória. Nada é gravado em disco.

## Project

Vem do arquivo de configuração, lido na partida. Não muda enquanto o servidor roda.

| Campo | Regra |
| --- | --- |
| `name` | texto não vazio, único entre os projetos |
| `path` | pasta existente, única entre os projetos, guardada já resolvida (`~` expandido, caminho absoluto) |

## Session

Criada no primeiro evento de uma sessão de projeto cadastrado. Removida em `SessionEnd`.

| Campo | Descrição |
| --- | --- |
| `session_id` | identificador que vem no evento, chave da sessão |
| `project` | nome do projeto a que a sessão pertence |
| `state` | `working`, `waiting` ou `stopped` |
| `last_event_at` | horário do último evento aceito, pelo relógio do `Tracker` |

Não são guardados a pasta de origem, prompts, comandos, caminhos de transcript nem qualquer outro
campo do evento. A pasta serve só para escolher o projeto e é descartada em seguida.

## Event (não é guardado)

Do corpo recebido o servidor lê só quatro campos e descarta o resto.

| Campo | Uso |
| --- | --- |
| `session_id` | escolhe a sessão |
| `cwd` | escolhe o projeto, só quando a sessão ainda não é conhecida |
| `hook_event_name` | escolhe a transição |
| `notification_type` | só em `Notification`, escolhe a transição |

Um evento sem `session_id`, `cwd` ou `hook_event_name` é recusado como inválido, sem mudar nenhum
estado.

## Estados

Estado guardado na sessão: `working`, `waiting`, `stopped`.

Estado mostrado: os três acima e `no_signal`, que é calculado ao mostrar (não é guardado):

```text
sessão ativa (working ou waiting) e agora - last_event_at > limite  →  no_signal
```

Rótulos na tela (português): `working` = trabalhando, `waiting` = esperando você, `stopped` = parado,
`no_signal` = sem sinal.

### Transições da sessão

| Evento | De → Para |
| --- | --- |
| `SessionStart` | (nova) → `stopped`. Se a sessão já existe, só atualiza `last_event_at`. |
| `UserPromptSubmit`, `PreToolUse`, `PostToolUse` | qualquer → `working` |
| `PermissionRequest`, `Notification` de permissão ou formulário | qualquer → `waiting` |
| `Stop` | qualquer → `stopped` |
| `SessionEnd` | a sessão é removida |
| outros eventos | nenhum efeito, nem no `last_event_at` |

Todo evento aceito atualiza `last_event_at`. Uma sessão desconhecida que manda um evento de estado é
criada na hora (spec, Edge Cases). A sessão que sai de `no_signal` por um evento novo passa ao estado
que o evento indica, porque `no_signal` nunca foi guardado.

### Estado do projeto

Resume as sessões do projeto, já com `no_signal` aplicado, com esta prioridade (FR-005):

```text
waiting  >  working  >  no_signal  >  stopped
```

Um projeto sem sessões é `stopped` (FR-006).

## Relação entre as entidades

```text
Project 1 ──── 0..n Session
```

Uma sessão pertence a um só projeto: o de caminho mais longo que contém a pasta do primeiro evento dela ou
a raiz do repositório principal, no caso de worktree (research.md, item 6). Depois disso o projeto não
muda: eventos seguintes da mesma sessão valem para ele, mesmo que a pasta do evento mude. Evento de sessão
desconhecida cuja pasta não é de projeto cadastrado é ignorado e nada é guardado.
