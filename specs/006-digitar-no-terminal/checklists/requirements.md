# Specification Quality Checklist: Digitar no terminal (controle)

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-26
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

## Requirement Completeness

- [x] No [NEEDS CLARIFICATION] markers remain
- [x] Requirements are testable and unambiguous
- [x] Success criteria are measurable
- [x] Success criteria are technology-agnostic (no implementation details)
- [x] All acceptance scenarios are defined
- [x] Edge cases are identified
- [x] Scope is clearly bounded
- [x] Dependencies and assumptions identified

## Feature Readiness

- [x] All functional requirements have clear acceptance criteria
- [x] User scenarios cover primary flows
- [x] Feature meets measurable outcomes defined in Success Criteria
- [x] No implementation details leak into specification

## Notes

- A constituição foi conferida: I (cada história tem teste independente), II (FR-007 a FR-013: controle como opção própria e desligada por padrão, que não liga a visualização nem é ligada por ela, token em todo pedido, origem conferida, só sessões listadas, sem shell, nada de conteúdo em disco ou log), III (FR-012) e IV (FR-023 e FR-024: nem o que se digita nem o token vão a log).
- "tmux" e "shell" aparecem porque são o domínio do pedido. O FR-006 (sem shell, lista de argumentos) repete uma regra obrigatória da constituição, e não uma escolha de implementação. Como enviar as teclas sem mudar o tamanho da sessão (FR-021) fica para o planejamento.
- Esta spec contradiz pontos da 005 (história 4, FR-010, FR-018, FR-019, FR-020, FR-035 e SC-004) e a regra do `CLAUDE.md` que diz que a visualização é somente leitura. O FR-029 e as Assumptions registram isso, e o planejamento precisa atualizar essas regras.
- Decisões tomadas por padrão, sem pergunta: digitar só na aba do terminal (o painel da pasta segue só para ver), o terminal só recebe teclas depois de ir para o foco, só teclado e colagem (mouse fora), Tab e Esc vão à sessão e a saída do foco é outro atalho escrito na tela, as teclas vão ao painel ativo da janela ativa, controle sem visualização só avisa e não impede o servidor de iniciar, limite de colagem de pelo menos 10.000 caracteres (texto maior é recusado inteiro), teclas digitadas sem conexão nunca são enviadas depois.
- Pontos abertos que ficam para o planejamento, sem bloquear a spec: nome e forma da opção de controle, o atalho de saída do foco, o valor exato do limite de colagem e como deixar a digitação mais imediata que 1 segundo.
