# Feature Specification: Tela de pastas

**Feature Branch**: `feature/tela-pastas` (spec em `specs/004-tela-pastas`)

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Trocar o tema de cidade em pixel art por pastas. Cada projeto é uma pasta com uma cor própria, que não muda quando o servidor reinicia. O estado (trabalhando, esperando você, parado) aparece num selo com ícone e texto, porque a cor identifica o projeto. No topo, a contagem de projetos em cada estado. Projeto esperando por mim fica destacado, sem mudar as pastas de lugar. Visual limpo e profissional, sem cenário nem personagens, legível com 12 projetos e utilizável pelo teclado. Substitui o visual da feature 003."

## Clarifications

### Session 2026-12-26

- Q: A tela deve mostrar "sem sinal" como um quarto estado, ao lado de trabalhando, esperando você e parado? → A: Sim, manter os quatro estados, com selo e contagem próprios para "sem sinal".
- Q: Com mais de 12 projetos cadastrados, duas pastas podem ter a mesma cor? → A: Sim. A partir do 13º projeto a cor pode repetir, e nenhum projeto muda de cor por isso.
- Q: Como manter as cores distintas e estáveis sem mudar o servidor? → A: A tela guarda no navegador o mapa de nome do projeto para cor. Quem já tem cor não muda, e projeto novo recebe a primeira cor livre a partir da cor que o hash do nome indica. Acima de 12 projetos a cor pode repetir. Se o navegador não puder guardar, a tela usa só o hash do nome.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ver cada projeto como uma pasta com cor própria (Priority: P1)

Eu abro a tela e vejo uma pasta para cada projeto cadastrado, com o nome do projeto escrito. Cada pasta tem uma cor só dela, e essa cor é sempre a mesma: não muda quando o servidor reinicia, nem quando o estado do projeto muda. Pelo conjunto de cor e nome, eu acho um projeto de relance.

**Why this priority**: É o núcleo da troca de tema. Sem a pasta e a cor estável, não há como reconhecer um projeto pela memória visual.

**Independent Test**: Cadastrar vários projetos, abrir a tela, anotar a cor de cada pasta, reiniciar o servidor, abrir de novo e conferir que cada projeto voltou com a mesma cor.

**Acceptance Scenarios**:

1. **Given** três projetos cadastrados, **When** abro a tela, **Then** vejo três pastas, cada uma com o nome do projeto e uma cor diferente das outras duas.
2. **Given** uma tela aberta com as cores anotadas, **When** reinicio o servidor e abro a tela de novo, **Then** cada projeto tem a mesma cor de antes.
3. **Given** um projeto com uma cor, **When** o estado dele muda, **Then** a cor da pasta continua a mesma.
4. **Given** os mesmos projetos cadastrados em outra ordem na configuração, **When** abro a tela, **Then** cada projeto continua com a sua cor.
5. **Given** nenhum projeto cadastrado, **When** abro a tela, **Then** vejo uma mensagem clara dizendo que não há projetos cadastrados.

---

### User Story 2 - Ler o estado num selo com ícone e texto (Priority: P1)

Em cada pasta, o estado do projeto aparece num selo que tem um ícone e o texto do estado (trabalhando, esperando você, parado). A cor da pasta serve só para identificar o projeto. O estado nunca depende da cor: eu o leio pelo ícone e pelo texto do selo.

**Why this priority**: O estado é a informação que o usuário veio buscar. Como a cor agora identifica o projeto, o selo é a única forma de mostrar o estado, então precisa ser claro por si só.

**Independent Test**: Converter uma captura da tela para tons de cinza e conferir que cada estado continua identificável pelo selo, e que o texto do selo continua legível sobre a cor de qualquer pasta.

**Acceptance Scenarios**:

1. **Given** projetos em estados diferentes, **When** olho a tela, **Then** cada pasta mostra um selo com o ícone e o texto do estado do projeto.
2. **Given** dois projetos no mesmo estado, **When** olho os selos, **Then** os dois têm o mesmo ícone e o mesmo texto, mesmo com pastas de cores diferentes.
3. **Given** a tela em tons de cinza, **When** olho os selos, **Then** distingo os estados pelo ícone e pelo texto.
4. **Given** qualquer cor de pasta, **When** leio o selo, **Then** o texto tem contraste suficiente para ler.
5. **Given** um projeto cujo estado a tela não conhece, **When** olho a tela, **Then** o selo dele tem ícone e texto próprios de "desconhecido", diferentes dos outros estados.
6. **Given** um projeto sem sinal, **When** olho a tela, **Then** o selo mostra o estado "sem sinal" com ícone e texto próprios.

---

### User Story 3 - Notar quem está esperando por mim (Priority: P1)

Quando um projeto está esperando por mim, a pasta dele fica destacada, para eu notar sem procurar. As pastas não mudam de lugar: o destaque aparece onde a pasta já está, e a ordem continua a mesma.

**Why this priority**: Saber quem precisa de mim é o motivo de olhar a tela. Se as pastas pulassem de lugar, eu perderia a posição de cada projeto na memória.

**Independent Test**: Com vários projetos, mudar um deles para "esperando você" e conferir que a pasta dele ganha o destaque sem que nenhuma pasta troque de posição; depois tirá-lo do estado e conferir que o destaque some.

**Acceptance Scenarios**:

1. **Given** um projeto trabalhando, **When** ele passa a esperar por mim, **Then** a pasta dele ganha destaque e continua na mesma posição.
2. **Given** um projeto esperando por mim, **When** ele deixa de esperar, **Then** o destaque some e nenhuma pasta se mexe.
3. **Given** vários projetos esperando, **When** olho a tela, **Then** todas as pastas deles estão destacadas.
4. **Given** a tela em tons de cinza, **When** olho as pastas, **Then** ainda distingo as que estão esperando das que não estão, porque o destaque não depende da cor.
5. **Given** a pasta com foco do teclado, **When** o projeto está esperando, **Then** o foco e o destaque são distinguíveis um do outro.

---

### User Story 4 - Ver no topo quantos projetos há em cada estado (Priority: P2)

No topo da tela, vejo a contagem de projetos em cada estado, por exemplo quantos estão trabalhando, quantos esperam por mim e quantos estão parados. A contagem acompanha as mudanças sozinha.

**Why this priority**: Dá o resumo sem precisar olhar pasta por pasta. É útil, mas a tela já funciona sem ele.

**Independent Test**: Cadastrar projetos em estados variados, conferir que cada número no topo bate com as pastas na tela, mudar o estado de um e conferir que os dois números afetados mudam.

**Acceptance Scenarios**:

1. **Given** projetos em estados variados, **When** olho o topo, **Then** vejo um número para cada estado, igual à quantidade de pastas naquele estado.
2. **Given** um estado sem nenhum projeto, **When** olho o topo, **Then** esse estado aparece com zero, e não some.
3. **Given** um projeto que muda de estado, **When** a mudança chega, **Then** o número do estado antigo diminui e o do novo aumenta, sem recarregar a página.
4. **Given** projetos com estado desconhecido, **When** olho o topo, **Then** eles são contados à parte, de modo que a soma dos números seja sempre o total de projetos.
5. **Given** a conexão perdida, **When** olho o topo, **Then** a contagem aparece marcada como desatualizada junto com as pastas.

---

### User Story 5 - Ler 12 projetos e usar só o teclado (Priority: P2)

Com 12 projetos cadastrados, todas as pastas continuam legíveis, sem se sobrepor. Consigo percorrer as pastas só com o teclado, vendo qual está com foco, e um leitor de tela lê o nome, o estado e se o projeto espera por mim.

**Why this priority**: É o uso real (muitos projetos ao mesmo tempo) e uma condição de acessibilidade. Depende de a tela já existir, por isso vem depois.

**Independent Test**: Cadastrar 12 projetos, abrir a tela numa janela de tamanho comum e conferir que todos os nomes e selos estão legíveis sem sobreposição. Depois, sem usar o mouse, percorrer todas as pastas com o teclado e conferir o foco visível em cada uma.

**Acceptance Scenarios**:

1. **Given** 12 projetos cadastrados, **When** abro a tela numa janela comum, **Then** vejo todas as pastas, com nome e selo legíveis e sem sobreposição.
2. **Given** a tela aberta, **When** uso só o teclado, **Then** consigo chegar a cada pasta, na mesma ordem em que aparecem, e sair da tela de volta ao navegador.
3. **Given** uma pasta com foco, **When** olho a tela, **Then** o foco é claramente visível.
4. **Given** uma pasta com foco, **When** o estado de algum projeto muda, **Then** o foco continua na mesma pasta.
5. **Given** um leitor de tela, **When** ele chega a uma pasta, **Then** ele lê o nome do projeto, o estado e se o projeto está esperando por mim.
6. **Given** uma janela estreita, **When** abro a tela, **Then** as pastas se reorganizam sem cortar nem sobrepor nome e selo.

---

### User Story 6 - Atualização, conexão e regras como hoje, sem cenário (Priority: P2)

A tela atualiza sozinha e avisa quando perde a conexão, como a de hoje. Continua só para olhar, só abre no meu computador e não busca nada na internet. Não há cenário nem personagens, só as pastas e o topo.

**Why this priority**: Já funciona e foi verificado nas features 002 e 003. O risco é regressão ao trocar o visual, não novidade.

**Independent Test**: Com a tela aberta, mudar o estado de um projeto e conferir que só a pasta dele e o topo mudam, sem recarregar. Desligar o servidor e conferir o aviso de conexão perdida; religar e conferir a recuperação. Abrir sem internet e conferir que aparece completa. Procurar cenário, personagens e controles de envio e conferir que não existem.

**Acceptance Scenarios**:

1. **Given** a tela aberta, **When** o estado de um projeto muda, **Then** só a pasta dele e a contagem do topo mudam, sem recarregar a página.
2. **Given** a tela aberta, **When** o servidor deixa de responder, **Then** aparece o aviso de conexão perdida em lugar visível, e pastas e contagem aparecem marcadas como desatualizadas, de um jeito que não se confunde com nenhum estado.
3. **Given** a conexão perdida, **When** o servidor volta, **Then** a tela se reconecta sozinha, o aviso some e tudo mostra o estado atual, inclusive o que mudou durante a queda.
4. **Given** a tela aberta sem nunca ter conseguido conectar, **When** o servidor está desligado, **Then** aparece o aviso de conexão perdida, e não pastas inventadas.
5. **Given** o computador sem internet, **When** abro a tela, **Then** ela aparece completa, sem pedidos a endereços fora do computador.
6. **Given** a tela aberta, **When** a procuro por cenário, personagens, som ou controles que enviem texto ou comandos, **Then** não existe nenhum, e nenhum controle que não seja de navegação (a feature 005 acrescenta só o quadro dos terminais, e só de leitura).

---

### Edge Cases

- Nome de projeto muito longo: a pasta continua legível, o nome não se perde nem quebra o desenho das outras pastas, e o nome completo continua disponível para quem usa leitor de tela.
- Um único projeto cadastrado: a tela continua com boa aparência, sem uma pasta solta num espaço vazio sem sentido.
- Mais de 12 projetos: todas as pastas continuam legíveis, com rolagem se não couberem na janela, e a cor pode repetir entre pastas sem que nenhuma mude de cor. O nome identifica o projeto.
- Dois projetos cujas cores seriam parecidas: com até 12 projetos, nenhuma pasta tem a mesma cor de outra e todas se distinguem entre si.
- Projeto cadastrado depois: recebe a primeira cor livre a partir da que o nome dele indica, e nenhum outro projeto muda de cor.
- Projeto removido: a cor dele fica livre. Se ele voltar depois, é tratado como projeto novo.
- O navegador não deixa guardar (armazenamento bloqueado, cheio ou com dados inválidos): a tela funciona do mesmo jeito, com as cores calculadas só pelo nome, e nada quebra.
- Outro navegador, outra porta ou dados do site apagados: não há cores guardadas, e a tela as calcula de novo só pelo nome. Elas podem ser diferentes das de antes.
- Vários projetos mudam de estado quase ao mesmo tempo: pastas e contagem refletem o estado final correto, sem ficar em valores intermediários errados.
- A conexão cai e volta várias vezes seguidas: o aviso aparece e some de acordo com a conexão real, sem ficar preso nem piscar sem parar.
- Uma resposta do servidor chega incompleta ou inválida: a tela trata como falha de conexão e não mostra estado inventado.
- O estado de um projeto muda para um valor desconhecido: o selo mostra "desconhecido" e a tela não cai.
- Abro a tela em mais de uma aba ao mesmo tempo: todas mostram o mesmo estado e as mesmas cores, e todas atualizam.
- Pessoa com preferência por menos movimento no sistema: nada na tela se move de um jeito que a desrespeite, e o destaque continua perceptível sem movimento.
- Uma imagem ou ícone falha ao carregar: nome e texto do estado continuam visíveis e a tela segue funcionando.
- O servidor está desligado ou falha: o Claude Code segue funcionando normalmente (a tela não muda essa regra).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A tela DEVE mostrar uma pasta para cada projeto cadastrado, e nenhuma para projetos não cadastrados.
- **FR-002**: Cada pasta DEVE mostrar o nome do projeto.
- **FR-003**: Cada projeto DEVE ter uma cor própria, que identifica a pasta dele.
- **FR-004**: A cor de um projeto DEVE ser a mesma ao reiniciar o servidor, ao mudar o estado do projeto, ao abrir a tela em outra aba do mesmo navegador e ao mudar a ordem dos projetos na configuração.
- **FR-005**: Com até 12 projetos cadastrados, nenhum par de pastas DEVE ter a mesma cor, e as cores DEVEM ser distinguíveis entre si. Um projeto que já tem cor NÃO DEVE mudar de cor quando outro projeto entra ou sai. Um projeto novo DEVE receber a primeira cor livre, a partir da cor que o nome dele indica. A partir do 13º projeto a cor PODE repetir. Se, com 12 projetos ou menos, duas pastas guardadas tiverem a mesma cor (por exemplo, depois de a lista ter passado de 12), só uma DEVE trocar, para a primeira cor livre: fica com a cor a de menor valor do cálculo do nome (e, se empatar, a de menor nome na ordem alfabética), e a outra troca.
- **FR-006**: A cor da pasta NÃO DEVE indicar estado. O estado DEVE aparecer só no selo.
- **FR-007**: Cada pasta DEVE mostrar um selo com um ícone e o texto do estado. Os estados mostrados DEVEM ser os mesmos da tela atual, com os mesmos rótulos: trabalhando, esperando você, parado e sem sinal.
- **FR-008**: Cada estado DEVE ter um ícone próprio, diferente dos outros. Projetos no mesmo estado DEVEM ter o mesmo ícone e o mesmo texto no selo, qualquer que seja a cor da pasta.
- **FR-009**: O selo NÃO DEVE depender da cor para ser entendido: os estados DEVEM continuar distinguíveis em tons de cinza, e o texto do selo DEVE ter contraste suficiente sobre a cor de qualquer pasta.
- **FR-010**: Um estado desconhecido DEVE ter selo próprio, com ícone e texto diferentes dos demais, e a tela NUNCA DEVE cair por causa dele.
- **FR-011**: O estado mostrado DEVE ser o mesmo que o terminal e a tela atual mostram para o mesmo projeto no mesmo momento. Esta feature NÃO muda como o estado é calculado.
- **FR-012**: Pasta de projeto esperando por mim DEVE aparecer destacada em relação às demais. O destaque DEVE ser perceptível sem depender da cor, DEVE sumir quando o projeto deixa de esperar e NÃO DEVE usar movimento para ser percebido.
- **FR-013**: A ordem das pastas DEVE seguir a ordem dos projetos na configuração. Nenhuma pasta DEVE mudar de lugar quando um estado muda, nem quando um projeto passa a esperar ou deixa de esperar.
- **FR-014**: O topo da tela DEVE mostrar a contagem de projetos em cada estado, incluindo estados com zero. Projetos com estado desconhecido DEVEM ser contados à parte, e a soma de todas as contagens DEVE ser igual ao total de projetos.
- **FR-015**: A contagem do topo DEVE bater a todo momento com as pastas mostradas e DEVE acompanhar as mudanças de estado sem recarregar a página.
- **FR-016**: A tela DEVE atualizar sozinha quando o estado de um projeto muda, sem recarregar a página e sem ação minha, mexendo só no que mudou.
- **FR-017**: Ao abrir a tela, ela DEVE mostrar o estado atual de todos os projetos.
- **FR-018**: A tela DEVE detectar a perda de conexão e mostrar um aviso claro, visível sem rolar a página. Com a conexão perdida, pastas e contagem DEVEM aparecer marcadas como desatualizadas, de um jeito diferente de qualquer estado.
- **FR-019**: A tela DEVE tentar reconectar sozinha, repetidamente, enquanto o servidor estiver fora. Ao reconectar, DEVE remover o aviso e mostrar o estado atual, inclusive o que mudou durante a queda.
- **FR-020**: Se a lista de projetos estiver vazia, a tela DEVE mostrar uma mensagem clara.
- **FR-021**: Com 12 projetos cadastrados, todas as pastas DEVEM aparecer inteiras, com nome e selo legíveis e sem sobreposição, numa janela de tamanho comum. Acima disso, a tela DEVE continuar legível, com rolagem se necessário.
- **FR-022**: A tela DEVE se reorganizar em janelas estreitas sem cortar nem sobrepor nome e selo.
- **FR-023**: A tela DEVE poder ser usada só pelo teclado: cada pasta DEVE ser alcançável, na mesma ordem em que aparece, com um indicador de foco claramente visível, e o foco DEVE permanecer na mesma pasta quando o estado de algum projeto muda.
- **FR-024**: Para leitor de tela, cada pasta DEVE informar o nome do projeto, o estado e se o projeto está esperando por mim. O aviso de conexão perdida DEVE ser anunciado.
- **FR-025**: O visual DEVE ser limpo e profissional, sem cenário, sem personagens, sem som e sem elementos de pixel art. A tela DEVE substituir por completo o visual da feature 003: nada da cidade ou dos prédios DEVE aparecer nem ser servido.
- **FR-026**: Ver os terminais do tmux é permitido só pela feature 005 ([spec](../005-terminal-ao-vivo/spec.md)), ligada por uma opção e com token. Enviar texto, teclas ou comandos a uma sessão ou agente continua PROIBIDO. Sem a opção, a tela não mostra painel de terminal.
  **Atualização (feature 006)**: a feature 006 ([spec](../006-digitar-no-terminal/spec.md)) relaxa essa proibição só na aba de tela cheia do terminal, com `--view-terminals --control-terminals` e o token: lá o que se digita vai à sessão. O painel da pasta continua sem enviar nada.
- **FR-027**: O servidor DEVE servir a tela apenas para conexões da própria máquina.
- **FR-028**: A tela NÃO DEVE buscar nada fora do computador e DEVE aparecer completa sem internet. Todo arquivo de imagem que ela usar DEVE ficar guardado no projeto, com origem, autor e licença registrados, e um teste automático DEVE falhar se houver imagem sem registro.
- **FR-029**: A tela DEVE mostrar apenas nome e estado dos projetos. Ela NÃO DEVE mostrar nem guardar código, comandos, prompts, caminhos de pastas ou segredos. O que ela guarda no navegador se limita ao FR-032. A única ressalva é o conteúdo de terminal da feature 005, que aparece só dentro da área do terminal, nunca é guardado e vem só com a visualização ligada.
- **FR-030**: Todos os textos da tela DEVEM estar em português.
- **FR-031**: Uma falha da tela ou da conexão dela NUNCA DEVE atrapalhar nem atrasar o Claude Code nem o recebimento de eventos pelo servidor.
- **FR-032**: A única coisa que a tela guarda no navegador DEVE ser o mapa de nome do projeto para a cor, sem mais nenhum dado, e o servidor NÃO DEVE guardar nem receber esse mapa. O mapa DEVE guardar só os projetos que estão na lista atual. Se o navegador não puder ler ou gravar, ou se os dados guardados forem inválidos, a tela DEVE seguir funcionando e calcular as cores só pelo nome, sem mostrar erro.

### Key Entities *(include if feature involves data)*

- **Pasta**: a representação de um projeto na tela. Tem o nome do projeto, a cor própria, o selo de estado e, quando o projeto espera por mim, o destaque. Pode aparecer marcada como desatualizada.
- **Cor do projeto**: a cor que identifica um projeto, estável entre reinícios, mudanças de estado e mudanças de ordem. Fica guardada no navegador, num mapa de nome para cor.
- **Selo de estado**: o ícone mais o texto do estado do projeto, um para cada estado e um para o desconhecido.
- **Destaque de espera**: a marca que separa visualmente as pastas dos projetos que esperam por mim, sem mudar a posição delas.
- **Contagem do topo**: a quantidade de projetos em cada estado, mais os de estado desconhecido, com a soma igual ao total.
- **Conexão**: a situação da tela em relação ao servidor, conectada ou perdida. Define se há aviso e se pastas e contagem aparecem como desatualizadas.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Com vários agentes rodando, o usuário vê o estado de todos os projetos cadastrados como pastas de uma só tela, numa única janela do navegador, sem abrir terminal nenhum.
- **SC-002**: Em 100% dos casos de teste, cada projeto tem a mesma cor depois de reiniciar o servidor, e um projeto que já tem cor mantém a cor quando outro entra ou sai.
- **SC-003**: Com 12 projetos cadastrados, todas as pastas aparecem inteiras, sem sobreposição e sem rolagem numa janela de 1280 por 720, e nenhum par tem a mesma cor.
- **SC-004**: Em tons de cinza, uma pessoa que nunca viu a tela identifica corretamente cada estado pelo selo e acha as pastas que esperam por mim em menos de 3 segundos por pasta.
- **SC-005**: Em 100% dos casos de teste, o estado mostrado em cada selo é igual ao estado que o terminal mostra para o mesmo projeto no mesmo momento, e a soma da contagem do topo é igual ao total de projetos.
- **SC-006**: Em 100% dos casos de teste, nenhuma pasta muda de posição quando um estado muda.
- **SC-007**: Uma mudança de estado aparece na pasta e na contagem do topo em até 2 segundos depois do evento que a causou, sem recarregar a página.
- **SC-008**: Quando o servidor deixa de responder, o aviso de conexão perdida aparece em até 5 segundos. Quando ele volta, a tela se recupera sozinha em até 10 segundos.
- **SC-009**: Todas as pastas podem ser alcançadas e identificadas só pelo teclado, sem usar o mouse, e o foco permanece na mesma pasta em 100% das atualizações de estado.
- **SC-010**: Em 100% dos casos de teste, o texto do selo e o nome da pasta atendem ao contraste mínimo de leitura sobre qualquer cor de projeto.
- **SC-011**: Com a internet desligada, a tela aparece completa e sem nenhum pedido a endereço fora do computador. Uma conexão vinda de outra máquina da rede é recusada em 100% dos casos de teste.
- **SC-012**: Nenhum código, comando, prompt, caminho de pasta ou segredo aparece na tela nem em logs gerados por ela. A ressalva é o conteúdo de terminal da feature 005, que aparece só na área do terminal e nunca em log nem em disco. O resto da tela continua sem nada disso.
- **SC-013**: Em 100% dos casos de teste com o armazenamento do navegador falhando, bloqueado ou com dados inválidos, a tela aparece completa, com cores distintas até 12 projetos, e sem erro à vista.

## Assumptions

- Os estados continuam sendo quatro, como nas features 001 a 003: trabalhando, esperando você, parado e sem sinal. "Sem sinal" fica, com selo e contagem próprios, por ser um estado que o servidor já calcula; esta feature só muda a aparência. O estado desconhecido e o aviso de dados desatualizados continuam como na feature 003.
- O cálculo do estado, a atualização automática, os tempos e o aviso de conexão perdida continuam como nas features 001 a 003. Esta feature só muda a aparência da tela.
- A cor de cada projeto é escolhida automaticamente, a partir do nome, e o usuário não a escolhe nesta feature. Escolher a cor pela configuração, se vier, fica para outra feature.
- O mapa de nome para cor fica no navegador, por decisão do mantenedor em 2026-12-26, sem mudar o servidor. Por isso as cores valem para um navegador e uma porta: em outro navegador ou com os dados do site apagados, elas são calculadas de novo.
- A cor de um projeto removido é liberada na hora, e o projeto que voltar depois é tratado como novo. O mapa guardado nunca tem mais nomes que a lista atual.
- A partir do 13º projeto a repetição de cor não esconde nada: o nome e o selo continuam identificando cada pasta.
- A lista de projetos continua vindo do arquivo de configuração lido na partida. Cadastrar ou remover projeto com o servidor rodando continua fora do escopo.
- Uma pasta por projeto, todas do mesmo tamanho. O desenho exato da pasta, dos ícones e do destaque fica para o planejamento.
- "Janela de tamanho comum" quer dizer uma janela de navegador de computador de pelo menos 1280 por 720.
- Com a visualização de terminais desligada, pastas não têm ação ao serem ativadas pelo teclado ou pelo mouse. Com ela ligada (feature 005), a pasta abre o quadro dos terminais do projeto. Enviar texto e teclas continua para uma feature futura, sob o princípio II da constituição.
- Trocar o visual inclui retirar do projeto a arte da cidade em pixel art, o comando que a gera e a regra de licença só dela. Os arquivos exatos a retirar ficam para o planejamento.
- O navegador usado é um navegador atual e comum, no mesmo computador onde o servidor roda. Um único usuário usa a tela, sem login.
- Sessões e histórico de estados não aparecem. A tela mostra só o estado atual de cada projeto.
- Esta feature depende do servidor e do cálculo de estado da feature 001 e da tela da feature 002, e substitui o visual da feature 003 (`specs/001-agent-state-tracking`, `specs/002-browser-state-screen`, `specs/003-pixel-art-city`).
