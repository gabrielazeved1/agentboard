# Feature Specification: Terminal ao vivo (somente leitura)

**Feature Branch**: a definir (spec em `specs/005-terminal-ao-vivo`)

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Ao clicar numa pasta, vejo ao vivo o terminal de cada sessão do tmux daquele projeto, com cores e cursor como no meu terminal, um botão por sessão. Clicar no terminal do painel o abre em outra aba do navegador, em tela cheia, com projeto e sessão no título. Nesta feature é só leitura: o que eu digito não chega à sessão. Isso substitui a regra de não haver controles na tela (FR-018). Só funciona quando ligado ao iniciar o servidor e com o token mostrado no terminal. Pedidos de outros sites são recusados. Fechar a aba não encerra a sessão. Se o projeto não tiver sessão, a tela explica como abrir uma."

**Atualização (feature 006)**: a feature 006 (`specs/006-digitar-no-terminal`) substitui, só para a aba de tela cheia com a visualização e o controle ligados e o token aceito, a história 4 e os requisitos FR-010, FR-018, FR-019, FR-020 e FR-035 e o SC-004 desta spec. O painel da pasta continua só para ver, e o mouse nunca chega à sessão.

**Atualização (feature 007)**: a feature 007 (`specs/007-entrar-uma-vez`, FR-024) substitui nesta spec: os cenários 7 e 8 da história 2 (só quanto a pedir o token ao recarregar ou abrir o endereço; tirar o token do endereço continua), os cenários 6, 10 e 11 da história 3, o cenário 5 da história 7, o FR-008 (o token não vai mais à aba nova no endereço), o FR-013 e o FR-014 (o token passa a abrir um acesso, e é o acesso que todo pedido leva) e o FR-015 (o token continua fora do navegador, mas o acesso fica guardado num cookie por até 8 horas). O resto continua valendo.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ver ao vivo o terminal das sessões de um projeto (Priority: P1)

Eu clico na pasta de um projeto e vejo um botão para cada sessão do tmux daquele projeto, com o nome da sessão, e o terminal de uma delas. Escolho outra sessão clicando no botão dela. O que aparece é o que eu veria no meu terminal: o mesmo texto, nas mesmas colunas e linhas, com as mesmas cores e estilos e com o cursor no mesmo lugar. Enquanto a sessão muda, a tela muda junto, sem eu fazer nada.

**Why this priority**: É o objetivo da feature. Hoje a tela diz que um agente está trabalhando ou esperando, mas não deixa ver o que ele está fazendo. Sem isso, eu volto ao terminal para descobrir.

**Independent Test**: Com a visualização ligada, abrir duas sessões do tmux na pasta de um projeto cadastrado, clicar na pasta dele e conferir que aparecem dois botões, que o terminal mostrado é o de uma das sessões, que trocar de botão troca o terminal, que cores e cursor estão certos, e que um comando rodado na sessão aparece na tela em até 1 segundo.

**Acceptance Scenarios**:

1. **Given** um projeto com duas sessões do tmux, **When** clico na pasta dele, **Then** vejo dois botões, cada um com o nome de uma sessão, e o terminal de uma delas, com o botão dela marcado como o escolhido.
2. **Given** o terminal de uma sessão à vista, **When** clico no botão de outra sessão, **Then** o terminal mostrado passa a ser o dessa sessão e o botão dela fica marcado.
3. **Given** o terminal de uma sessão à vista, **When** o programa na sessão escreve algo novo, **Then** o texto aparece na tela em até 1 segundo, sem eu recarregar nem fazer nada.
4. **Given** uma sessão que usa cores (16 cores, 256 cores e cores de 24 bits), negrito, sublinhado e vídeo invertido, **When** olho o terminal, **Then** as cores e os estilos são os mesmos do meu terminal.
5. **Given** uma sessão com o cursor numa posição, **When** olho o terminal, **Then** o cursor aparece na mesma posição, bem visível, e acompanha o movimento dele.
6. **Given** uma sessão cujo terminal tem 200 colunas e uma janela do navegador mais estreita, **When** olho o terminal, **Then** o conteúdo não é quebrado nem reorganizado: as linhas e colunas ficam como no terminal, com rolagem na tela se não couberem.
7. **Given** uma sessão com um programa de tela cheia (como um editor), **When** olho o terminal, **Then** vejo a tela do programa como no meu terminal.
8. **Given** uma sessão com texto acentuado, emojis ou caracteres largos, **When** olho o terminal, **Then** os caracteres aparecem corretos e alinhados.
9. **Given** vários projetos com sessões, **When** clico na pasta de um deles, **Then** só vejo os botões das sessões daquele projeto, e nenhuma sessão de outro projeto ou sem projeto aparece.

---

### User Story 2 - Abrir o terminal em tela cheia noutra aba (Priority: P1)

Ao clicar no terminal mostrado, ele abre noutra aba do navegador, em tela cheia: a página toda é o terminal daquela sessão, sem as pastas e sem o topo. O título da aba tem o nome do projeto e o da sessão, para eu achar a aba entre as outras. A tela cheia também é só leitura e ao vivo.

**Why this priority**: O terminal ao lado das pastas é pequeno para acompanhar um agente de perto. A aba separada deixa um terminal à vista num monitor e voltar às pastas na outra aba.

**Independent Test**: Com um terminal à vista, clicar nele e conferir que abre uma aba nova, que a página inteira é o terminal da mesma sessão, que o título traz projeto e sessão, que ele atualiza ao vivo sem pedir o token de novo, e que nada digitado chega à sessão.

**Acceptance Scenarios**:

1. **Given** o terminal de uma sessão à vista, **When** clico nele, **Then** abre uma aba nova do navegador, e a aba em que eu estava continua como estava.
2. **Given** a aba nova aberta, **When** olho a página, **Then** o terminal da mesma sessão ocupa a página toda, sem as pastas, sem o topo e sem os botões das outras sessões.
3. **Given** a aba nova aberta, **When** olho o título dela, **Then** ele tem o nome do projeto e o nome da sessão.
4. **Given** a aba nova aberta, **When** a sessão muda, **Then** a tela cheia mostra a mudança em até 1 segundo, com cores e cursor como no terminal.
5. **Given** o token já aceito na aba de onde cliquei, **When** a aba nova abre, **Then** ela mostra o terminal sem pedir o token de novo.
6. **Given** a aba nova aberta, **When** digito, colo, aperto teclas ou clico no terminal, **Then** nada chega à sessão, e a tela cheia mostra a indicação de que é só leitura.
7. **Given** a aba nova aberta, **When** recarrego a página, abro o endereço dela em outra janela ou reinicio o servidor, **Then** a tela pede o token antes de mostrar qualquer coisa.
8. **Given** o endereço da aba nova, **When** olho o endereço da barra do navegador, **Then** o token não aparece, porque a página o tira do endereço assim que abre.
9. **Given** uma aba de tela cheia já aberta para uma sessão, **When** clico de novo no terminal dessa sessão, **Then** nenhuma aba nova abre: a aba existente é reaproveitada e trazida à frente. Para outra sessão, abre-se outra aba.
10. **Given** a sessão encerrada depois de a aba abrir, **When** olho a aba, **Then** ela mostra que a sessão acabou e o último conteúdo continua legível.
11. **Given** o navegador bloqueando a abertura de abas novas, **When** clico no terminal, **Then** a tela avisa que o navegador bloqueou, e nada quebra.
12. **Given** um endereço de tela cheia de uma sessão que não existe ou que não é mais do projeto, **When** abro a aba, **Then** a tela diz que a sessão não foi encontrada, sem mostrar terminal nenhum.
13. **Given** a visualização desligada, **When** abro o endereço de uma tela cheia, **Then** a tela diz que a visualização está desligada e não mostra terminal nenhum.

---

### User Story 3 - Só funciona quando ligado e com o token (Priority: P1)

A visualização vem desligada. Eu a ligo ao iniciar o servidor. Com ela ligada, o servidor mostra no terminal em que foi iniciado um token, e a tela só mostra um terminal depois de eu informar esse token. Pedidos sem token, com token errado ou vindos de outro site são recusados e não revelam nada do terminal.

**Why this priority**: Um terminal mostra o que está na tela do agente, que pode incluir código e segredos. Sem essas proteções, qualquer página aberta no navegador poderia espiar as sessões. É condição para a feature existir (princípio II da constituição).

**Independent Test**: Iniciar o servidor sem ligar a visualização e conferir que nenhum terminal é mostrado nem entregue. Reiniciar com ela ligada e conferir que a tela pede o token, que o token errado é recusado, que o certo libera, e que um pedido feito a partir de outro site ou sem token é recusado.

**Acceptance Scenarios**:

1. **Given** o servidor iniciado sem ligar a visualização, **When** clico numa pasta, **Then** a tela diz que a visualização está desligada e como ligá-la ao iniciar o servidor, e nenhum terminal é mostrado.
2. **Given** o servidor iniciado sem ligar a visualização, **When** qualquer pedido de terminal chega ao servidor, **Then** ele é recusado e nada do terminal é entregue.
3. **Given** o servidor iniciado com a visualização ligada, **When** olho o terminal onde ele foi iniciado, **Then** vejo o token e a indicação de que a visualização está ligada.
4. **Given** a visualização ligada e nenhum token informado, **When** clico numa pasta, **Then** a tela pede o token, e nenhum terminal é mostrado antes de ele ser aceito.
5. **Given** a tela pedindo o token, **When** informo um token errado, **Then** a tela diz que o token não confere, nada do terminal é mostrado e posso tentar de novo.
6. **Given** a tela pedindo o token, **When** informo o token certo, **Then** o terminal do projeto aparece, e as próximas pastas que eu abrir não pedem o token de novo enquanto a página estiver aberta.
7. **Given** um pedido de terminal sem token, ou com token errado, **When** ele chega ao servidor, **Then** ele é recusado e a resposta não contém nada do terminal.
8. **Given** uma página de outro site aberta no mesmo navegador, **When** ela tenta pedir um terminal ao servidor, mesmo com o token certo, **Then** o pedido é recusado.
9. **Given** um computador da rede, **When** ele tenta pedir um terminal ao servidor, **Then** a conexão é recusada.
10. **Given** o servidor reiniciado, **When** volto à tela, **Then** o token antigo não vale mais e a tela pede o novo.
11. **Given** a visualização ligada, **When** recarrego a página, **Then** a tela pede o token de novo, porque ele não fica guardado no navegador.

---

### User Story 4 - Só leitura: o que eu digito não chega à sessão (Priority: P1)

A tela mostra o terminal, mas não age sobre ele. Se eu digitar, colar, apertar teclas ou rolar o mouse sobre o terminal, nada disso chega à sessão. O clique no terminal não vai à sessão: ele só abre a tela cheia. A tela deixa claro que é só leitura.

**Why this priority**: É a fronteira desta feature. Ver e controlar são opções separadas na constituição, e esta feature liga só o ver. Se uma tecla vazasse para a sessão, um agente poderia ser comandado sem a proteção que o controle exige.

**Independent Test**: Com um terminal à vista e com uma tela cheia aberta, digitar texto, colar texto, apertar teclas especiais (Enter, Ctrl+C, setas, Esc), rolar e clicar sobre o terminal; conferir que o conteúdo da sessão não mudou e que nada foi enviado a ela. Procurar na tela qualquer campo ou botão que envie texto, teclas ou comandos e não achar.

**Acceptance Scenarios**:

1. **Given** um terminal à vista, **When** digito texto com o foco sobre ele, **Then** nada chega à sessão e o conteúdo dela não muda.
2. **Given** um terminal à vista, **When** colo texto, **Then** nada chega à sessão.
3. **Given** um terminal à vista, **When** aperto Enter, Ctrl+C, Esc, Tab ou setas, **Then** nada chega à sessão.
4. **Given** um terminal à vista, **When** rolo o mouse sobre ele, **Then** nada chega à sessão: o programa dela não recebe rolagem.
5. **Given** um terminal à vista, **When** clico nele, **Then** o clique só abre a tela cheia e o programa da sessão não recebe clique nenhum.
6. **Given** a tela com o terminal à vista, **When** procuro um campo, botão ou atalho que envie texto, teclas ou comandos a uma sessão, **Then** não existe nenhum.
7. **Given** um terminal à vista, **When** olho a tela, **Then** vejo uma indicação clara de que ele é só leitura.
8. **Given** um terminal à vista, **When** o servidor recebe um pedido para enviar texto ou teclas a uma sessão, **Then** ele o recusa, porque esta feature não oferece esse caminho.
9. **Given** um terminal à vista, **When** olho a sessão no tmux depois de usar a tela, **Then** o tamanho, a janela e o painel ativos e o conteúdo são os mesmos de antes de eu abrir a tela.

---

### User Story 5 - Fechar a aba não encerra a sessão (Priority: P2)

Posso fechar a aba de tela cheia, fechar o terminal da pasta ou fechar o navegador. Em nenhum desses casos a sessão do tmux é encerrada, nem o programa que roda nela.

**Why this priority**: Quem olha não pode derrubar o agente por acidente. Importante, mas vem depois de ver e proteger.

**Independent Test**: Com um agente rodando numa sessão, abrir a tela cheia dela, fechar essa aba, fechar o terminal da pasta, fechar o navegador, e conferir pelo tmux que a sessão e o programa continuam rodando, com o mesmo conteúdo.

**Acceptance Scenarios**:

1. **Given** uma aba de tela cheia aberta, **When** fecho a aba, **Then** a sessão continua rodando e o terminal da pasta, se estiver à vista noutra aba, continua mostrando-a.
2. **Given** o terminal de uma pasta à vista, **When** fecho o terminal da pasta e volto às pastas, **Then** todas as sessões continuam rodando.
3. **Given** um terminal à vista, **When** fecho a aba do navegador ou o navegador, **Then** a sessão continua rodando.
4. **Given** um terminal à vista, **When** a conexão da tela com o servidor cai, **Then** a sessão continua rodando.
5. **Given** o terminal da pasta fechado, **When** clico de novo na pasta do projeto, **Then** vejo os botões e o terminal com o conteúdo atual.
6. **Given** a tela aberta em duas abas, **When** fecho uma, **Then** a outra continua mostrando a sessão normalmente.
7. **Given** a aba da tela principal fechada, **When** olho uma aba de tela cheia aberta antes, **Then** ela continua mostrando a sessão ao vivo, sem pedir o token de novo.

---

### User Story 6 - Projeto sem sessão: a tela explica como abrir uma (Priority: P2)

Quando clico na pasta de um projeto que não tem nenhuma sessão do tmux, a tela não fica em branco nem mostra erro: ela explica que o projeto não tem sessão e como abrir uma na pasta dele.

**Why this priority**: É o caso mais comum de primeira vez e evita a impressão de que a feature quebrou. Não bloqueia o resto.

**Independent Test**: Cadastrar um projeto sem nenhuma sessão do tmux, clicar na pasta dele e conferir que aparece a explicação com o comando para abrir uma sessão na pasta do projeto. Abrir a sessão seguindo o texto e conferir que o botão aparece sozinho.

**Acceptance Scenarios**:

1. **Given** um projeto sem sessão, **When** clico na pasta dele, **Then** a tela explica que ele não tem sessão do tmux e mostra como abrir uma na pasta do projeto, em português.
2. **Given** a explicação na tela, **When** abro uma sessão na pasta do projeto, **Then** o botão dela aparece sozinho, o terminal passa a ser mostrado e a explicação some, sem eu recarregar a página.
3. **Given** o tmux não instalado ou sem nenhum servidor rodando, **When** clico numa pasta, **Then** a tela mostra a mesma explicação, sem erro técnico e sem derrubar a tela.
4. **Given** um projeto com uma única sessão à vista, **When** a sessão termina, **Then** o botão e o terminal mostram que ela foi encerrada, o último conteúdo continua legível, e ao reabrir a pasta vejo a explicação de projeto sem sessão.

---

### User Story 7 - Acompanhar sessões que surgem, acabam e a conexão (Priority: P2)

Com o terminal da pasta à vista, os botões acompanham as sessões do projeto: uma sessão nova ganha botão, uma sessão que acaba é marcada como encerrada, e uma queda de conexão é avisada, sem nunca mostrar como ao vivo o que está desatualizado.

**Why this priority**: Sessões nascem e morrem o tempo todo. Sem isso, a tela mostraria botões de sessões mortas ou esconderia as novas.

**Independent Test**: Com um terminal à vista, criar e encerrar sessões do projeto e conferir os botões. Desligar o servidor e conferir o aviso e a marca de desatualizado, na tela principal e na de tela cheia; religar e conferir a recuperação.

**Acceptance Scenarios**:

1. **Given** um terminal à vista, **When** uma nova sessão começa na pasta do projeto, **Then** um botão novo aparece em até 5 segundos, sem recarregar a página e sem trocar o terminal que estou vendo.
2. **Given** o terminal de uma sessão à vista, **When** ela termina, **Then** o botão e o terminal mostram que a sessão foi encerrada e deixam de se atualizar, e o último conteúdo continua legível até eu escolher outra sessão ou reabrir a pasta.
3. **Given** um terminal à vista, **When** a conexão com o servidor cai, **Then** aparece o aviso de conexão perdida e o terminal aparece marcado como desatualizado, de modo que eu não o tome por ao vivo.
4. **Given** a conexão perdida, **When** o servidor volta, **Then** a tela se reconecta sozinha, sem pedir o token de novo se a página não foi recarregada, e o terminal mostra o conteúdo atual.
5. **Given** o servidor reiniciado (com outro token), **When** a tela tenta se reconectar, **Then** ela pede o novo token, e não mostra terminal nenhum enquanto isso.
6. **Given** vários projetos com sessões, **When** abro outra pasta, **Then** vejo os botões dela, e o terminal da pasta anterior deixa de ser atualizado, de modo que só se acompanhe o que está à vista.
7. **Given** uma aba de tela cheia aberta e a conexão perdida, **When** olho a aba, **Then** ela mostra o aviso e o terminal marcado como desatualizado, e se recupera sozinha quando o servidor volta.

---

### Edge Cases

- Sessão com várias janelas ou painéis do tmux: o terminal mostra a janela ativa da sessão, inteira, com todos os painéis e a barra de status dela, como o tmux a mostraria a quem a olhasse. As outras janelas ficam fora desta feature.
- A sessão muda de pasta (o usuário dá `cd` para fora do projeto): ela deixa de ser do projeto e o botão some. Se entrar na pasta de outro projeto, passa a ser desse. Uma tela cheia dela passa a mostrar que a sessão não foi encontrada no projeto.
- Projetos com pastas aninhadas (uma dentro da outra): a sessão pertence ao projeto de pasta mais específica, e não aparece nos dois.
- Nome de sessão ou de projeto com espaços, acentos ou caracteres especiais: o botão, o título da aba e o endereço da tela cheia funcionam, e o servidor não os interpreta como comando.
- Nome de sessão muito longo: o botão fica legível, sem quebrar o desenho dos outros, e o nome completo continua disponível a leitor de tela.
- Muitas sessões num projeto: os botões continuam alcançáveis, com quebra de linha ou rolagem se não couberem.
- Sessão que escreve sem parar (muito texto por segundo): a tela continua responsiva, o servidor não atrasa, e o Claude Code e o recebimento de eventos não são afetados.
- Terminal com conteúdo sensível (código, segredos): aparece só para quem informou o token, nunca é gravado em disco, em log, nem no armazenamento do navegador, e some da tela ao fechar a aba.
- Terminal em tamanho diferente da janela, inclusive na tela cheia: o conteúdo mantém linhas e colunas do terminal, com rolagem se não couber, e a tela não pede à sessão que mude de tamanho.
- Terminal sem nenhum conteúdo: a área mostra o terminal vazio com o cursor, e não uma mensagem de erro.
- Pedido para uma sessão que o servidor não listou (nome inventado, ou sessão de outro projeto): é recusado como qualquer outro pedido inválido.
- Resposta do servidor incompleta ou inválida: a tela trata como falha de conexão e não mostra conteúdo inventado.
- Abro a tela em mais de uma aba ao mesmo tempo: todas mostram o mesmo terminal, e cada aba aberta por conta própria pede o seu token.
- Pessoa com preferência por menos movimento: nada na tela se move além do conteúdo do terminal, e o cursor não precisa piscar para ser percebido.
- Leitor de tela: o terminal não é lido linha a linha a cada mudança, para não inundar quem o usa. O nome da sessão, o estado (ao vivo, desatualizado ou encerrado) e a indicação de só leitura são anunciados.
- O servidor ou o tmux falham: o Claude Code segue funcionando normalmente, e a tela mostra o aviso e o terminal marcado como desatualizado.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Com a visualização ligada e o token aceito, ao clicar na pasta de um projeto a tela DEVE mostrar um botão por sessão do tmux daquele projeto, com o nome da sessão, e o terminal de uma delas. O botão da sessão mostrada DEVE aparecer marcado como o escolhido. Clicar noutro botão DEVE trocar o terminal mostrado.
- **FR-002**: Uma sessão pertence a um projeto quando a pasta de trabalho dela é a pasta do projeto ou está dentro dela. Se a pasta estiver dentro de mais de um projeto, a sessão DEVE pertencer só ao de pasta mais específica. A tela NUNCA DEVE mostrar numa pasta uma sessão que não é do projeto dela.
- **FR-003**: O terminal mostrado DEVE reproduzir o do tmux: o mesmo texto, nas mesmas linhas e colunas, com as cores (16 cores, 256 cores e 24 bits) e os estilos (negrito, sublinhado, vídeo invertido e semelhantes) e o cursor na mesma posição e visível.
- **FR-004**: A tela DEVE atualizar o terminal sozinha, sem recarregar e sem ação minha. Uma mudança na sessão DEVE aparecer em até 1 segundo.
- **FR-005**: A tela NÃO DEVE reorganizar o conteúdo do terminal para a janela: linhas e colunas ficam como na sessão, com rolagem na tela quando não couberem. Ver NÃO DEVE mudar o tamanho da sessão.
- **FR-006**: Clicar no terminal mostrado DEVE abrir, noutra aba do navegador, o terminal da mesma sessão em tela cheia, sem mudar a aba de origem. Clicar de novo no terminal de uma sessão que já tem aba de tela cheia aberta DEVE reaproveitar essa aba, e não abrir outra. Esse clique NÃO DEVE chegar à sessão. A abertura DEVE poder ser feita também pelo teclado.
- **FR-007**: Em tela cheia, o terminal DEVE ocupar a página toda, sem as pastas, sem o topo e sem os botões das outras sessões, e a aba DEVE ter no título o nome do projeto e o da sessão. A tela cheia DEVE ter o mesmo conteúdo, a mesma atualização ao vivo (FR-003 a FR-005), o mesmo só leitura e os mesmos avisos de estado e de conexão que o terminal da pasta.
- **FR-008**: A aba de tela cheia aberta por clique NÃO DEVE pedir o token de novo. O token chega à aba nova no fragmento (#) do endereço, e a página DEVE tirá-lo da barra de endereço assim que o lê. Se a aba for recarregada, aberta pelo endereço noutra janela ou o servidor reiniciar, a tela DEVE pedir o token antes de mostrar qualquer coisa. Se a tela não puder abrir a aba (por exemplo, o navegador a bloqueou), DEVE avisar com clareza.
- **FR-009**: Se o endereço da tela cheia apontar para um projeto ou sessão que o servidor não lista, a tela DEVE mostrar que a sessão não foi encontrada e nenhum terminal.
- **FR-010**: A visualização DEVE vir desligada por padrão e só ser ligada ao iniciar o servidor. Ligá-la NÃO DEVE ligar nenhuma forma de controle, e esta feature não cria opção de controle.
- **FR-011**: Com a visualização desligada, o servidor DEVE recusar todo pedido de terminal e NÃO DEVE entregar nada dele. Ao clicar numa pasta ou abrir uma tela cheia, a tela DEVE dizer que a visualização está desligada e como ligá-la ao iniciar o servidor. O estado ligado ou desligado é a única coisa sobre o terminal que a tela pode saber sem token.
- **FR-012**: Com a visualização ligada, o servidor DEVE gerar, a cada partida, um token imprevisível e mostrá-lo no terminal onde foi iniciado. O token NÃO DEVE ser gravado em arquivo nem em log.
- **FR-013**: Todo pedido de terminal DEVE levar o token. O servidor DEVE recusar o pedido sem token ou com token errado, sem revelar nada do terminal.
- **FR-014**: A tela DEVE pedir o token ao abrir um terminal sem token aceito, dizer com clareza quando ele não conferir, permitir tentar de novo e não mostrar nenhum terminal antes de ele ser aceito.
- **FR-015**: O token DEVE ficar só na memória das páginas abertas. NÃO DEVE ser guardado no navegador (armazenamento ou cookie) nem em disco, e a página DEVE tirá-lo do endereço assim que o lê. O histórico do próprio navegador está fora do alcance da página, e por isso o token vale só até o servidor reiniciar. Recarregar uma página ou reiniciar o servidor exige informá-lo de novo.
- **FR-016**: O servidor DEVE conferir a origem de todo pedido de terminal e recusar o que não vier da própria tela, em especial o vindo de outro site, mesmo com o token certo. O servidor DEVE continuar aceitando conexões apenas da própria máquina.
- **FR-017**: O servidor SÓ DEVE agir em sessões que ele mesmo listou como do projeto. Qualquer outro alvo DEVE ser recusado.
- **FR-018**: Esta feature NÃO DEVE enviar a nenhuma sessão texto, teclas, cliques, rolagem, colagem ou comando. Nada que eu digite, cole, role ou clique na tela DEVE chegar à sessão, e o servidor DEVE recusar qualquer pedido que tente isso.
- **FR-019**: A tela NÃO DEVE oferecer campo, botão ou atalho que envie algo a uma sessão. Os únicos controles são os de navegação: abrir e fechar o terminal da pasta, escolher a sessão, abrir a tela cheia e informar o token.
- **FR-020**: O terminal, na pasta e em tela cheia, DEVE trazer uma indicação visível de que é só leitura.
- **FR-021**: Ver NÃO DEVE alterar a sessão: nem o tamanho, nem a janela ou o painel ativos, nem o conteúdo, nem o que está em primeiro plano nela.
- **FR-022**: Fechar a aba de tela cheia, fechar o terminal da pasta, fechar o navegador ou perder a conexão NÃO DEVE encerrar a sessão do tmux nem o programa que roda nela.
- **FR-023**: Se o projeto não tiver sessão, ao clicar na pasta a tela DEVE explicar, em português, que ele não tem sessão do tmux e como abrir uma na pasta do projeto. Se o tmux não estiver instalado ou não tiver servidor rodando, DEVE mostrar a mesma explicação, sem erro técnico. Se o tmux for mais antigo que o 3.2, DEVE dizer que a visualização precisa do tmux 3.2 ou mais novo.
- **FR-024**: Com o terminal da pasta à vista, a tela DEVE acompanhar as sessões do projeto sozinha: botões novos para sessões novas, e a marca de "encerrada" para as que terminaram, sem recarregar e sem trocar o terminal que estou vendo. Uma sessão nova DEVE ganhar botão em até 5 segundos.
- **FR-025**: A tela só DEVE acompanhar ao vivo o terminal que está à vista, na pasta ou em tela cheia. Ao fechar o terminal da pasta, abrir outra pasta ou escolher outra sessão, o acompanhamento anterior DEVE parar.
- **FR-026**: Ao perder a conexão, a tela DEVE avisar com clareza e marcar cada terminal como desatualizado, de um jeito que não se confunda com ao vivo. Ao voltar, DEVE se reconectar sozinha e mostrar o conteúdo atual. Se o token deixou de valer, DEVE pedir o novo.
- **FR-027**: O conteúdo de terminal NUNCA DEVE ser gravado em disco, em log, no armazenamento do navegador nem em qualquer outro lugar fora da tela. Ao fechar a aba, ele DEVE sumir da tela.
- **FR-028**: O servidor NÃO DEVE guardar o conteúdo do terminal além do necessário para entregá-lo à tela naquele momento.
- **FR-029**: Nenhum comando DEVE passar por shell. O tmux DEVE ser chamado com lista de argumentos, e nome de projeto ou de sessão vindo de fora NUNCA DEVE ser montado numa linha de comando.
- **FR-030**: Uma falha da visualização, do tmux ou da conexão NUNCA DEVE atrapalhar nem atrasar o Claude Code nem o recebimento de eventos pelo servidor. O estado das pastas DEVE continuar atualizando em até 2 segundos com terminais abertos.
- **FR-031**: Cada pasta DEVE poder ser ativada pelo mouse e pelo teclado para abrir o terminal do projeto. Os botões de sessão e a abertura da tela cheia DEVEM ser alcançáveis e acionáveis pelo teclado, com foco visível, e o teclado NUNCA DEVE ficar preso na área do terminal.
- **FR-032**: Para leitor de tela, cada botão de sessão DEVE informar o nome da sessão, o estado (ao vivo, desatualizada ou encerrada) e se é o escolhido, e o terminal DEVE informar que é só leitura. A perda de conexão e as mensagens de token, de visualização desligada, de sessão não encontrada e de projeto sem sessão DEVEM ser anunciadas.
- **FR-033**: Todos os textos da tela desta feature DEVEM estar em português.
- **FR-034**: A tela DEVE continuar sem buscar nada fora do computador e a aparecer completa sem internet.
- **FR-035**: Esta feature substitui, só para ver, a regra de que a tela não mostra terminais nem oferece controles (FR-026 da feature 004, antes FR-018 da 003), e o FR-029 e o SC-012 da feature 004 quanto a mostrar código. Passam a valer: mostrar o terminal só com a visualização ligada e o token aceito, e o conteúdo dele só na área do terminal. Continuam proibidos: enviar qualquer coisa a uma sessão, e mostrar ou guardar código, comandos, prompts ou segredos em qualquer outro lugar da tela, em log ou em disco.

### Key Entities *(include if feature involves data)*

- **Visualização**: a opção de ver os terminais, desligada por padrão e ligada só ao iniciar o servidor. Separada de qualquer controle.
- **Token**: o segredo gerado a cada partida com a visualização ligada, mostrado só no terminal do servidor e informado por mim na tela. Vale até o servidor reiniciar.
- **Sessão do projeto**: uma sessão do tmux cuja pasta de trabalho é a do projeto ou está dentro dela. Tem um nome e um estado (ao vivo, desatualizada, encerrada).
- **Botão de sessão**: a representação de uma sessão na pasta, com o nome dela. Escolhe qual terminal é mostrado.
- **Terminal**: o conteúdo visível da sessão (texto, cores, estilos e cursor), mostrado só para leitura.
- **Terminal da pasta**: a área aberta ao clicar numa pasta, com os botões das sessões do projeto e o terminal escolhido, ou a explicação de que não há sessão, de que a visualização está desligada ou de que o token é necessário.
- **Tela cheia**: a aba do navegador, aberta ao clicar no terminal, em que o terminal de uma sessão ocupa a página toda, com o projeto e a sessão no título.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Com a visualização ligada e o token já informado, o terminal de um projeto aparece em até 3 segundos depois de eu clicar na pasta, e o de outra sessão em até 1 segundo depois de eu clicar no botão dela.
- **SC-002**: Em 100% dos casos de teste, uma mudança na sessão aparece na tela, na pasta e em tela cheia, em até 1 segundo.
- **SC-003**: Em 100% dos casos de teste com um exemplo de referência (16 cores, 256 cores, 24 bits, negrito, sublinhado, vídeo invertido, caracteres acentuados e largos e cursor), o que a tela mostra é igual ao que o tmux mostra, no texto, nas cores, nos estilos e na posição do cursor.
- **SC-004**: Em 100% dos casos de teste de digitar, colar, apertar teclas especiais, clicar e rolar sobre o terminal, na pasta e em tela cheia, nada chega à sessão e o conteúdo, o tamanho, a janela e o painel ativos dela ficam iguais.
- **SC-005**: Em 100% dos casos de teste, um clique no terminal abre uma aba em tela cheia da mesma sessão, com o título contendo o nome do projeto e o da sessão e sem pedir o token de novo, o token não aparece no endereço dela depois de aberta, e um segundo clique na mesma sessão reaproveita a aba.
- **SC-006**: Com a visualização desligada, 100% dos pedidos de terminal são recusados e nenhum conteúdo de terminal é entregue.
- **SC-007**: Em 100% dos casos de teste, são recusados e não revelam nada do terminal: o pedido sem token, o com token errado, o vindo de outro site (mesmo com o token certo), o vindo de outra máquina da rede e o que aponta a uma sessão que o servidor não listou.
- **SC-008**: Em 100% dos casos de teste, a sessão e o programa dela continuam rodando, com o mesmo conteúdo, depois de fechar a aba de tela cheia, fechar o terminal da pasta, fechar o navegador e perder a conexão.
- **SC-009**: Em 100% dos projetos sem sessão, a tela mostra a explicação de como abrir uma, e nunca uma área em branco nem um erro técnico.
- **SC-010**: Depois de usar a visualização com um texto marcador conhecido nas sessões, esse texto não existe em nenhum arquivo gravado, em nenhum log e em nenhum armazenamento do navegador, e o token também não, em 100% dos casos de teste.
- **SC-011**: Com até 5 terminais abertos (na pasta e em abas de tela cheia), uma mudança de estado de projeto continua aparecendo nas pastas e na contagem do topo em até 2 segundos, como antes.
- **SC-012**: Em 100% dos casos de teste, o número de botões é igual ao de sessões do projeto, e uma sessão nova ou encerrada aparece na tela em até 5 segundos.
- **SC-013**: Quando o servidor deixa de responder, os terminais aparecem marcados como desatualizados em até 5 segundos. Quando ele volta, a tela se recupera sozinha em até 10 segundos, sem token novo se a página não foi recarregada.
- **SC-014**: Todas as ações da feature (abrir a pasta, informar o token, escolher a sessão, abrir a tela cheia) podem ser feitas só pelo teclado, e o foco nunca fica preso na área do terminal.

## Assumptions

- A visualização é uma opção do servidor, desligada por padrão e ligada só ao iniciar. O nome e a forma exata da opção ficam para o planejamento. Ligar a visualização não liga o controle, e o controle (enviar texto e teclas) é outra feature, sob as regras da constituição.
- Esta feature atende ao princípio II da constituição para ver: opção desligada por padrão, token em todo pedido, conferência de origem, ação só em sessões que o servidor listou, tmux chamado com lista de argumentos e nada de conteúdo de terminal em disco ou log.
- "O que eu digito não chega à sessão" vale para qualquer forma de entrada: teclado, colagem, mouse e rolagem. O único clique com efeito é o do terminal, que abre a tela cheia e nunca chega à sessão.
- A regra citada como FR-018 é a da feature 003 (a tela nunca oferece controle que envie algo a uma sessão). A feature 004 a manteve como FR-026, e o FR-018 dela hoje trata da perda de conexão. Esta spec substitui só a parte de não mostrar terminais, e mantém a de não enviar nada (FR-018 e FR-035). O texto da feature 004 que diz que as pastas não têm ação ao serem ativadas, e as regras acima, precisam ser atualizados no planejamento para as duas specs não se contradizerem.
- "Em tela cheia" quer dizer que o terminal ocupa a página toda da aba nova. Não é o modo de tela cheia do navegador, que esconderia o título da aba. O terminal mantém as linhas e colunas da sessão, sem ampliar nem reduzir o texto para caber, com rolagem se a janela for menor.
- "Fechar a aba" vale para a aba de tela cheia e para a aba do navegador em geral. Os botões de sessão não se fecham: eles acompanham as sessões que existem.
- A aba de tela cheia aberta por clique recebe o projeto, a sessão e o token no fragmento (#) do endereço, e a página tira o token do endereço assim que o lê, sem guardá-lo no armazenamento do navegador nem em disco (FR-008 e FR-015). Aberta de outra forma, ou recarregada, ela pede o token.
- O título da aba segue o formato "projeto" e "sessão" juntos. O texto exato fica para o planejamento.
- A associação de uma sessão a um projeto é pela pasta de trabalho atual dela. Não há configuração extra por projeto nesta feature.
- A pasta mostra o terminal de uma sessão por vez. Ao abrir a pasta, a escolhida é a primeira da lista, e uma sessão nova não troca a que estou vendo. A ordem exata dos botões fica para o planejamento.
- Cada botão mostra uma sessão e cada tela cheia mostra a janela ativa dela, inteira, como o tmux a mostra. Ver as outras janelas da sessão fica para outra feature.
- As 16 cores básicas seguem o tema do terminal da tela, e não o do terminal do usuário, que o servidor não conhece. As cores de 256 e de 24 bits saem iguais.
- Mostra-se só a área visível do terminal. O histórico de rolagem do tmux e o modo de cópia ficam fora.
- O token não precisa ser decorado: o usuário o copia do terminal do servidor.
- A tela saber se a visualização está ligada, sem token, não revela nada de sessões ou de projetos.
- O estado das pastas (trabalhando, esperando você, parado, sem sinal) continua sendo calculado como nas features anteriores. Esta feature não muda o cálculo.
- A lista de projetos continua vindo do arquivo de configuração lido na partida, e a pasta de cada projeto é a que está nele.
- Um único usuário usa a tela, no mesmo computador do servidor, sem login além do token. O navegador é um navegador atual e comum.
- Esta feature depende do servidor e do estado da feature 001, da tela da 002 e da tela de pastas da 004, e do tmux instalado no computador (`specs/001-agent-state-tracking`, `specs/002-browser-state-screen`, `specs/004-tela-pastas`).
