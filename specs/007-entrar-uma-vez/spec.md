# Feature Specification: Entrar uma vez com o token

**Feature Branch**: a definir (spec em `specs/007-entrar-uma-vez`)

**Created**: 2026-12-27

**Status**: Draft

**Input**: User description: "Entrar uma vez com o token, como o Authorize do Swagger. Hoje a tela pede o token a cada recarga e em cada aba nova, porque o token só vive numa variável da página. Quero colar o token mostrado no terminal do servidor uma vez, numa tela de entrar, e não ser mais perguntado por 8 horas, em todas as abas e recargas. Decisões já tomadas pelo usuário: (1) o acesso fica num cookie de sessão HttpOnly e SameSite=Strict, que o JavaScript da página não lê; o token em si não fica guardado no navegador; (2) a sessão vale 8 horas a partir da entrada; (3) reiniciar o servidor gera um token novo e encerra todas as sessões, e nada vai para o disco; (4) há um botão Sair que encerra a sessão. O servidor continua mostrando o token (e o link) na tela do terminal quando liga. Continua valendo: ver e controlar desligados por padrão, só 127.0.0.1, conferência de Host e Origin, todo pedido de terminal (ver ou controlar) leva uma credencial e é recusado sem ela, token e sessão nunca em log nem em disco. Isso substitui a regra do CLAUDE.md que diz que o token vive na página só numa variável (nunca em armazenamento, cookie ou endereço) e os pontos da 005 e da 006 que pedem o token a cada recarga."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Entrar uma vez e não ser perguntado de novo (Priority: P1)

Ligo o servidor com a visualização, pego o token (ou o link) que ele mostra no terminal e entro uma vez: pelo link ou colando o
token numa tela de entrar. Daí em diante, por 8 horas, recarregar a página, abrir outra pasta, abrir o terminal em tela cheia ou
abrir o endereço numa aba nova não pede o token de novo.

**Why this priority**: é o motivo da feature. Hoje o token é pedido a cada recarga e em cada aba aberta pelo endereço, e isso torna
o uso diário cansativo.

**Independent Test**: com a visualização ligada, entrar uma vez com o token e, em seguida, recarregar a página, abrir outra pasta,
abrir a tela cheia e abrir o endereço numa aba nova, contando quantas vezes o token é pedido (o esperado é nenhuma).

**Acceptance Scenarios**:

1. **Given** o servidor ligado com a visualização e sem acesso aberto neste navegador, **When** clico numa pasta, **Then** a tela mostra
   a tela de entrar, com um campo para o token e a explicação de onde encontrá-lo, e nenhum terminal aparece antes de eu entrar.
2. **Given** a tela de entrar, **When** colo o token certo e confirmo, **Then** o acesso é aberto, o terminal da pasta aparece, e a tela
   mostra até que horas o acesso vale.
3. **Given** o link com o token que o servidor mostrou, **When** o abro no navegador, **Then** o acesso é aberto sem eu digitar nada, e o
   token sai da barra de endereço assim que a página o lê.
4. **Given** o acesso aberto, **When** recarrego a página, abro outra pasta, abro um terminal em tela cheia ou abro o endereço da tela
   numa aba ou janela nova do mesmo navegador, **Then** nada pede o token.
5. **Given** o acesso aberto, **When** fecho o navegador e o abro de novo antes de 8 horas, **Then** o acesso continua valendo.
6. **Given** a tela de entrar, **When** colo um token errado, **Then** a tela diz que o token não confere, nada do terminal aparece, e
   posso tentar de novo.
7. **Given** a tela de entrar, **When** colo o token com espaços ou quebra de linha antes ou depois, **Then** ele é aceito como se eu
   tivesse colado só o token.

---

### User Story 2 - O acesso guardado continua seguro (Priority: P1)

Guardar o acesso não pode abrir uma porta nova: outro site, outra máquina ou um script da página não podem usar nem ler o acesso, e
nem o token nem o acesso vão para disco ou log.

**Why this priority**: o acesso dá direito a ver os terminais e, com o controle ligado, a digitar neles. Guardar o acesso por 8 horas
só é aceitável se ele continuar tão protegido quanto o token é hoje (princípios II, III e IV da constituição).

**Independent Test**: com o acesso aberto, tentar pedir um terminal a partir de outro site, de outra máquina, sem o acesso, com um
acesso inventado e com um acesso vencido; procurar o token e o acesso nos arquivos, nos logs, no armazenamento do navegador legível
pela página e no endereço.

**Acceptance Scenarios**:

1. **Given** um pedido de terminal (ver ou controlar) sem acesso aberto, com acesso inventado ou com acesso vencido, **When** ele chega
   ao servidor, **Then** é recusado e a resposta não revela nada do terminal.
2. **Given** o acesso aberto neste navegador, **When** uma página de outro site aberta no mesmo navegador tenta pedir um terminal, **Then**
   o pedido é recusado, mesmo que o navegador mande o acesso junto.
3. **Given** o acesso aberto, **When** um script da própria página tenta ler o acesso guardado, **Then** não consegue.
4. **Given** o acesso aberto e usado (ver e digitar), **When** procuro o token e o acesso em arquivos gravados, logs do servidor, logs do
   navegador, armazenamento do navegador legível pela página e endereço da página, **Then** não encontro nenhum dos dois.
5. **Given** o servidor ouvindo só na própria máquina, **When** outra máquina da rede tenta entrar ou pedir um terminal, **Then** é recusada.
6. **Given** muitas tentativas seguidas com token errado, **When** o limite de tentativas é passado, **Then** as próximas tentativas são
   recusadas por um tempo, mesmo com o token certo, e a tela diz para esperar.

---

### User Story 3 - Sair (Priority: P2)

Quando quero encerrar o acesso antes das 8 horas (por exemplo, ao deixar a máquina), clico em Sair. O acesso deste navegador acaba
na hora, em todas as abas.

**Why this priority**: com o acesso guardado por 8 horas, preciso de um jeito simples de fechá-lo antes. Não impede o uso principal,
por isso vem depois de entrar.

**Independent Test**: com o acesso aberto e terminais abertos em duas abas, clicar em Sair e conferir que os terminais param, que a
tela volta a pedir o token e que um pedido com o acesso antigo é recusado.

**Acceptance Scenarios**:

1. **Given** o acesso aberto, **When** olho a tela das pastas ou a aba de tela cheia, **Then** vejo um botão Sair e até que horas o acesso vale.
2. **Given** o acesso aberto e terminais abertos em várias abas, **When** clico em Sair numa delas, **Then** o acesso deste navegador acaba,
   os terminais abertos em todas as abas param de mostrar conteúdo e de aceitar teclas em até 5 segundos, e cada aba passa a pedir o token.
3. **Given** que cliquei em Sair, **When** um pedido chega com o acesso antigo, **Then** é recusado.
4. **Given** o acesso aberto em dois navegadores diferentes, **When** clico em Sair num deles, **Then** só o acesso daquele navegador acaba.

---

### User Story 4 - Acesso vencido ou servidor reiniciado, sem surpresa (Priority: P2)

Depois de 8 horas, ou quando reinicio o servidor (que gera um token novo), o acesso deixa de valer. A tela diz isso com clareza e
pede o token de novo, em vez de mostrar erro ou um terminal parado sem explicação.

**Why this priority**: é o fim natural do acesso guardado. Sem isso, a tela pareceria quebrada depois de 8 horas ou de reiniciar.

**Independent Test**: abrir o acesso, fazer o tempo passar das 8 horas (ou reiniciar o servidor) com um terminal aberto e conferir o aviso,
que o terminal parou e que nada do que for digitado chega à sessão.

**Acceptance Scenarios**:

1. **Given** um terminal aberto, **When** o acesso completa 8 horas, **Then** em até 5 segundos o terminal para de mostrar conteúdo e de
   aceitar teclas, e a tela diz que o acesso venceu e pede o token.
2. **Given** o acesso aberto, **When** reinicio o servidor, **Then** o acesso antigo não vale mais, e a tela, ao se reconectar, diz que o
   servidor foi reiniciado e pede o token novo, sem mostrar terminal antes disso.
3. **Given** o acesso vencido ou encerrado, **When** digito no terminal da aba, **Then** nada chega à sessão, nem depois que eu entrar de novo.
4. **Given** o acesso vencido, **When** entro de novo com o token certo, **Then** os terminais voltam sem eu recarregar a página, e o novo
   acesso vale 8 horas a partir dessa entrada.

---

### Edge Cases

- A visualização desligada: não há tela de entrar nem botão Sair. A tela diz, como hoje, que a visualização está desligada e como ligá-la.
- O controle desligado: o acesso só dá direito a ver. O controle ligado: o mesmo acesso dá direito a ver e a digitar, sem segundo token.
- Entrar pelo endereço `127.0.0.1` e depois abrir por `localhost` (ou o contrário): o navegador trata os dois como lugares diferentes, então
  o outro endereço pede o token. O link que o servidor mostra usa sempre o mesmo endereço.
- Duas abas com a tela de entrar: entrar numa delas vale para a outra, que passa a mostrar os terminais ao tentar de novo ou ao recarregar,
  sem pedir o token.
- O link com um token antigo (de antes de reiniciar): é tratado como token errado. A tela diz que o token não confere e pede o atual.
- O link com um token, aberto com um acesso já aberto: o token é conferido. Se for o atual, um acesso novo é aberto, e o anterior deste
  navegador deixa de valer. Se não for, o acesso atual continua, e a tela diz que o token do link não confere.
- O relógio da máquina muda (fuso, horário de verão, ajuste manual) ou a máquina dorme: o acesso nunca dura mais de 8 horas. Atrasar o
  relógio ou pôr a máquina para dormir não estende o prazo. Adiantar o relógio pode encerrar o acesso antes, o que é o lado seguro.
- Um terminal aberto bem quando o acesso vence: a conexão é encerrada, nada que estava sendo digitado é reenviado depois, e o estado
  da aba explica o motivo.
- Muitas abas e navegadores abertos: cada navegador tem o seu acesso. O número de acessos abertos ao mesmo tempo tem um limite que
  nenhum uso normal alcança. Passar dele recusa novas entradas com uma mensagem clara, até que algum acesso acabe.
- A tela de pastas e os estados dos agentes (que não mostram terminal) continuam sem pedir token, como hoje.
- A tela de entrar recebe só o token: o que se digita nela nunca vai a uma sessão do tmux (FR-019 da feature 006).

## Requirements *(mandatory)*

### Functional Requirements

**Entrar**

- **FR-001**: Com a visualização ligada, ao abrir um terminal sem acesso aberto neste navegador, a tela DEVE mostrar a tela de entrar,
  com um campo para o token, um botão de entrar e a explicação de que o token aparece no terminal onde o servidor foi iniciado. Nenhum
  terminal DEVE aparecer antes de o acesso ser aberto.
- **FR-002**: Ao receber o token certo, pela tela de entrar ou pelo link mostrado pelo servidor, o servidor DEVE abrir um acesso para este
  navegador. O acesso DEVE valer para todas as abas e janelas do mesmo navegador no mesmo endereço, inclusive depois de recarregar
  a página e de fechar e reabrir o navegador, até vencer, até eu sair ou até o servidor reiniciar.
- **FR-003**: Com o acesso aberto, NENHUMA página DEVE pedir o token: a tela das pastas, o terminal da pasta, a aba de tela cheia (aberta por
  clique ou pelo endereço) e a reconexão depois de uma queda.
- **FR-004**: Ao abrir a tela pelo link com o token, a página DEVE tirar o token da barra de endereço assim que o lê, entrar com ele e
  NÃO DEVE guardá-lo em lugar nenhum além do necessário para entrar.
- **FR-005**: Com o token errado, a tela DEVE dizer que ele não confere, NÃO DEVE mostrar nada do terminal e DEVE permitir tentar de novo.
  Espaços e quebras de linha antes e depois do token colado DEVEM ser ignorados.
- **FR-006**: O servidor DEVE limitar as tentativas com token errado: passado o limite, DEVE recusar novas tentativas por um tempo, mesmo
  com o token certo, e a tela DEVE dizer para esperar e por quanto tempo.
- **FR-007**: O servidor DEVE limitar o número de acessos abertos ao mesmo tempo a um valor que o uso normal não alcança. Passado o limite,
  DEVE recusar novas entradas com uma mensagem clara, sem encerrar os acessos que já existem.

**Prazo e fim do acesso**

- **FR-008**: O acesso DEVE valer 8 horas a partir da entrada e NUNCA mais que isso: nem usar a tela, nem atrasar o relógio da máquina, nem
  a máquina dormir DEVEM estender o prazo. Adiantar o relógio PODE encerrar o acesso antes.
- **FR-009**: Com o acesso aberto, a tela das pastas e a aba de tela cheia DEVEM mostrar até que horas o acesso vale e um botão Sair.
- **FR-010**: Ao clicar em Sair, o acesso deste navegador DEVE acabar na hora, para todas as abas. Os terminais abertos com ele DEVEM parar
  de mostrar conteúdo e de aceitar teclas em até 5 segundos, e cada aba DEVE passar a pedir o token. O acesso de outros navegadores NÃO DEVE
  ser afetado.
- **FR-011**: Quando o acesso vencer, os terminais abertos com ele DEVEM parar de mostrar conteúdo e de aceitar teclas em até 5 segundos, e a
  tela DEVE dizer que o acesso venceu e pedir o token, sem precisar recarregar.
- **FR-012**: Reiniciar o servidor DEVE gerar um token novo e encerrar todos os acessos. Ao se reconectar, a tela DEVE dizer que o servidor
  foi reiniciado e pedir o token novo, sem mostrar terminal antes disso.
- **FR-013**: Ao entrar de novo depois de um acesso vencido, encerrado ou perdido no reinício, os terminais DEVEM voltar sem recarregar a página,
  e o novo acesso DEVE valer 8 horas a partir dessa entrada. Nada digitado enquanto não havia acesso DEVE chegar à sessão, nem depois.

**Segurança**

- **FR-014**: Todo pedido de terminal (listar sessões, ver ou digitar) DEVE levar um acesso válido, e o servidor DEVE recusar o pedido sem
  acesso, com acesso inventado, vencido ou encerrado, sem revelar nada do terminal. O token do servidor DEVE ser o único jeito de abrir
  um acesso.
- **FR-015**: O acesso guardado no navegador NÃO DEVE ser legível por scripts da página, NÃO DEVE ser enviado pelo navegador em pedidos que
  partam de outro site e NÃO DEVE aparecer no endereço da página.
- **FR-016**: O token do servidor NÃO DEVE ser guardado no navegador (armazenamento, cookie ou endereço). O navegador guarda só o acesso,
  que é diferente do token e não permite descobri-lo.
- **FR-017**: O acesso DEVE ser imprevisível, e o servidor DEVE guardá-lo só na memória. Nem o token nem o acesso DEVEM ser gravados em
  disco ou em log (do servidor, do terminal onde ele foi iniciado ou do navegador), nem aparecer em mensagens de erro ou avisos. A única
  exceção continua sendo o token e o link na tela do terminal onde o servidor foi iniciado.
- **FR-018**: O servidor DEVE continuar conferindo Host e Origin de todo pedido de terminal, de entrar e de sair, e recusar o que não vier
  da própria tela, mesmo com acesso válido. O servidor DEVE continuar aceitando conexões apenas da própria máquina.
- **FR-019**: Entrar e sair NÃO DEVEM poder ser disparados por outro site (por exemplo, um formulário de outro site que faça o navegador
  entrar com um token conhecido ou sair).

**O que continua igual**

- **FR-020**: Ver e controlar DEVEM continuar opções separadas e desligadas por padrão. O acesso dá direito só ao que está ligado: com o
  controle desligado, o servidor DEVE recusar pedidos de digitar mesmo com acesso válido. Com o controle ligado, o mesmo acesso DEVE valer
  para digitar, sem segundo token ou confirmação.
- **FR-021**: Com a visualização desligada, NÃO DEVE haver tela de entrar nem botão Sair, e o servidor DEVE recusar entrar e todo pedido de
  terminal. A tela DEVE dizer, como hoje, que a visualização está desligada e como ligá-la.
- **FR-022**: Ao ligar com a visualização, o servidor DEVE continuar mostrando no terminal o token e o link para entrar, e, com o controle
  ligado, o aviso de que quem tiver o token pode digitar nas sessões, acrescentando que o acesso de quem entrar vale 8 horas.
- **FR-023**: A tela das pastas e o estado dos agentes DEVEM continuar sem pedir token nem acesso.
- **FR-024**: Esta feature substitui, na feature 005: os cenários 7 e 8 (só quanto a pedir o token ao recarregar ou abrir o endereço; tirar o
  token do endereço continua) da história 2, os cenários 6, 10 e 11 da história 3, o cenário 5 da história 7, o FR-008 (o token não
  precisa mais ir à aba nova no endereço), o FR-013 e o FR-014 (o token passa a abrir um acesso, que é o que todo pedido leva) e o FR-015
  (o token continua fora do navegador, mas o acesso fica guardado por até 8 horas). Na feature 006, substitui no FR-011 e no FR-020 "o token"
  por "o acesso aberto com o token". Substitui também a regra do `CLAUDE.md` que diz que o token vive na página só numa variável. O resto
  dessas features continua valendo.

### Key Entities

- **Token do servidor**: segredo imprevisível gerado a cada vez que o servidor liga com a visualização, mostrado só no terminal onde ele
  foi iniciado. Serve só para abrir acessos. Deixa de valer quando o servidor reinicia.
- **Acesso**: o direito de um navegador usar os terminais, aberto com o token. Tem um identificador imprevisível, o momento em que foi aberto
  e o prazo (8 horas depois). Vive só na memória do servidor e, no navegador, num lugar que os scripts da página não leem. Acaba ao vencer,
  ao sair ou ao reiniciar o servidor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Depois de entrar uma vez, em 100% dos casos de teste o token não é pedido de novo, por 8 horas, ao recarregar a página, abrir
  outra pasta, abrir a tela cheia por clique ou pelo endereço, abrir uma aba ou janela nova, fechar e reabrir o navegador ou reconectar
  depois de uma queda.
- **SC-002**: Entrar leva um passo: abrir o link do servidor, ou colar o token e confirmar. O terminal da pasta aparece em até 3 segundos
  depois disso.
- **SC-003**: Em 100% dos casos de teste, são recusados e não revelam nada do terminal: o pedido sem acesso, com acesso inventado, vencido,
  encerrado por Sair ou de antes de reiniciar o servidor, o vindo de outro site (mesmo com acesso válido), o vindo de outra máquina, e o
  pedido de digitar com o controle desligado.
- **SC-004**: Em 100% dos casos de teste, depois de sair, de o acesso vencer ou de o servidor reiniciar, os terminais abertos param de
  mostrar conteúdo e de aceitar teclas em até 5 segundos, e a tela diz o motivo e pede o token.
- **SC-005**: Depois de usar a tela (entrar, ver, digitar e sair) com um token e um texto marcadores conhecidos, nem o token, nem o acesso,
  nem o texto existem em arquivo gravado, em log, em armazenamento do navegador legível pela página ou no endereço, em 100% dos casos de teste.
- **SC-006**: Em 100% dos casos de teste, um script da página não consegue ler o acesso guardado, e uma página de outro site não consegue
  entrar, sair nem usar o acesso.
- **SC-007**: Passado o limite de tentativas com token errado, 100% das tentativas seguintes são recusadas até o tempo de espera acabar.

## Assumptions

- As decisões de forma vieram do usuário: o acesso fica num cookie de sessão que os scripts da página não leem e que o navegador não manda
  em pedidos vindos de outro site (HttpOnly e SameSite=Strict); vale 8 horas; reiniciar o servidor encerra tudo, sem nada em disco; há um
  botão Sair. A spec descreve o comportamento, e o planejamento detalha a forma.
- "Até 8 horas" vale também com o navegador fechado e reaberto, porque o pedido é não ser perguntado de novo por 8 horas. Quem quiser encerrar
  antes usa Sair.
- O acesso é por navegador e por endereço. Abrir por `localhost` depois de entrar por `127.0.0.1` pede o token, porque o navegador separa os dois.
- Usar a tela não estende o prazo: o acesso vence 8 horas depois da entrada, mesmo em uso. Assim, um navegador esquecido aberto não fica com
  acesso para sempre.
- Os números do limite de tentativas erradas e do limite de acessos abertos ficam para o planejamento, com a condição de que o uso normal
  (uma pessoa, alguns navegadores) nunca os alcance.
- A constituição exige que todo pedido de terminal leve um token. O acesso é um segredo imprevisível aberto com o token do servidor e é o que
  cada pedido passa a levar. O planejamento deve conferir se o texto do princípio II precisa de um ajuste de redação (PATCH) para deixar isso
  explícito.
- Com o controle ligado, quem usar este navegador nessas 8 horas pode digitar nas sessões. É o risco aceito pelo usuário ao escolher o prazo,
  e o aviso na tela do servidor e o botão Sair existem por isso.
- A tela das pastas e o recebimento de eventos dos hooks não mudam.
