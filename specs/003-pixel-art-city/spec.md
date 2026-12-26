# Feature Specification: Cidade em pixel art

**Feature Branch**: `feature/cidade-pixel-art` (spec em `specs/003-pixel-art-city`)

**Created**: 2026-12-26

**Status**: Substituída pela feature 004 (specs/004-tela-pastas)

**Input**: User description: "Quero que a tela pareça uma pequena cidade em pixel art, em que cada projeto cadastrado é um prédio com o nome. Os quatro estados são reconhecíveis pelo visual do prédio, sem depender só da cor, e o texto do estado continua visível. A atualização e o aviso de conexão perdida funcionam como hoje. Só observa, só no meu computador, com imagens guardadas no próprio projeto e a licença registrada. Sem personagens animados e sem som."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ver os projetos como uma pequena cidade (Priority: P1)

Eu abro a tela no navegador e vejo uma pequena cidade em pixel art. Cada projeto cadastrado é um prédio, com o nome do projeto visível. O estado do projeto (trabalhando, esperando você, parado ou sem sinal) aparece no prédio, escrito em texto.

**Why this priority**: É o motivo da feature. Hoje a tela mostra blocos coloridos. A cidade é o que a torna a "Cidadolândia" e é o que o usuário pediu.

**Independent Test**: Cadastrar três ou mais projetos, abrir a tela e conferir que há um prédio por projeto, cada um com o nome, o estado em texto e o visual do estado atual, dentro de uma cena em pixel art.

**Acceptance Scenarios**:

1. **Given** três projetos cadastrados, **When** abro a tela, **Then** vejo uma cidade com três prédios, cada um com o nome do projeto e o estado dele em texto.
2. **Given** projetos em estados diferentes, **When** olho a tela, **Then** cada estado tem um visual de prédio próprio, e projetos no mesmo estado têm o mesmo visual.
3. **Given** um projeto com uma sessão esperando e outra trabalhando, **When** olho a tela, **Then** o prédio mostra o mesmo estado que o terminal mostraria (esperando você).
4. **Given** nenhum projeto cadastrado, **When** abro a tela, **Then** vejo uma mensagem clara dizendo que não há projetos cadastrados, e não uma cidade vazia sem explicação.
5. **Given** o desenho da cidade, **When** olho de perto, **Then** os pixels aparecem nítidos, sem borrão.

---

### User Story 2 - Reconhecer o estado pelo prédio, sem depender da cor (Priority: P1)

Eu bato o olho num prédio e sei o estado dele pelo desenho, mesmo sem enxergar as cores. Os quatro estados têm prédios que se diferenciam por forma e detalhes, e o texto do estado continua escrito.

**Why this priority**: Uma cidade bonita em que só a cor muda não ajuda quem tem daltonismo nem quem olha de longe ou em tela em tons de cinza. É a regra que já vale para a tela atual e precisa continuar valendo.

**Independent Test**: Converter uma captura da tela para tons de cinza e conferir que uma pessoa distingue os quatro estados só pelo desenho, e que o texto do estado continua legível.

**Acceptance Scenarios**:

1. **Given** quatro projetos, um em cada estado, **When** olho a tela em tons de cinza, **Then** distingo os quatro estados só pelo visual dos prédios.
2. **Given** qualquer prédio, **When** olho para ele, **Then** o estado também aparece escrito, com contraste suficiente para ler.
3. **Given** um projeto cujo estado a tela não conhece, **When** olho a tela, **Then** o prédio dele tem um visual próprio de "desconhecido", diferente dos quatro estados.
4. **Given** a imagem de um prédio que não carrega, **When** olho a tela, **Then** o nome e o estado em texto continuam visíveis e a tela não quebra.

---

### User Story 3 - Atualização e aviso de conexão como hoje (Priority: P2)

A cidade atualiza sozinha quando o estado de um projeto muda, e avisa de forma clara quando perde a conexão com o servidor, exatamente como a tela atual faz. Trocar os blocos por prédios não pode piorar nada disso.

**Why this priority**: Já funciona e foi verificado na feature 002. O risco aqui é regressão, não novidade, por isso vem depois de a cidade existir.

**Independent Test**: Com a cidade aberta, mudar o estado de um projeto e conferir que só o prédio dele muda, sem recarregar. Desligar o servidor e conferir o aviso de conexão perdida e os prédios marcados como desatualizados. Religar e conferir a recuperação sozinha.

**Acceptance Scenarios**:

1. **Given** a cidade aberta com um projeto parado, **When** uma sessão dele começa a trabalhar, **Then** o prédio muda para o visual de trabalhando sem recarregar a página.
2. **Given** a cidade aberta, **When** o estado de um projeto muda, **Then** os prédios dos outros projetos continuam como estavam.
3. **Given** a cidade aberta, **When** o servidor deixa de responder, **Then** aparece o aviso de conexão perdida em lugar visível e os prédios aparecem marcados como desatualizados, de um jeito que não se confunde com nenhum estado.
4. **Given** a conexão perdida, **When** o servidor volta, **Then** a tela se reconecta sozinha, o aviso some e os prédios mostram o estado atual, inclusive o que mudou durante a queda.
5. **Given** a tela aberta numa aba que não está à vista, **When** volto a ela, **Then** ela mostra o estado atual.
6. **Given** a tela aberta sem nunca ter conseguido conectar, **When** o servidor está desligado, **Then** aparece o aviso de conexão perdida, e não uma cidade vazia nem prédios inventados.

---

### User Story 4 - Só observar, só neste computador, com imagens próprias e licenciadas (Priority: P2)

A cidade é só para olhar, só abre no meu computador, não busca nada na internet e todas as imagens estão guardadas no próprio projeto, cada uma com a licença registrada. Não há personagens animados nem som.

**Why this priority**: São as regras do projeto, e a licença das imagens é o que permite manter o repositório público sem problema. Não muda o que vejo no dia a dia, mas precisa estar garantido desde a primeira versão.

**Independent Test**: Abrir a cidade com a rede desligada e conferir que ela aparece completa. Conferir no registro de licenças que cada imagem do projeto tem uma entrada. Tentar abrir a partir de outro computador da rede e conferir que é recusado. Procurar na tela controles, personagens e som e conferir que não existem.

**Acceptance Scenarios**:

1. **Given** o computador sem acesso à internet, **When** abro a cidade, **Then** ela aparece completa, com todas as imagens.
2. **Given** o projeto, **When** listo as imagens da cidade, **Then** cada uma tem no registro de licenças a origem, o autor e a licença.
3. **Given** o servidor rodando, **When** outro computador da rede tenta abrir a tela, **Then** a conexão é recusada.
4. **Given** a cidade aberta, **When** procuro como interagir com os agentes, **Then** não há botão, campo nem atalho que envie comandos ou texto a nenhuma sessão.
5. **Given** a cidade aberta por qualquer tempo, **When** o estado muda, **Then** não toca nenhum som e nenhum personagem se mexe pela cidade.

---

### Edge Cases

- Muitos projetos cadastrados: todos os prédios continuam visíveis e legíveis, com rolagem se não couberem na janela.
- Nome de projeto muito longo: o prédio continua legível e não quebra o desenho dos outros.
- Um único projeto cadastrado: a cidade continua com cara de cidade, e não de um prédio solto numa tela vazia.
- Janela estreita ou pequena: os prédios se reorganizam sem sobrepor nem cortar nome e estado.
- Uma imagem de prédio falha ao carregar: o prédio aparece sem a imagem, com nome e estado em texto, e a tela segue funcionando.
- Vários projetos mudam de estado quase ao mesmo tempo: todos os prédios refletem o estado final correto.
- A conexão cai e volta várias vezes seguidas: o aviso aparece e some de acordo com a conexão real, sem ficar preso nem piscar sem parar.
- Uma resposta do servidor chega incompleta ou inválida: a tela trata como falha de conexão e não mostra estado inventado.
- O estado de um projeto muda para um valor desconhecido: o prédio ganha o visual de desconhecido e a tela não cai.
- Abro a tela em mais de uma aba ao mesmo tempo: todas mostram o mesmo estado e todas atualizam.
- Pessoa com preferência por menos movimento no sistema: a cidade não tem nada em movimento que a desrespeite.
- O servidor está desligado ou falha: o Claude Code segue funcionando normalmente (a tela não muda essa regra).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A tela DEVE mostrar uma cidade em pixel art com um prédio para cada projeto cadastrado, e nenhum para projetos não cadastrados.
- **FR-002**: Cada prédio DEVE mostrar o nome do projeto.
- **FR-003**: Cada prédio DEVE mostrar o estado do projeto em texto, o tempo todo, usando os mesmos quatro estados e os mesmos rótulos da tela atual: trabalhando, esperando você, parado e sem sinal.
- **FR-004**: Cada um dos quatro estados DEVE ter um visual de prédio próprio, diferente dos outros três. Projetos no mesmo estado DEVEM ter o mesmo visual.
- **FR-005**: A diferença entre os visuais DEVE estar na forma ou nos detalhes do prédio, e NÃO DEVE depender só da cor. Os quatro DEVEM continuar distinguíveis em tons de cinza.
- **FR-006**: Um estado desconhecido DEVE ter um visual próprio, diferente dos quatro estados e diferente do visual de desatualizado. A tela NUNCA DEVE cair por causa dele.
- **FR-007**: O estado mostrado DEVE ser o mesmo que o terminal mostra e que a tela atual mostra para o mesmo projeto. Esta feature NÃO muda como o estado é calculado.
- **FR-008**: A tela DEVE atualizar sozinha quando o estado de um projeto muda, sem recarregar a página e sem ação minha, e a atualização DEVE mexer só nos prédios que mudaram.
- **FR-009**: Ao abrir a tela, ela DEVE mostrar o estado atual de todos os projetos.
- **FR-010**: A tela DEVE detectar a perda de conexão e mostrar um aviso claro, visível sem rolar a página. Com a conexão perdida, os prédios DEVEM aparecer marcados como desatualizados, de um jeito diferente de qualquer estado.
- **FR-011**: A tela DEVE tentar reconectar sozinha, repetidamente, enquanto o servidor estiver fora. Ao reconectar, DEVE remover o aviso e mostrar o estado atual, inclusive o que mudou durante a queda.
- **FR-012**: Se a lista de projetos estiver vazia, a tela DEVE mostrar uma mensagem clara.
- **FR-013**: O desenho DEVE ser em pixel art e DEVE aparecer com pixels nítidos, sem suavização nem borrão, em qualquer tamanho de janela.
- **FR-014**: A ordem dos prédios DEVE seguir a ordem dos projetos na configuração e NÃO DEVE mudar quando um estado muda.
- **FR-015**: Nome e estado de cada prédio DEVEM ser legíveis (contraste suficiente) e DEVEM estar disponíveis também em texto para leitor de tela.
- **FR-016**: Se a imagem de um prédio não carregar, o nome e o estado em texto DEVEM continuar visíveis.
- **FR-017**: A tela NÃO DEVE ter personagens animados nem som.
- **FR-018**: A tela NUNCA DEVE oferecer controle que envie comandos, texto ou qualquer ordem a uma sessão ou agente. Ela só observa.
- **FR-019**: O servidor DEVE servir a tela apenas para conexões da própria máquina.
- **FR-020**: Todas as imagens da cidade DEVEM ficar guardadas no próprio projeto e ser servidas pelo próprio servidor. A tela NÃO DEVE buscar nada fora do computador, e DEVE aparecer completa sem internet.
- **FR-021**: Toda imagem do projeto DEVE ter no registro de licenças a origem, o autor e a licença. Uma imagem sem registro NÃO DEVE entrar no projeto, e um teste automático DEVE falhar se houver imagem sem registro.
- **FR-022**: A licença de cada imagem DEVE permitir publicar e redistribuir o repositório. Imagem cuja licença não permita isso NÃO DEVE entrar no projeto.
- **FR-023**: A tela DEVE mostrar apenas nome e estado do projeto. Ela NÃO DEVE mostrar nem guardar código, comandos, prompts, caminhos de pastas ou segredos.
- **FR-024**: Todos os textos da tela DEVEM estar em português.
- **FR-025**: Uma falha da tela ou da conexão dela NUNCA DEVE atrapalhar nem atrasar o Claude Code nem o recebimento de eventos pelo servidor.

### Key Entities *(include if feature involves data)*

- **Prédio**: a representação de um projeto na cidade. Tem o nome do projeto, o estado em texto e o visual do estado. Pode aparecer marcado como desatualizado.
- **Visual de estado**: o desenho do prédio para cada um dos quatro estados, mais o de estado desconhecido. É escolhido pelo estado do projeto.
- **Cidade**: a cena que reúne todos os prédios, na ordem da configuração, junto com o aviso de conexão.
- **Imagem**: cada arquivo de desenho guardado no projeto. Tem origem, autor e licença registrados.
- **Registro de licenças**: a lista, guardada no projeto, que diz de onde veio cada imagem e sob qual licença ela pode ser usada.
- **Conexão**: a situação da tela em relação ao servidor: conectada ou perdida. Define se há aviso e se os prédios aparecem como desatualizados.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Com vários agentes rodando, o usuário vê o estado de todos os projetos cadastrados como prédios de uma só cidade, numa única janela do navegador, sem abrir terminal nenhum.
- **SC-002**: Uma mudança de estado aparece na cidade em até 2 segundos depois do evento que a causou, sem recarregar a página. Isso é igual à tela atual.
- **SC-003**: Ao abrir a tela, a cidade completa, com as imagens, aparece em até 2 segundos.
- **SC-004**: Quando o servidor deixa de responder, o aviso de conexão perdida aparece em até 5 segundos.
- **SC-005**: Quando o servidor volta, a tela se recupera sozinha em até 10 segundos e mostra o estado atual.
- **SC-006**: Em 100% dos casos de teste, o estado mostrado em cada prédio é igual ao estado que o terminal mostra para o mesmo projeto no mesmo momento.
- **SC-007**: Em tons de cinza, uma pessoa que nunca viu a tela identifica corretamente os quatro estados só pelo desenho dos prédios, sem ler o texto, em menos de 3 segundos por prédio.
- **SC-008**: Em 100% dos casos de teste, uma imagem do projeto sem registro de licença é detectada e reprovada.
- **SC-009**: Com a internet desligada, a cidade aparece completa, sem nenhuma imagem faltando e sem nenhum pedido a endereço fora do computador.
- **SC-010**: Em 100% dos casos de teste, uma conexão vinda de outra máquina da rede é recusada.
- **SC-011**: Nenhum código, comando, prompt, caminho de pasta ou segredo aparece na tela nem em logs gerados por ela.
- **SC-012**: Com 20 projetos cadastrados, todos os nomes e estados continuam legíveis, sem sobreposição.

## Assumptions

- A cidade usa os mesmos quatro estados, as mesmas regras de cálculo e os mesmos rótulos das features 001 e 002. Esta feature só muda a aparência da tela.
- A cidade substitui a tela de blocos coloridos. A atualização automática e o aviso de conexão perdida ficam como estão hoje, inclusive os tempos e a tela sem projetos.
- A lista de projetos continua vindo do arquivo de configuração lido na partida. Cadastrar ou remover projeto com o servidor rodando continua fora do escopo.
- Um prédio por projeto, todos do mesmo tamanho, com o visual escolhido só pelo estado. O desenho exato de cada prédio fica para o planejamento.
- As imagens são originais, feitas para o projeto, ou vêm de uma fonte com licença que permita publicar e redistribuir. Em ambos os casos o registro de licenças diz qual.
- Esta feature não inclui personagens, nem parados nem animados, e não inclui som nem notificações do sistema. Isso, se vier, fica para outra feature.
- Os prédios não precisam de animação para mostrar o estado. O estado se vê no desenho e no texto.
- O navegador usado é um navegador atual e comum, no mesmo computador onde o servidor roda. Um único usuário usa a tela, sem login.
- Sessões e histórico de estados não aparecem. A tela mostra só o estado atual de cada projeto.
- Esta feature depende do servidor e do cálculo de estado da feature 001 e da tela da feature 002 (`specs/001-agent-state-tracking`, `specs/002-browser-state-screen`).
