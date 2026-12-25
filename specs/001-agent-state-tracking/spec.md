# Feature Specification: Estado dos agentes por projeto

**Feature Branch**: não criada (spec em `specs/001-agent-state-tracking`)

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "quero saber o estado dos agentes de cada projeto sem alternar entre terminais. O sistema recebe os eventos dos hooks do Claude Code e guarda o estado de cada projeto cadastrado (nome e pasta): trabalhando, esperando você, parado ou sem sinal. Várias sessões podem existir no mesmo projeto; se alguma espera por mim, o projeto aparece com esperando. Sessões em worktrees contam no mesmo projeto. Sem eventos por um tempo, uma sessão ativa vira sem sinal. Eventos de pastas não cadastradas são ignorados. Nesta feature não há tela gráfica, o estado aparece no terminal."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ver o estado de cada projeto no terminal (Priority: P1)

Eu cadastro meus projetos (nome e pasta). Enquanto os agentes trabalham em vários terminais, olho para um único lugar no terminal e vejo cada projeto com seu estado: trabalhando, esperando você ou parado.

**Why this priority**: É o motivo da feature. Sem isso não há como saber o estado dos agentes sem alternar entre terminais.

**Independent Test**: Cadastrar um projeto, enviar eventos de uma sessão dessa pasta (começou a trabalhar, pediu algo a mim, terminou) e conferir que o terminal mostra o estado certo a cada evento.

**Acceptance Scenarios**:

1. **Given** um projeto cadastrado sem sessões, **When** olho o terminal, **Then** ele aparece como parado.
2. **Given** um projeto cadastrado, **When** uma sessão da pasta dele começa a trabalhar, **Then** o projeto aparece como trabalhando.
3. **Given** uma sessão trabalhando, **When** ela precisa de uma resposta ou permissão minha, **Then** o projeto aparece como esperando você.
4. **Given** uma sessão trabalhando ou esperando, **When** ela termina o que fazia, **Then** o projeto aparece como parado.
5. **Given** vários projetos cadastrados, **When** olho o terminal, **Then** vejo todos de uma vez, cada um com nome e estado.

---

### User Story 2 - Várias sessões e worktrees no mesmo projeto (Priority: P2)

Um projeto pode ter várias sessões ao mesmo tempo, inclusive em worktrees. O estado do projeto resume todas elas: se qualquer sessão espera por mim, o projeto aparece como esperando você.

**Why this priority**: Sem isso o estado mostrado pode esconder uma sessão que está esperando por mim, e é justamente isso que não posso perder.

**Independent Test**: Abrir duas sessões no mesmo projeto, uma delas numa worktree, deixar uma trabalhando e outra esperando, e conferir que o projeto aparece como esperando você.

**Acceptance Scenarios**:

1. **Given** um projeto com uma sessão trabalhando e outra esperando, **When** olho o terminal, **Then** o projeto aparece como esperando você.
2. **Given** um projeto com uma sessão esperando e outra trabalhando, **When** a sessão que esperava termina, **Then** o projeto aparece como trabalhando.
3. **Given** uma sessão numa worktree de um projeto cadastrado, **When** ela envia eventos, **Then** eles contam no mesmo projeto e não aparece um projeto novo.
4. **Given** um projeto com duas sessões, **When** as duas estão paradas, **Then** o projeto aparece como parado.

---

### User Story 3 - Sessão que some vira sem sinal (Priority: P3)

Se uma sessão ativa para de mandar eventos por um tempo, não sei mais o que ela está fazendo. O projeto deve me dizer isso (sem sinal) em vez de continuar mostrando um estado velho.

**Why this priority**: Evita confiar num estado desatualizado, mas só importa depois que o estado básico funciona.

**Independent Test**: Deixar uma sessão trabalhando sem enviar eventos além do tempo limite e conferir que o projeto passa a sem sinal. Enviar um evento novo e conferir que o estado volta ao normal.

**Acceptance Scenarios**:

1. **Given** uma sessão trabalhando, **When** passa o tempo limite sem eventos, **Then** o projeto aparece como sem sinal.
2. **Given** uma sessão sem sinal, **When** chega um novo evento dela, **Then** o projeto volta a mostrar o estado que o evento indica.
3. **Given** uma sessão parada, **When** passa o tempo limite sem eventos, **Then** o projeto continua parado, porque não havia nada ativo para perder.
4. **Given** uma sessão esperando você, **When** passa o tempo limite sem eventos, **Then** o projeto aparece como sem sinal.

---

### User Story 4 - Ignorar pastas não cadastradas (Priority: P3)

Sessões de pastas que não cadastrei não devem aparecer, nem mudar o que vejo, nem deixar registro.

**Why this priority**: Mantém a tela limpa e evita guardar dados de projetos que não escolhi acompanhar.

**Independent Test**: Enviar eventos de uma pasta não cadastrada e conferir que nada muda no terminal e nada é guardado sobre ela.

**Acceptance Scenarios**:

1. **Given** uma pasta não cadastrada, **When** chega um evento dela, **Then** o terminal não muda.
2. **Given** uma pasta não cadastrada, **When** chega um evento dela, **Then** nada sobre essa sessão é guardado.

---

### Edge Cases

- Chega um evento de uma sessão que o sistema ainda não conhecia (por exemplo, a sessão começou antes do sistema): ela passa a contar a partir desse evento.
- Chega um evento malformado ou incompleto: é descartado sem derrubar o sistema e sem mudar nenhum estado.
- Uma sessão termina de vez: ela deixa de contar para o projeto.
- Uma sessão conhecida passa a mandar eventos de outra pasta (ela mudou de pasta, mesmo para fora de qualquer projeto cadastrado): a sessão permanece no projeto onde começou, e os eventos continuam valendo para ele. Assim ela não fica presa em trabalhando sem receber o evento de parada.
- Dois projetos cadastrados com pastas aninhadas (uma dentro da outra): o evento conta para o projeto cuja pasta é a mais específica.
- Chegam eventos fora de ordem ou muito rápidos: o estado final reflete o último evento recebido de cada sessão.
- O sistema está desligado enquanto o Claude Code roda: o Claude Code segue funcionando normalmente.
- Dois projetos cadastrados com o mesmo nome ou a mesma pasta: o cadastro é recusado com uma mensagem clara.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: O sistema DEVE manter uma lista de projetos cadastrados, cada um com nome e pasta.
- **FR-002**: O sistema DEVE receber os eventos que o Claude Code emite e atribuir cada evento a uma sessão e, por meio da pasta da sessão, a um projeto cadastrado. A sessão permanece no projeto onde começou: eventos de uma sessão já conhecida valem para esse projeto, mesmo que a pasta do evento mude.
- **FR-003**: O sistema DEVE calcular, para cada sessão, um destes estados: trabalhando, esperando você, parado ou sem sinal.
- **FR-004**: O sistema DEVE mostrar, para cada projeto cadastrado, um destes estados: trabalhando, esperando você, parado ou sem sinal.
- **FR-005**: O estado do projeto DEVE resumir todas as suas sessões com esta prioridade: esperando você, depois trabalhando, depois sem sinal, depois parado.
- **FR-006**: Um projeto cadastrado sem nenhuma sessão ativa DEVE aparecer como parado.
- **FR-007**: Sessões cujas pastas são worktrees de um projeto cadastrado DEVEM contar no mesmo projeto.
- **FR-008**: Uma sessão ativa (trabalhando ou esperando você) sem eventos além do tempo limite DEVE passar a sem sinal. Uma sessão parada não muda.
- **FR-009**: Um novo evento de uma sessão sem sinal DEVE tirá-la desse estado e aplicar o estado que o evento indica.
- **FR-010**: Eventos de pastas não cadastradas DEVEM ser ignorados, quando a sessão ainda não é conhecida: não mudam o que é mostrado e nada sobre eles é guardado.
- **FR-011**: O estado de todos os projetos DEVE aparecer no terminal, numa única tela, e atualizar sozinho quando o estado muda.
- **FR-012**: O sistema NÃO DEVE guardar código, comandos, textos de prompts nem segredos que venham nos eventos. Só guarda o que é preciso para o estado: identificador da sessão, projeto, estado e horário do último evento.
- **FR-013**: O sistema DEVE aceitar eventos apenas da própria máquina.
- **FR-014**: O sistema NUNCA DEVE executar comandos dos agentes nem alterar o que eles fazem. Ele só observa.
- **FR-015**: Uma falha do sistema (desligado, erro ou evento inválido) NUNCA DEVE atrapalhar nem atrasar o Claude Code.
- **FR-016**: Textos mostrados no terminal DEVEM estar em português.
- **FR-017**: O tempo limite para sem sinal DEVE ter um valor padrão e poder ser alterado por quem usa o sistema.

### Key Entities *(include if feature involves data)*

- **Projeto**: algo que o usuário cadastrou para acompanhar. Tem nome e pasta. Tem um estado, que resume suas sessões.
- **Sessão**: uma execução de agente do Claude Code que pertence a um projeto. Tem identificador, pasta de origem (a do projeto ou a de uma worktree dele), estado e horário do último evento.
- **Evento**: um aviso do Claude Code sobre uma sessão. Tem sessão, pasta, tipo e horário. O sistema usa o tipo para decidir o estado e não guarda mais nada do conteúdo.
- **Estado**: trabalhando, esperando você, parado ou sem sinal. Vale para sessão e para projeto.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Com vários agentes rodando, o usuário vê o estado de todos os projetos cadastrados em uma única tela, sem abrir nenhum outro terminal.
- **SC-002**: Uma mudança de estado aparece no terminal em até 2 segundos depois do evento que a causou.
- **SC-003**: Em 100% dos casos de teste com várias sessões, o projeto aparece como esperando você quando qualquer uma das sessões espera.
- **SC-004**: Uma sessão ativa sem eventos aparece como sem sinal em até 5 segundos depois de passar o tempo limite.
- **SC-005**: Eventos de pastas não cadastradas não alteram a tela e não deixam nenhum registro em 100% dos casos de teste.
- **SC-006**: Com o sistema desligado, travado ou com falha, o Claude Code continua funcionando sem erro e nenhum evento o atrasa por mais de 2 segundos.
- **SC-007**: Nenhum código, comando, prompt ou segredo vindo de eventos aparece em dados guardados ou em logs.

## Assumptions

- Os eventos vêm dos hooks do Claude Code, que já são configurados fora desta feature. Esta feature só recebe os eventos.
- "Esperando você" é quando a sessão pede permissão ou resposta. "Parado" é quando a sessão terminou o que fazia ou não tem sessão ativa.
- O cadastro de projetos é uma lista que o usuário mantém, por exemplo num arquivo. Uma tela de cadastro fica fora do escopo.
- O tempo limite padrão para sem sinal é de 5 minutos. Ele pode ser alterado (FR-017).
- O estado fica na memória enquanto o sistema roda. Se o sistema reiniciar, o estado recomeça vazio e as sessões reaparecem quando mandarem um novo evento.
- Uma pasta conta como worktree de um projeto quando é uma worktree do mesmo repositório da pasta cadastrada.
- Uma tela gráfica (a cidade em pixel art) fica para uma feature futura. Esta só mostra texto no terminal.
- Um único usuário usa o sistema, na própria máquina.
