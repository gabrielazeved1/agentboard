# Feature Specification: Digitar no terminal (controle)

**Feature Branch**: a definir (spec em `specs/006-digitar-no-terminal`)

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Na aba do terminal, digito direto nele, como num terminal normal (o painel continua só para ver): Enter, Esc, setas, Tab e Ctrl+C funcionam, sem caixa separada para comandos. Só funciona com uma opção própria ao iniciar o servidor, além da que liga a visualização, e com o mesmo token. A tela mostra com clareza em qual projeto e sessão estou digitando. O que digito não é gravado em disco nem em log."

**Atualização (feature 007)**: a feature 007 (`specs/007-entrar-uma-vez`, FR-024) substitui, no FR-011 e no FR-020 desta spec, "o token" por "o acesso aberto com o token". O resto continua valendo.

## User Scenarios & Testing *(mandatory)*

Neste texto, "aba do terminal" é a aba de tela cheia da feature 005, em que o terminal de uma sessão ocupa a página toda. "Painel da pasta" é o terminal pequeno que aparece ao clicar numa pasta. O painel da pasta continua só para ver.

### User Story 1 - Digitar direto no terminal da aba (Priority: P1)

Com o controle ligado, abro a aba do terminal de uma sessão, clico no terminal e digito. Cada tecla vai para a sessão como iria num terminal normal: texto, Enter, Esc, setas, Tab e Ctrl+C, entre outras. Não há caixa, campo nem botão separado para escrever comandos: o teclado fala direto com o terminal.

**Why this priority**: É o objetivo da feature. Hoje eu vejo o agente trabalhando, mas para responder a uma pergunta dele ou interrompê-lo preciso voltar ao terminal onde a sessão foi aberta.

**Independent Test**: Com visualização e controle ligados e o token aceito, abrir a aba do terminal de uma sessão com um shell e outra com um programa de tela cheia (como um editor). Clicar no terminal, digitar um comando e apertar Enter, navegar com as setas, completar com Tab, sair com Esc e interromper com Ctrl+C, e conferir que cada tecla teve o mesmo efeito de um terminal normal e que o resultado aparece na tela em até 1 segundo.

**Acceptance Scenarios**:

1. **Given** a aba do terminal de uma sessão com um shell, **When** clico no terminal, digito `echo oi` e aperto Enter, **Then** a sessão executa o comando e o resultado aparece no terminal em até 1 segundo.
2. **Given** um programa esperando uma resposta, **When** aperto Enter, **Then** a sessão recebe o Enter e o programa segue.
3. **Given** um programa de tela cheia que usa Esc, **When** aperto Esc, **Then** a sessão recebe o Esc e o programa reage como num terminal normal.
4. **Given** um programa que usa o histórico ou o menu por setas, **When** aperto as setas para cima, para baixo, para a esquerda e para a direita, **Then** a sessão recebe as quatro e o programa reage a cada uma.
5. **Given** um shell com um nome de arquivo começado, **When** aperto Tab, **Then** a sessão recebe o Tab e completa o nome como num terminal normal. A tecla não move o foco da página.
6. **Given** um programa rodando sem parar, **When** aperto Ctrl+C, **Then** a sessão recebe a interrupção e o programa para. Ctrl+C nunca é tratado como "copiar".
7. **Given** o terminal em foco, **When** aperto Backspace, Delete, Home, End, Page Up, Page Down, Shift+Tab, F1 a F12, Ctrl+letra ou Alt+tecla, **Then** a sessão recebe cada uma, com o mesmo efeito de um terminal normal.
8. **Given** o terminal em foco, **When** digito `ação ñ é` com acentos e `🙂`, **Then** a sessão recebe os caracteres certos e eles aparecem corretos e alinhados.
9. **Given** o terminal em foco, **When** seguro uma tecla apertada, **Then** a sessão recebe a repetição, e tudo chega na ordem em que digitei.
10. **Given** a aba do terminal, **When** procuro um campo, botão ou caixa para escrever comandos à parte, **Then** não existe nenhum: só o próprio terminal recebe o que digito.
11. **Given** o terminal em foco, **When** aperto um atalho reservado do navegador ou do sistema (como Cmd+T ou Ctrl+W), **Then** o navegador ou o sistema o trata como sempre e nada é enviado à sessão.
12. **Given** o terminal em foco, **When** olho a sessão no tmux, **Then** o tamanho dela, a janela ativa e o painel ativo são os mesmos de antes de eu digitar, e o que digitei foi para o painel ativo da janela ativa, o mesmo onde o terminal mostra o cursor.

---

### User Story 2 - Só funciona com o controle ligado e o mesmo token (Priority: P1)

O controle é uma opção do servidor, separada da que liga a visualização, e vem desligada. Ligá-la não liga a visualização, e a visualização ligada não liga o controle. Para digitar preciso das duas ligadas e do mesmo token que a visualização já pede: não há segundo token nem outra senha. Sem controle, sem token certo ou vindo de outro site, nada chega à sessão.

**Why this priority**: Um terminal executa o que recebe. É a condição para a feature existir (princípio II da constituição) e vem antes de qualquer conforto de uso.

**Independent Test**: Iniciar o servidor só com a visualização e conferir que a aba mostra o terminal mas nada do que digito chega à sessão, nem com o token certo. Reiniciar com as duas opções e conferir que digitar funciona. Tentar enviar teclas sem token, com token errado, de outro site, de outra máquina, para uma sessão que o servidor não listou, e a partir do painel da pasta, e conferir que tudo é recusado e nenhuma sessão muda.

**Acceptance Scenarios**:

1. **Given** o servidor iniciado só com a visualização ligada, **When** digito no terminal da aba, **Then** nada chega à sessão, e a tela diz que o controle está desligado e como ligá-lo ao iniciar o servidor.
2. **Given** o servidor iniciado só com a visualização ligada, **When** o servidor recebe um pedido para enviar teclas ou texto, mesmo com o token certo, **Then** ele o recusa e a sessão não muda.
3. **Given** o servidor iniciado com o controle ligado e a visualização desligada, **When** olho o terminal onde ele foi iniciado, **Then** vejo o aviso de que o controle não tem efeito sem a visualização, e a tela não mostra terminal nenhum nem aceita teclas.
4. **Given** o servidor iniciado com a visualização e o controle ligados, **When** olho o terminal onde ele foi iniciado, **Then** vejo o token como antes, mais um aviso claro de que o controle está ligado e de que quem tiver o token pode digitar nas sessões.
5. **Given** o controle ligado, **When** informo o token da visualização na aba do terminal, **Then** posso digitar, sem pedir nenhuma outra senha, confirmação ou token.
6. **Given** o controle ligado, **When** o servidor recebe um pedido para enviar teclas sem token, ou com token errado, **Then** ele o recusa, a sessão não muda e a resposta não revela nada do terminal.
7. **Given** uma página de outro site aberta no mesmo navegador, **When** ela tenta enviar teclas ao servidor, mesmo com o token certo, **Then** o pedido é recusado.
8. **Given** um computador da rede, **When** ele tenta enviar teclas ao servidor, **Then** a conexão é recusada.
9. **Given** o controle ligado, **When** o servidor recebe um pedido para enviar teclas a uma sessão que ele não listou (nome inventado, sessão de outro projeto ou sem projeto), **Then** ele o recusa.
10. **Given** o controle ligado e o painel da pasta à vista, **When** digito, colo, aperto teclas, clico ou rolo sobre ele, **Then** nada chega à sessão, e o painel indica que é só para ver e orienta a abrir a aba do terminal para digitar.
11. **Given** o controle ligado, **When** o servidor recebe teclas pela conexão do painel da pasta, **Then** ele as recusa, mesmo com o token certo.
12. **Given** o servidor reiniciado, **When** volto à aba, **Then** o token antigo não vale mais, a tela pede o novo, e nada que eu digitar chega à sessão antes de ele ser aceito.

---

### User Story 3 - Saber com clareza onde estou digitando (Priority: P1)

Em todo momento a tela mostra em qual projeto e em qual sessão estou digitando, e se o teclado está ou não indo para o terminal. Com várias abas de terminais abertas, não tenho dúvida de onde cada tecla vai parar.

**Why this priority**: Digitar na sessão errada pode interromper ou comandar o agente errado, sem como desfazer. Quem controla precisa saber onde está.

**Independent Test**: Abrir duas abas de terminal, de projetos ou sessões diferentes, e conferir que cada uma mostra seu projeto e sua sessão num lugar fixo e visível, que o estado muda de forma clara ao focar e desfocar o terminal, e que uma pessoa que olha só uma aba diz sem hesitar em qual sessão digitaria.

**Acceptance Scenarios**:

1. **Given** a aba do terminal de uma sessão, **When** olho a página sem rolar, **Then** vejo o nome do projeto e o nome da sessão, num lugar fixo, perto do terminal.
2. **Given** a aba do terminal, **When** olho o título da aba do navegador, **Then** ele tem o nome do projeto e o da sessão, como na feature 005.
3. **Given** o terminal em foco e aceitando teclas, **When** olho a tela, **Then** ela diz "digitando" junto com o projeto e a sessão, e a área do terminal tem um destaque visível, que não depende só de cor.
4. **Given** o terminal sem foco, **When** olho a tela, **Then** ela diz que o teclado não está indo ao terminal e como colocá-lo em foco, e o destaque de digitação some.
5. **Given** o controle desligado, **When** olho a tela, **Then** ela diz que o terminal é só para ver, e esse estado é diferente do estado de terminal sem foco.
6. **Given** duas abas abertas para sessões diferentes, **When** passo de uma para a outra, **Then** cada uma mostra o seu projeto e a sua sessão, e digito só na que está em foco, sem que nada chegue à outra.
7. **Given** um nome de projeto ou de sessão muito longo, **When** olho a tela, **Then** a indicação continua legível e o nome completo continua disponível, inclusive a leitor de tela.
8. **Given** um leitor de tela, **When** o estado muda (digitando, sem foco, só para ver, sem conexão, sessão encerrada), **Then** a mudança é anunciada com o projeto e a sessão.

---

### User Story 4 - O que digito não é gravado (Priority: P1)

O que digito e colo, incluindo senhas digitadas dentro da sessão, não é gravado em disco, nem em log, nem no navegador, e não aparece em mensagem de erro. O servidor só o entrega à sessão.

**Why this priority**: Digitar num terminal inclui senhas, chaves e código. Gravar isso, mesmo por descuido num log, vazaria exatamente o que o projeto promete não vazar (princípio IV da constituição).

**Independent Test**: Digitar e colar um texto marcador conhecido (e um falso segredo) na sessão, com falhas provocadas no meio (sessão encerrada, servidor que perde a conexão), e depois procurar o marcador em todo arquivo gravado, em toda a saída e todo log do servidor, no armazenamento do navegador, no endereço da página e em toda mensagem mostrada na tela. Não achar em nenhum lugar, nem o token.

**Acceptance Scenarios**:

1. **Given** um texto marcador digitado e colado na sessão, **When** procuro o marcador em disco, **Then** ele não existe em nenhum arquivo gravado pelo servidor nem pela tela.
2. **Given** o mesmo texto, **When** procuro nos logs e na saída do terminal onde o servidor foi iniciado, **Then** ele não está lá. O servidor não registra as teclas nem o texto.
3. **Given** o mesmo texto, **When** olho o armazenamento do navegador, os cookies e o endereço da página, **Then** ele não está em nenhum.
4. **Given** um envio que falha (sessão encerrada, tmux fora do ar), **When** o servidor registra a falha e a tela avisa, **Then** o registro e o aviso dizem que falhou, sem repetir o que eu tentava enviar.
5. **Given** o token já aceito, **When** procuro o token em disco e em log depois de digitar bastante, **Then** ele não está lá.
6. **Given** a aba fechada, **When** abro outra para a mesma sessão, **Then** o que digitei antes não aparece em nenhum histórico da tela: só o terminal, como a sessão o mostra agora.

---

### User Story 5 - Colar e digitar qualquer texto sem surpresa (Priority: P2)

Posso colar texto, de uma linha ou de várias, e digitar qualquer caractere, incluindo os que um shell trataria como especiais. O texto chega à sessão exatamente como foi digitado ou colado, sem ser interpretado pelo servidor.

**Why this priority**: Colar um comando ou uma resposta longa é parte de usar um terminal. Importante, mas depois de digitar e de proteger.

**Independent Test**: Colar numa sessão com um shell um texto de várias linhas, e outro cheio de aspas, `$`, crases, `;`, `&`, `|`, barras, hífen no começo e palavras como `Enter` e `C-c`, e conferir que o que a sessão recebeu é idêntico ao colado, sem nada executado pelo servidor.

**Acceptance Scenarios**:

1. **Given** o terminal em foco, **When** colo um texto de várias linhas com o comando de colar do navegador, **Then** a sessão recebe o texto inteiro, na ordem, com as quebras de linha.
2. **Given** um texto com aspas simples e duplas, `$(...)`, crases, `;`, `&&`, `|`, `>` e barras invertidas, **When** o digito ou colo, **Then** a sessão o recebe exatamente assim, e o servidor não executa nem interpreta nada dele.
3. **Given** um texto que começa com hífen, ou que é igual a um nome de tecla ou de comando do tmux (como `Enter`, `C-c` ou `kill-session`), **When** o digito ou colo, **Then** a sessão o recebe como texto comum, sem apertar tecla nenhuma nem rodar comando do tmux.
4. **Given** um texto colado de 10.000 caracteres, **When** o colo, **Then** a sessão o recebe inteiro e na ordem, e a tela e o servidor seguem responsivos.
5. **Given** um texto colado maior do que o limite aceito, **When** o colo, **Then** a tela avisa que o texto é grande demais e nada dele é enviado: nem cortado, nem em partes.
6. **Given** a sessão com um programa que trata colagem de forma especial, **When** colo um texto, **Then** a sessão o recebe da mesma forma que receberia num terminal normal.
7. **Given** um texto copiado de uma página que carrega caracteres de controle invisíveis (como Esc), **When** o colo, **Then** a sessão recebe o texto sem esses caracteres, de modo que ele não aja como tecla nem como comando. Quebras de linha e tabulações ficam.

---

### User Story 6 - Entrar e sair do terminal sem ficar preso (Priority: P2)

Digitar só começa quando eu coloco o terminal em foco, e tenho um jeito claro, só pelo teclado, de tirar o foco dele e voltar a navegar pela página. Como Tab e Esc passam a ir para a sessão, preciso de outra saída, escrita na tela.

**Why this priority**: Sem isso, quem usa só o teclado ou um leitor de tela ficaria preso no terminal, e uma aba recém-aberta poderia receber teclas digitadas sem querer. Vem depois do núcleo.

**Independent Test**: Abrir a aba do terminal e conferir que digitar não envia nada até eu colocar o terminal em foco. Colocá-lo em foco só com o teclado, digitar, sair pelo atalho escrito na tela e navegar pelos outros controles da página, e conferir que o atalho de saída não chegou à sessão.

**Acceptance Scenarios**:

1. **Given** uma aba do terminal recém-aberta, **When** digito sem ter colocado o terminal em foco, **Then** nada chega à sessão.
2. **Given** a aba do terminal, **When** clico no terminal ou o alcanço pelo teclado e o ativo, **Then** ele entra em foco, a tela passa a "digitando" e a tela escreve como sair.
3. **Given** o terminal em foco, **When** uso o jeito de sair escrito na tela, **Then** o terminal perde o foco, o teclado volta a navegar pela página, e o que usei para sair não chega à sessão.
4. **Given** o terminal em foco, **When** clico fora dele, **Then** ele perde o foco e a tela deixa de dizer "digitando".
5. **Given** o terminal em foco, **When** aperto Tab ou Esc, **Then** eles vão à sessão e o foco não sai do terminal.
6. **Given** o campo do token na aba, **When** digito o token, **Then** ele não chega à sessão, e o que digito em qualquer campo da própria tela nunca chega à sessão.
7. **Given** a aba do navegador em segundo plano ou a janela sem foco, **When** a pessoa volta a ela, **Then** o terminal só recebe teclas depois que eu o colocar em foco de novo, e a tela deixa isso claro.

---

### User Story 7 - Sem sessão ou sem conexão, nada é digitado às cegas (Priority: P2)

Se a sessão acabar, sair do projeto ou a conexão cair, a tela para de enviar, diz o que aconteceu e não guarda o que digitei para enviar depois.

**Why this priority**: Teclas que chegam atrasadas, depois de eu já ter mudado de contexto, podem causar estrago. Importante, mas depende do núcleo.

**Independent Test**: Com o terminal em foco, encerrar a sessão, depois derrubar e religar o servidor, e depois reiniciá-lo com outro token. Digitar em cada situação e conferir que a tela avisa, que nada é enviado, e que nada digitado enquanto estava indisponível é entregue depois.

**Acceptance Scenarios**:

1. **Given** o terminal em foco, **When** a sessão termina, **Then** a tela mostra que ela foi encerrada, o último conteúdo continua legível, e o que digito depois não vai a lugar nenhum.
2. **Given** o terminal em foco, **When** a sessão passa a estar fora do projeto (mudou de pasta), **Then** a tela mostra que a sessão saiu do projeto e deixa de enviar teclas a ela.
3. **Given** o terminal em foco, **When** a conexão com o servidor cai, **Then** a tela mostra o aviso de conexão perdida e o terminal marcado como desatualizado, e o que digito enquanto isso não é enviado.
4. **Given** a conexão perdida e teclas digitadas durante a queda, **When** o servidor volta, **Then** a tela se reconecta, nenhuma das teclas digitadas durante a queda é enviada, e posso digitar de novo sem recarregar a página.
5. **Given** o servidor reiniciado com outro token, **When** a tela tenta se reconectar, **Then** ela pede o novo token, e nada é enviado antes de ele ser aceito.
6. **Given** um envio que falha, **When** a tela avisa, **Then** ela não tenta de novo sozinha, e o aviso não mostra o que eu tentava enviar.
7. **Given** a aba fechada ou a conexão perdida, **When** olho a sessão no tmux, **Then** ela continua rodando, como na feature 005.

---

### Edge Cases

- Sessão com várias janelas ou painéis: as teclas vão ao painel ativo da janela ativa, o mesmo que o terminal mostra com o cursor, como se eu estivesse conectado à sessão. Se eu mudar o painel ativo pelo tmux, as teclas passam a ir ao novo painel ativo.
- Duas abas abertas para a mesma sessão: as duas mostram o mesmo terminal, e as teclas vão para a sessão a partir da aba que está em foco. Não há bloqueio de uma aba pela outra.
- Duas abas abertas para sessões diferentes: nada digitado numa chega à sessão da outra.
- Tecla segurada ou colagem muito rápida: a tela e o servidor continuam responsivos, a ordem é mantida, e o Claude Code e o recebimento de eventos não são afetados.
- Atalhos do navegador e do sistema (com Cmd, Ctrl+W, Ctrl+Tab e semelhantes): continuam sendo do navegador e não vão à sessão. Cmd+C e Cmd+V seguem copiando e colando.
- Texto composto por teclas mortas, métodos de entrada ou emoji: a sessão recebe o caractere final, nunca os passos intermediários.
- Mouse (clique, rolagem, arrastar): continua sem chegar à sessão, em qualquer tela. O clique no terminal da aba só o coloca em foco.
- Senha digitada dentro da sessão: o terminal não a mostra se o programa não a mostrar, e a tela nunca a grava nem a repete.
- Tela do token ou outra mensagem sobre o terminal: o que digito nela nunca vai à sessão.
- Pedido de teclas para uma sessão que o servidor não listou: recusado como qualquer outro pedido inválido.
- Resposta do servidor incompleta ou inválida ao enviar: a tela trata como falha e não finge que a tecla chegou.
- O servidor ou o tmux falham ao enviar: o Claude Code segue funcionando, e a tela avisa.
- Pessoa com preferência por menos movimento: nada na tela se move, e a mudança de estado não depende de animação.
- Leitor de tela: o terminal não é lido a cada tecla ou mudança. O projeto, a sessão e o estado (digitando, sem foco, só para ver, sem conexão, encerrada) e o jeito de sair são anunciados.
- Teclado fora do padrão (outro idioma): o caractere enviado é o que a tecla produz, não o código físico dela.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Com a visualização e o controle ligados e o token aceito, na aba do terminal o que eu digito com o terminal em foco DEVE ir direto à sessão, como num terminal normal. A tela NÃO DEVE ter caixa, campo, botão ou menu separado para escrever ou enviar comandos.
- **FR-002**: A sessão DEVE receber, com o mesmo efeito de um terminal normal: letras, números, símbolos, acentos, espaço, Enter, Backspace, Delete, Tab, Shift+Tab, Esc, as quatro setas, Home, End, Page Up, Page Down, F1 a F12, Ctrl+letra (Ctrl+C DEVE ser sempre a interrupção, nunca "copiar") e Alt+tecla.
- **FR-003**: As teclas DEVEM chegar na ordem digitada, inclusive tecla segurada. Texto composto (teclas mortas, métodos de entrada, emoji) DEVE chegar como o caractere final.
- **FR-004**: O que eu digito DEVE aparecer no terminal em até 1 segundo, pela mesma atualização ao vivo da feature 005.
- **FR-005**: O comando de colar do navegador DEVE enviar à sessão o texto colado, inteiro e na ordem, com as quebras de linha, até pelo menos 10.000 caracteres. Se o texto passar do limite aceito, a tela DEVE avisar e NÃO DEVE enviar nada dele, nem cortado nem em partes.
- **FR-006**: O texto e as teclas DEVEM chegar à sessão exatamente como foram digitados ou colados, exceto os caracteres de controle invisíveis (como Esc), que a colagem descarta (história 5, cenário 7). Aspas, `$`, crases, `;`, `&`, `|`, `>`, barras, hífen no começo, quebras de linha e textos iguais a nomes de teclas ou de comandos do tmux (como `Enter`, `C-c`, `kill-session`) DEVEM chegar como texto comum. Nenhum comando DEVE passar por shell: o tmux DEVE ser chamado com lista de argumentos, e o que vem da tela NUNCA DEVE ser montado numa linha de comando.
- **FR-007**: Só a aba do terminal DEVE aceitar digitação. O painel da pasta DEVE continuar só para ver: nada que eu digite, cole, role ou clique nele chega à sessão, e o servidor DEVE recusar teclas vindas da conexão dele. Com o controle ligado, o painel DEVE orientar a abrir a aba do terminal para digitar.
- **FR-008**: O mouse (clique, rolagem, arrastar) NÃO DEVE chegar à sessão em nenhuma tela. O clique no terminal da aba DEVE só colocá-lo em foco.
- **FR-009**: O controle DEVE ser uma opção do servidor, separada da que liga a visualização, ligada só ao iniciar e desligada por padrão. Ligar o controle NÃO DEVE ligar a visualização, e ligar a visualização NÃO DEVE ligar o controle. Digitar só DEVE funcionar com as duas ligadas. Se o controle for ligado sem a visualização, o servidor DEVE avisar no terminal onde foi iniciado que ele não tem efeito, e nenhum terminal DEVE ser mostrado nem aceitar teclas. O nome e a forma da opção ficam para o planejamento.
- **FR-010**: Com o controle desligado, o servidor DEVE recusar todo pedido de enviar teclas ou texto, mesmo com o token certo, e a tela DEVE dizer que o terminal é só para ver e como ligar o controle ao iniciar o servidor. A tela só DEVE saber se o controle está ligado depois de o token ser aceito.
- **FR-011**: O controle DEVE usar o mesmo token da visualização: sem segundo token, senha ou confirmação. Todo pedido de enviar teclas ou texto DEVE levar o token, e o servidor DEVE recusar o pedido sem token ou com token errado, sem efeito na sessão e sem revelar nada do terminal.
- **FR-012**: O servidor DEVE conferir a origem de todo pedido de enviar teclas e recusar o que não vier da própria tela, em especial o vindo de outro site, mesmo com o token certo. O servidor DEVE continuar aceitando conexões apenas da própria máquina.
- **FR-013**: O servidor SÓ DEVE enviar teclas à sessão que ele mesmo listou como do projeto, e só à da aba que as enviou. Qualquer outro alvo (nome inventado, sessão de outro projeto ou sem projeto, sessão que saiu do projeto) DEVE ser recusado.
- **FR-014**: Ao iniciar com o controle ligado, o terminal onde o servidor foi iniciado DEVE mostrar, além do token, um aviso claro de que o controle está ligado e de que quem tiver o token pode digitar nas sessões.
- **FR-015**: A aba do terminal DEVE mostrar, num lugar fixo e visível sem rolar, o nome do projeto e o da sessão em que estou digitando. O título da aba DEVE continuar com os dois (feature 005). Nomes longos DEVEM continuar legíveis, com o nome completo disponível a leitor de tela.
- **FR-016**: A tela DEVE mostrar, em texto e não só em cor, o estado do teclado: "digitando" (terminal em foco e teclas indo à sessão), "sem foco" (teclas não vão ao terminal) e "só para ver" (controle desligado), além de "sem conexão", "sessão encerrada", "sessão fora do projeto" e "aguardando a conexão" (antes de o terminal estar pronto). Os estados DEVEM ser diferentes entre si, e a área do terminal DEVE ter um destaque visível só quando estou digitando.
- **FR-017**: O terminal NÃO DEVE receber teclas enquanto eu não o colocar em foco, por clique ou pelo teclado. Uma aba recém-aberta, ou uma aba que voltou ao primeiro plano, NÃO DEVE enviar nada até eu colocar o terminal em foco.
- **FR-018**: A tela DEVE oferecer um jeito, só pelo teclado, de tirar o foco do terminal e voltar a navegar pela página, escrito na própria tela. O jeito escolhido NÃO DEVE ser enviado à sessão. Tab e Esc DEVEM ir à sessão. Clicar fora do terminal DEVE tirar o foco. O teclado NUNCA DEVE ficar preso no terminal.
- **FR-019**: O que eu digito em qualquer campo da própria tela (como o do token) NUNCA DEVE ir à sessão.
- **FR-020**: Se a sessão terminar, sair do projeto, a conexão cair ou o token deixar de valer, a tela DEVE parar de enviar teclas, mostrar o estado e NÃO DEVE guardar as teclas digitadas nesse tempo para enviar depois. Ao voltar a conexão, a tela DEVE se reconectar sozinha e permitir digitar de novo sem recarregar a página, sem enviar nada digitado durante a queda. Se o token deixou de valer, DEVE pedir o novo.
- **FR-021**: Digitar NÃO DEVE mudar o tamanho da sessão, nem a janela ou o painel ativos. As teclas DEVEM ir ao painel ativo da janela ativa, o mesmo em que o terminal mostra o cursor.
- **FR-022**: Fechar a aba, perder a conexão ou o servidor falhar NÃO DEVE encerrar a sessão do tmux nem o programa que roda nela.
- **FR-023**: O que eu digito e colo NUNCA DEVE ser gravado em disco, em log (do servidor, do terminal onde ele foi iniciado ou do navegador), no armazenamento do navegador, nos cookies, no endereço da página, em mensagem de erro ou aviso, nem em qualquer outro lugar. O token também não. O servidor NÃO DEVE guardar o que recebe além do necessário para entregá-lo à sessão naquele momento.
- **FR-024**: Se o envio falhar (sessão que sumiu, tmux com erro, resposta inválida), a tela DEVE avisar com clareza, sem repetir o que eu tentava enviar, e NÃO DEVE tentar de novo sozinha nem fingir que a tecla chegou. O registro da falha NÃO DEVE conter o texto nem as teclas.
- **FR-025**: Uma falha do controle, do tmux ou da conexão NUNCA DEVE atrapalhar nem atrasar o Claude Code nem o recebimento de eventos pelo servidor. O estado das pastas DEVE continuar atualizando em até 2 segundos com terminais abertos e digitação em andamento. Tecla segurada ou colagem grande NÃO DEVEM travar a tela nem o servidor.
- **FR-026**: Para leitor de tela, a tela DEVE anunciar o projeto, a sessão, o estado (FR-016) e como sair do terminal, e anunciar cada mudança de estado. O terminal NÃO DEVE ser lido a cada tecla ou mudança. Os estados NÃO DEVEM depender de animação nem só de cor.
- **FR-027**: Todos os textos da tela desta feature DEVEM estar em português.
- **FR-028**: A tela DEVE continuar sem buscar nada fora do computador e a aparecer completa sem internet.
- **FR-029**: Esta feature substitui, só para a aba do terminal com a visualização e o controle ligados e o token aceito, as regras da feature 005 que proíbem enviar algo à sessão: a história 4, o FR-010 (sem opção de controle), o FR-018, o FR-019, o FR-020 (a indicação de só leitura, que passa a ser o estado do FR-016), o FR-035 (a proibição de enviar) e o SC-004. Continuam valendo, sem mudança: o painel da pasta só para ver, o mouse nunca ir à sessão, e as regras de token, origem, sessões listadas, conteúdo fora de disco e de log, e servidor só local.

### Key Entities *(include if feature involves data)*

- **Controle**: a opção de digitar nos terminais, desligada por padrão e ligada só ao iniciar o servidor. Separada da visualização e só vale com ela ligada.
- **Token**: o mesmo segredo da visualização, gerado a cada partida. Vale também para digitar, e não há outro.
- **Aba do terminal**: a aba de tela cheia de uma sessão. É o único lugar em que posso digitar.
- **Destino**: o par projeto e sessão que receberá o que digito. Fica sempre à vista e fixo para a aba.
- **Estado do teclado**: digitando, sem foco, só para ver, sem conexão, sessão encerrada ou sessão fora do projeto. Diz se o teclado está indo à sessão.
- **Entrada**: as teclas e o texto que digito ou colo. Vão à sessão e nunca são guardados.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Em 100% dos casos de teste com um shell e um programa de tela cheia, cada tecla do FR-002 (em especial Enter, Esc, as quatro setas, Tab e Ctrl+C) tem na sessão o mesmo efeito que teria num terminal normal.
- **SC-002**: Em 100% dos casos de teste, o que digito aparece no terminal em até 1 segundo.
- **SC-003**: Com o controle desligado, 100% dos pedidos de enviar teclas ou texto são recusados e nenhuma sessão muda, mesmo com o token certo.
- **SC-004**: Em 100% dos casos de teste, são recusados e deixam a sessão intacta: o pedido sem token, o com token errado, o vindo de outro site (mesmo com o token certo), o vindo de outra máquina da rede, o que aponta a uma sessão que o servidor não listou e o vindo do painel da pasta.
- **SC-005**: Em 100% dos casos de teste de digitar, colar, apertar teclas, clicar e rolar sobre o painel da pasta, nada chega à sessão. Em 100% dos casos de clicar e rolar sobre o terminal da aba, nenhum clique nem rolagem chega à sessão.
- **SC-006**: Em 100% dos casos de teste de estado (digitando, sem foco, só para ver, sem conexão, sessão encerrada, sessão fora do projeto), a tela mostra um texto diferente para cada estado e sempre o projeto e a sessão, e uma pessoa que olha só uma de duas abas abertas diz em até 5 segundos em qual projeto e sessão digitaria.
- **SC-007**: Depois de digitar e colar um texto marcador conhecido, com falhas provocadas no meio, esse texto não existe em nenhum arquivo gravado, em nenhum log, no armazenamento do navegador, nos cookies, no endereço da página nem em nenhuma mensagem da tela, e o token também não, em 100% dos casos de teste.
- **SC-008**: Em 100% dos casos de teste com texto cheio de caracteres especiais e nomes de teclas, o que a sessão recebe é idêntico ao que foi digitado ou colado (na colagem, depois de descartados os caracteres de controle invisíveis), e nenhum comando é executado pelo servidor.
- **SC-009**: Em 100% dos casos de teste de sessão encerrada, conexão perdida e token trocado, nenhuma tecla digitada nesse tempo chega à sessão, nem depois de a conexão voltar.
- **SC-010**: Em 100% dos casos de teste, uma aba recém-aberta ou voltada ao primeiro plano não envia nada até o terminal ser colocado em foco, e é possível sair do terminal só pelo teclado, sem o atalho de saída chegar à sessão.
- **SC-011**: Um texto colado de 10.000 caracteres chega inteiro e na ordem em 100% dos casos de teste, e um acima do limite não envia nada em 100% deles.
- **SC-012**: Com terminais abertos e digitação em andamento, uma mudança de estado de projeto continua aparecendo nas pastas e na contagem do topo em até 2 segundos, e o tamanho, a janela e o painel ativos da sessão ficam iguais depois de digitar.

## Assumptions

- "A aba do terminal" é a aba de tela cheia da feature 005, que já é aberta ao clicar no terminal da pasta. O painel da pasta continua só para ver, e o que existe nele nesta feature é só a orientação de abrir a aba para digitar.
- O controle é uma opção do servidor, desligada por padrão e ligada só ao iniciar, separada da visualização (princípio II da constituição). O nome e a forma exata da opção ficam para o planejamento.
- Controle ligado sem visualização não é erro que impeça o servidor de iniciar: ele só avisa que não tem efeito. Mostrar e digitar exigem as duas opções.
- O token é o mesmo da visualização (FR-012 e FR-013 da feature 005 e as regras do projeto). Quem tem o token e as duas opções ligadas pode digitar nas sessões. Esse risco é inerente à feature, e por isso o aviso do FR-014.
- Digitar só começa depois de eu colocar o terminal em foco (FR-017). É uma escolha por segurança: abrir a aba por engano não envia nada. A aba pode, no entanto, sugerir o foco.
- O jeito de tirar o foco do terminal (FR-018) fica para o planejamento. Precisa funcionar só pelo teclado, não colidir com teclas que a sessão usa e vir escrito na tela. Tab e Esc não podem ser esse jeito, porque vão à sessão.
- Só teclado e colagem chegam à sessão. Mouse (clique, rolagem, arrastar) fica fora desta feature e continua sem chegar à sessão. Copiar o texto do terminal com o mouse não faz parte desta feature.
- Cmd (no Mac) e os atalhos reservados do navegador e do sistema continuam sendo deles e não vão à sessão. Ctrl+C é sempre interrupção. Copiar usa o comando de copiar do navegador.
- O limite de colagem do FR-005 é de pelo menos 10.000 caracteres, e o valor exato fica para o planejamento. Texto acima do limite é recusado inteiro, nunca cortado.
- Na colagem, os caracteres de controle invisíveis (como Esc) são descartados, para que um texto copiado de uma página não aja como tecla. Quebras de linha e tabulações ficam. Isso vale só para colar: o que digito chega como digitei.
- As teclas vão ao painel ativo da janela ativa da sessão, o mesmo que a feature 005 mostra, e não a um painel escolhido pela tela. Escolher outros painéis ou janelas pela tela fica para outra feature.
- O tempo de 1 segundo do FR-004 herda a atualização ao vivo da feature 005. Deixar a digitação mais imediata que isso fica para o planejamento, sem mudar esta spec.
- Esta feature relaxa, só para a aba do terminal e só com o controle ligado, a regra de somente leitura da feature 005 (ver o FR-029 desta spec). O planejamento precisa atualizar as regras do projeto em `CLAUDE.md` (que hoje dizem que a visualização é somente leitura) e as specs 004 e 005 para não se contradizerem.
- Um único usuário usa a tela, no mesmo computador do servidor, sem login além do token. O navegador é um navegador atual e comum.
- O estado das pastas (trabalhando, esperando você, parado, sem sinal) continua sendo calculado como nas features anteriores. Esta feature não muda o cálculo.
- Esta feature depende do servidor e do estado da feature 001, da tela de pastas da 004, e do terminal ao vivo e da aba de tela cheia da 005 (`specs/001-agent-state-tracking`, `specs/004-tela-pastas`, `specs/005-terminal-ao-vivo`), e do tmux instalado no computador.
