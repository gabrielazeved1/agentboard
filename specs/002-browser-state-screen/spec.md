# Feature Specification: Tela de estado no navegador

**Feature Branch**: `feature/tela-cidade` (spec em `specs/002-browser-state-screen`)

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Quero ver no navegador um bloco para cada projeto cadastrado, com nome e estado, com uma cor para cada estado. A tela atualiza sozinha quando o estado muda e deixa claro quando perde a conexão com o servidor. Ela só observa e funciona apenas no meu computador. Pixel art fica para uma próxima feature."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ver todos os projetos num só lugar do navegador (Priority: P1)

Eu abro a tela no navegador e vejo um bloco para cada projeto cadastrado. Cada bloco mostra o nome do projeto e o estado dele (trabalhando, esperando você, parado ou sem sinal), com uma cor diferente para cada estado.

**Why this priority**: É o motivo da feature. Sem isso o estado dos agentes continua preso ao terminal e não dá para deixar uma janela aberta ao lado do trabalho.

**Independent Test**: Cadastrar dois ou mais projetos, abrir a tela e conferir que há um bloco por projeto, cada um com nome, estado em texto e a cor do estado atual.

**Acceptance Scenarios**:

1. **Given** três projetos cadastrados, **When** abro a tela, **Then** vejo três blocos, cada um com o nome do projeto e o estado dele.
2. **Given** projetos em estados diferentes, **When** olho a tela, **Then** cada estado tem uma cor própria e projetos no mesmo estado têm a mesma cor.
3. **Given** um projeto sem nenhuma sessão ativa, **When** abro a tela, **Then** o bloco dele aparece como parado.
4. **Given** um projeto com uma sessão esperando e outra trabalhando, **When** olho a tela, **Then** o bloco mostra o mesmo estado que o terminal mostraria (esperando você).
5. **Given** nenhum projeto cadastrado, **When** abro a tela, **Then** vejo uma mensagem clara dizendo que não há projetos cadastrados, e não uma tela em branco.

---

### User Story 2 - A tela atualiza sozinha (Priority: P1)

Quando o estado de um projeto muda, o bloco dele muda de estado e de cor sem eu recarregar a página nem fazer nada.

**Why this priority**: Uma tela que precisa ser recarregada não substitui alternar entre terminais. A atualização sozinha é o que faz a tela valer a pena.

**Independent Test**: Com a tela aberta, enviar eventos que mudam o estado de um projeto e conferir que só o bloco dele muda, sem recarregar a página.

**Acceptance Scenarios**:

1. **Given** a tela aberta com um projeto parado, **When** uma sessão dele começa a trabalhar, **Then** o bloco passa a trabalhando, com a cor correspondente, sem eu recarregar a página.
2. **Given** a tela aberta, **When** o estado de um projeto muda, **Then** os blocos dos outros projetos continuam como estavam.
3. **Given** uma sessão ativa que deixa de mandar eventos além do tempo limite, **When** o projeto passa a sem sinal, **Then** o bloco muda sozinho, também sem eu recarregar a página.
4. **Given** a tela aberta em uma aba que não está à vista, **When** volto a ela, **Then** ela mostra o estado atual e não o de quando saí.

---

### User Story 3 - Saber quando a tela perdeu a conexão (Priority: P2)

Se a tela perde a conexão com o servidor, ela me diz isso de forma clara e visível. Os estados que ficaram na tela não podem passar por atuais, porque eu poderia confiar num "parado" que já não é verdade.

**Why this priority**: Uma tela que continua mostrando um estado velho sem avisar é pior do que nenhuma tela. Só importa depois que o básico funciona.

**Independent Test**: Com a tela aberta, desligar o servidor e conferir que aparece o aviso de conexão perdida e que os blocos deixam de parecer atuais. Ligar o servidor de novo e conferir que a tela volta ao normal sozinha.

**Acceptance Scenarios**:

1. **Given** a tela aberta e conectada, **When** o servidor deixa de responder, **Then** aparece um aviso de conexão perdida em lugar bem visível.
2. **Given** a conexão perdida, **When** olho os blocos, **Then** eles estão visivelmente marcados como desatualizados, de um jeito que não se confunde com nenhum dos quatro estados.
3. **Given** a conexão perdida, **When** o servidor volta, **Then** a tela se reconecta sozinha, sem eu recarregar a página, o aviso some e os blocos mostram o estado atual, inclusive mudanças que aconteceram durante a queda.
4. **Given** a conexão perdida, **When** o servidor continua fora por muito tempo, **Then** a tela segue tentando reconectar e o aviso continua à vista.
5. **Given** a tela aberta sem nunca ter conseguido conectar, **When** o servidor está desligado, **Then** aparece o aviso de conexão perdida, e não uma lista vazia nem blocos inventados.

---

### User Story 4 - Só observar e só neste computador (Priority: P2)

A tela é só para olhar. Ela não tem nenhum controle que dê ordens a agentes, e só abre no meu computador.

**Why this priority**: São regras do projeto, mas não mudam o que vejo no dia a dia. Precisam estar garantidas desde a primeira versão.

**Independent Test**: Abrir a tela a partir do próprio computador e conferir que funciona. Tentar abrir a partir de outro endereço da rede e conferir que não responde. Procurar na tela algum botão ou campo que envie algo aos agentes e conferir que não existe.

**Acceptance Scenarios**:

1. **Given** o servidor rodando, **When** abro a tela pelo próprio computador, **Then** ela abre normalmente.
2. **Given** o servidor rodando, **When** outro computador da rede tenta abrir a tela, **Then** a conexão é recusada.
3. **Given** a tela aberta, **When** procuro como interagir com os agentes, **Then** não há botão, campo nem atalho que envie comandos ou texto a nenhuma sessão.

---

### Edge Cases

- O servidor reinicia com a tela aberta: a tela mostra a conexão perdida e, quando o servidor volta, reconecta sozinha e mostra o estado novo (que recomeça vazio, como definido na feature 001).
- Muitos projetos cadastrados: todos continuam visíveis e legíveis, com rolagem se não couberem numa tela.
- Nome de projeto muito longo: o bloco continua legível e não quebra o desenho dos outros.
- Abro a tela em mais de uma aba ou janela ao mesmo tempo: todas mostram o mesmo estado e todas atualizam.
- Vários projetos mudam de estado quase ao mesmo tempo: todos os blocos refletem o estado final correto.
- A conexão cai e volta várias vezes seguidas: o aviso aparece e some de acordo com a conexão real, sem ficar preso nem piscar sem parar.
- Uma resposta do servidor chega incompleta ou inválida: a tela trata como falha de conexão e não mostra estado inventado.
- O estado de um projeto muda para um valor que a tela não conhece: o bloco aparece marcado como desconhecido, e não some nem derruba a tela.
- Daltonismo ou tela em tons de cinza: o estado também aparece escrito no bloco, então a cor nunca é a única forma de distinguir.
- O servidor está desligado ou falha: o Claude Code segue funcionando normalmente (a tela não muda essa regra).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: O sistema DEVE oferecer uma tela que se abre no navegador.
- **FR-002**: A tela DEVE mostrar um bloco para cada projeto cadastrado, e nenhum para projetos não cadastrados.
- **FR-003**: Cada bloco DEVE mostrar o nome do projeto e o estado dele, em texto, usando os mesmos quatro estados da feature 001: trabalhando, esperando você, parado e sem sinal.
- **FR-004**: Cada estado DEVE ter uma cor própria, e a mesma cor DEVE valer para todos os projetos naquele estado. As cores dos quatro estados DEVEM ser distinguíveis entre si.
- **FR-005**: A cor NUNCA DEVE ser a única forma de mostrar o estado: o texto do estado DEVE aparecer sempre.
- **FR-006**: O estado mostrado DEVE ser o mesmo que o sistema calcula para o projeto (inclusive a prioridade entre sessões e o sem sinal da feature 001).
- **FR-007**: A tela DEVE atualizar sozinha quando o estado de um projeto muda, sem recarregar a página e sem ação minha.
- **FR-008**: A atualização DEVE mexer só nos blocos que mudaram.
- **FR-009**: Ao abrir a tela, ela DEVE mostrar o estado atual de todos os projetos, e não esperar a próxima mudança para aparecer.
- **FR-010**: A tela DEVE detectar a perda de conexão com o servidor e mostrar um aviso claro, visível sem rolar a página.
- **FR-011**: Com a conexão perdida, os blocos DEVEM aparecer marcados como desatualizados, de um jeito diferente dos quatro estados.
- **FR-012**: A tela DEVE tentar reconectar sozinha, repetidamente, enquanto o servidor estiver fora.
- **FR-013**: Ao reconectar, a tela DEVE remover o aviso e mostrar o estado atual de todos os projetos, inclusive o que mudou durante a queda.
- **FR-014**: Se a lista de projetos estiver vazia, a tela DEVE mostrar uma mensagem clara em vez de uma tela em branco.
- **FR-015**: A tela NUNCA DEVE oferecer controle que envie comandos, texto ou qualquer ordem a uma sessão ou agente. Ela só observa.
- **FR-016**: O servidor DEVE servir a tela apenas para conexões da própria máquina.
- **FR-017**: A tela DEVE mostrar apenas nome e estado do projeto. Ela NÃO DEVE mostrar nem guardar código, comandos, prompts, caminhos de pastas ou segredos.
- **FR-018**: Todos os textos da tela DEVEM estar em português.
- **FR-019**: Uma falha da tela ou da conexão dela NUNCA DEVE atrapalhar nem atrasar o Claude Code nem o recebimento de eventos pelo servidor.
- **FR-020**: A tela NÃO DEVE usar pixel art nem a cena da cidade. Isso fica para uma feature futura.
- **FR-021**: A tela DEVE funcionar sem depender de nenhum serviço fora do computador (sem acesso à internet).

### Key Entities *(include if feature involves data)*

- **Bloco**: a representação de um projeto na tela. Tem o nome do projeto, o estado em texto e a cor desse estado. Pode aparecer marcado como desatualizado.
- **Estado**: trabalhando, esperando você, parado ou sem sinal, como na feature 001. Cada um tem uma cor.
- **Conexão**: a situação da tela em relação ao servidor: conectada, perdida ou reconectando. Define se há aviso e se os blocos aparecem como desatualizados.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Com vários agentes rodando, o usuário vê o estado de todos os projetos cadastrados numa única janela do navegador, sem abrir terminal nenhum.
- **SC-002**: Uma mudança de estado aparece na tela em até 2 segundos depois do evento que a causou, sem recarregar a página.
- **SC-003**: Ao abrir a tela, o estado atual de todos os projetos aparece em até 2 segundos.
- **SC-004**: Quando o servidor deixa de responder, o aviso de conexão perdida aparece em até 5 segundos.
- **SC-005**: Quando o servidor volta, a tela se recupera sozinha em até 10 segundos, sem recarregar a página, e mostra o estado atual.
- **SC-006**: Em 100% dos casos de teste, o estado mostrado na tela é igual ao estado que o terminal mostra para o mesmo projeto no mesmo momento.
- **SC-007**: Uma pessoa que nunca viu a tela identifica corretamente o estado de um projeto em menos de 3 segundos, e também consegue fazer isso sem distinguir cores.
- **SC-008**: Em 100% dos casos de teste, uma conexão vinda de outra máquina da rede é recusada.
- **SC-009**: Nenhum código, comando, prompt, caminho de pasta ou segredo aparece na tela nem em logs gerados por ela.

## Assumptions

- A tela mostra os mesmos quatro estados e usa as mesmas regras de cálculo da feature 001. Esta feature não muda como o estado é calculado.
- A lista de projetos continua vindo do arquivo de configuração lido na partida. Cadastrar ou remover projeto com o servidor rodando fica fora do escopo, então a tela só precisa mostrar mudanças de estado, não mudanças na lista.
- O navegador usado é um navegador atual e comum, no mesmo computador onde o servidor roda.
- Um único usuário usa a tela, na própria máquina. Não há login nem perfis.
- A ordem dos blocos segue a ordem dos projetos no arquivo de configuração e não muda quando o estado muda, para os blocos não saltarem de lugar.
- A tela é visual e simples (blocos coloridos com texto). Pixel art, a cidade, animações e sons ficam para uma feature futura.
- Alertas fora da tela (notificação do sistema, som) estão fora do escopo.
- Sessões e histórico de estados não aparecem. A tela mostra só o estado atual de cada projeto.
- Esta feature depende do servidor e do cálculo de estado da feature 001 (`specs/001-agent-state-tracking`).
