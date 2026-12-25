# Implementation Plan: Estado dos agentes por projeto

**Branch**: não criada (spec em `specs/001-agent-state-tracking`) | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

## Summary

Um servidor local recebe os eventos dos hooks do Claude Code por HTTP (`POST /events`, só em
127.0.0.1), atribui cada evento a um projeto cadastrado e guarda o estado de cada sessão em
memória. O mesmo processo redesenha a cada segundo, no próprio terminal, uma tabela com o estado
de cada projeto. O estado "sem sinal" não é guardado: é calculado na hora de mostrar, comparando o
horário do último evento com o tempo limite. O servidor responde sempre com resposta vazia, para o
Claude Code nunca receber instrução nenhuma dele, e os hooks usam timeout curto para que um
servidor desligado ou lento não afete o Claude Code.

## Technical Context

**Language/Version**: Python 3.12 (`tomllib` da biblioteca padrão lê a configuração)

**Primary Dependencies**: FastAPI e Uvicorn, sem extras. Não entram bibliotecas para terminal nem para
configuração.

**Storage**: N/A. O estado fica só em memória. A lista de projetos vem de um arquivo TOML lido na
partida.

**Testing**: pytest. Os testes de HTTP usam o `TestClient` do FastAPI, que exige `httpx2` só em
desenvolvimento (aprovado, ver research.md, item 10).

**Target Platform**: macOS e Linux, na máquina do usuário.

**Project Type**: serviço local (web-service) com saída em terminal, num projeto único.

**Performance Goals**: mudança de estado visível em até 2 s (SC-002) e sem sinal em até 5 s depois do
limite (SC-004). A tela é redesenhada a cada 1 s. Cada evento é tratado sem I/O além de poucas
consultas de arquivo ao resolver a pasta.

**Constraints**: ouvir só em 127.0.0.1. Responder em milissegundos e sem corpo, mesmo com o terminal
travado (a escrita da tela roda fora do laço de eventos). Nunca gravar nem
logar o conteúdo dos eventos. Falha do servidor não pode afetar o Claude Code.

**Scale/Scope**: um usuário, dezenas de projetos e de sessões no máximo.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Como o plano atende | Resultado |
| --- | --- | --- |
| I. Toda feature tem teste | pytest cobre o estado, a resolução de pastas e worktrees, a configuração, a tela e o endpoint HTTP, com eventos de exemplo sem código nem segredos. | Passa |
| II. A cidade só observa | O endpoint responde `204` sem corpo, então o Claude Code não recebe decisão nenhuma. Nada é executado: nem comando dos agentes, nem `git`. Os worktrees são reconhecidos lendo o arquivo `.git`. | Passa |
| III. Servidor só local | O servidor liga em `127.0.0.1` (valor fixo, só a porta é configurável) e rejeita `Host` que não seja local. | Passa |
| IV. Sem código nem segredos em log | Só quatro campos do evento são lidos. O log de acesso do Uvicorn fica desligado, o corpo nunca é logado, e a resposta de erro de validação não repete o que foi enviado. Um teste procura um texto marcador em tudo que é guardado ou escrito. | Passa |
| V. Nada é mesclado sem revisão | Processo, não código: a implementação vai numa branch e só entra na `main` com a sua revisão. | Passa |

Depois do desenho da fase 1 a avaliação continua igual: nenhum item mudou.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-state-tracking/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── events-endpoint.md
│   └── config-file.md
└── tasks.md             # criado por /speckit-tasks
```

### Source Code (repository root)

```text
pyproject.toml                  # dependências, pytest e Ruff
cidadolandia.example.toml       # exemplo de configuração, vai para o git
cidadolandia.toml               # configuração real, fica fora do git

src/cidadolandia/
├── __main__.py                 # lê a configuração, monta o app e sobe o Uvicorn
├── config.py                   # lê e valida o TOML
├── projects.py                 # pasta do evento → projeto cadastrado (inclui worktrees)
├── tracker.py                  # sessões, transições de estado, estado do projeto
├── api.py                      # app FastAPI com POST /events
└── display.py                  # monta o texto da tabela e redesenha no terminal

tests/
├── fixtures/events/            # exemplos de eventos, sem código nem segredos
├── conftest.py                 # carrega eventos de exemplo e relógio falso
├── test_config.py
├── test_projects.py
├── test_tracker.py
├── test_display.py
├── test_api.py
├── test_main.py
└── test_privacy.py             # procura um texto marcador em tudo que é guardado ou escrito
```

**Structure Decision**: projeto único em `src/`. Cada arquivo faz uma coisa, e `tracker.py` e
`projects.py` não conhecem HTTP nem terminal, então são testados sem servidor. Não há camada de
serviço nem de repositório: o estado é um dicionário.

## Complexity Tracking

Sem violações da constituição. Nada a justificar.
