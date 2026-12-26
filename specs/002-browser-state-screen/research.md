# Research: Tela de estado no navegador

## 1. Como a tela recebe as mudanças

- **Decisão**: consulta periódica (polling). A página faz `GET /state` logo ao abrir e depois 1 s
  depois do fim de cada consulta, sem nunca ter duas ao mesmo tempo. Quando a aba volta a ficar à vista
  (`visibilitychange`), consulta na hora.
- **Motivo**: é o caminho mais simples que atende a spec. 1 s dentro da meta de 2 s (SC-002). O "sem sinal"
  é calculado na hora de ler (feature 001, item 9), então uma consulta periódica mostra esse estado sozinha,
  sem o servidor ter de empurrar nada. A queda do servidor vira só "a consulta falhou", e a recuperação é
  "a consulta voltou a funcionar", sem lógica de reconexão. O custo, uns poucos pedidos por segundo
  em `127.0.0.1`, é desprezível. O volta-à-aba cobre a aba em segundo plano, onde o navegador atrasa os
  temporizadores.
- **Alternativas descartadas**:
  - *Server-Sent Events*: empurra a mudança na hora, mas o servidor teria de manter conexões abertas.
    O Uvicorn espera essas conexões fecharem ao desligar (Ctrl+C demora), o `TestClient` trava numa resposta
    sem fim, e ainda assim seria preciso um laço periódico para o "sem sinal". Ganho de menos de 1 s.
  - *WebSocket*: mesmos problemas e mais código, para uma tela que só recebe.

## 2. Detectar queda e reconectar

- **Decisão**: uma consulta conta como falha se der erro de rede, passar de 2 s, vier com status diferente
  de 200 ou com um corpo que não tem o formato do contrato. A primeira falha já marca a conexão como perdida,
  e a primeira consulta boa volta a marcar como conectada. Entre uma consulta e a seguinte há sempre 1 s, sem
  recuo progressivo.
- **Motivo**: no mesmo computador uma falha isolada quase sempre é queda de verdade, e esperar mais de uma
  falha só atrasaria o aviso. Pior caso do aviso: até 1 s de espera mais 2 s de limite, 3 s no total, dentro
  dos 5 s do SC-004. A recuperação leva até 1 s depois que o servidor volta (SC-005 dá 10 s). Como cada
  consulta traz o estado completo, o que mudou durante a queda aparece sem lógica extra (FR-013).
- **Primeira consulta**: antes da primeira resposta a página mostra "Conectando ao servidor…". Se a primeira
  falhar, vale o mesmo aviso de conexão perdida e a lista fica vazia, sem inventar blocos (história 3, cenário 5).
  A página só chega ao navegador se o servidor estava no ar naquele momento, então esse caso só acontece se ele cair
  logo em seguida.
- **Alternativa descartada**: exigir 2 ou 3 falhas seguidas. Evita piscar numa rede ruim, mas aqui a rede é o
  próprio computador.

## 3. Tecnologia da página

- **Decisão**: HTML, CSS e JavaScript (módulos ES) puros, em arquivos servidos como estão. Sem build, sem
  `package.json`, sem biblioteca.
- **Divergência do `CLAUDE.md`**: o arquivo cita TypeScript e PixiJS para a tela gráfica, como *proposta* que
  fica para outra feature. Esta feature é só blocos coloridos com texto, então não precisa de PixiJS. TypeScript
  exigiria o compilador (`tsc`), que é dependência nova e precisa da sua aprovação, e um passo de build antes de
  rodar. Para ~150 linhas de JavaScript não compensa. Quando vier a cidade em pixel art, a escolha entre
  TypeScript e PixiJS é daquela feature, e o que escrevi aqui continua servindo como está.
- **Alternativas descartadas**: Vite com TypeScript (build e dependências) e um framework (React, Vue: dependência
  e peso demais para uma lista de blocos).

## 4. Como o servidor entrega a página

- **Decisão**: `StaticFiles(directory=web, html=True)` do Starlette, montado em `/` depois das rotas
  `POST /events` e `GET /state`. A pasta `web/` entra nos dados do pacote (`package-data` no `pyproject.toml`) para a
  página também funcionar fora da instalação editável.
- **Motivo**: sem dependência (o `StaticFiles` vem com o FastAPI), responde só a `GET` e `HEAD` (outros métodos
  recebem `405`) e serve `index.html` em `/`. O `TrustedHostMiddleware` já em uso vale para essas rotas também.
- **Verificar na implementação**: o tipo de conteúdo (`MIME`) de `.js` e `.css` servido tem de ser o que o
  navegador exige para módulos (`text/javascript`). Um teste confere.
- **Ícone**: a página não declara ícone. O navegador pede `/favicon.ico` sozinho e o servidor responde `204` sem
  conteúdo, para não haver um 404 a cada abertura. Primeiro a página declarava `<link rel="icon" href="data:,">`,
  mas a política `default-src 'self'` bloqueia esse endereço (item 11, resultado 11).

## 5. O que o servidor devolve

- **Decisão**: `GET /state` devolve `{"projects": [{"name", "state", "label"}, ...]}`, na ordem do arquivo
  de configuração. `state` é o valor técnico (`working`, `waiting`, `stopped`, `no_signal`) e `label` é o texto em
  português do terminal (`LABELS` de `display.py`).
- **Motivo**: a lista vem de `Tracker.project_states()`, a mesma chamada que o terminal usa, o que garante o SC-006
  (tela igual ao terminal) sem repetir a regra de prioridade nem o cálculo de "sem sinal". Mandar o `label` pronto
  evita um segundo dicionário de textos no JavaScript e mantém os textos iguais nas duas telas. A página usa
  `state` para a cor e `label` para o texto.
- **O que não sai**: pasta do projeto, sessões, identificadores de sessão, horários. A tela mostra só o que a spec
  pede (FR-017).
- **Ordem**: a do arquivo de configuração. O `dict` do `Tracker` já mantém essa ordem, então os blocos não trocam
  de lugar quando o estado muda.
- **Alternativa descartada**: devolver só `state` e ter os rótulos no JavaScript. Dois lugares para manter, e
  o risco de tela e terminal chamarem o mesmo estado por nomes diferentes.

## 6. Segurança

- **Bind e `Host`**: sem mudança. O servidor continua em `127.0.0.1` e o `TrustedHostMiddleware` recusa `Host` que
  não seja `127.0.0.1` ou `localhost`. Agora que há uma página com dados, o filtro de `Host` passa a proteger
  também a leitura: sem ele, uma página qualquer aberta no navegador poderia, por DNS rebinding, ler os nomes
  dos projetos.
- **Sem CORS**: o servidor não envia cabeçalhos CORS, então outra origem não consegue ler a resposta do `/state`.
- **Cabeçalhos novos** (em todas as respostas, por um middleware pequeno):
  - `Content-Security-Policy: default-src 'self'`: a página só carrega o que vem do próprio servidor, e é uma
    segunda barreira para o FR-021. Por isso a página não usa estilo nem script dentro do HTML.
  - `X-Content-Type-Options: nosniff`.
  - No `/state`, `Cache-Control: no-store`, para o navegador nunca mostrar um estado guardado como se fosse atual.
- **Texto vindo do servidor**: o nome do projeto entra na página com `textContent`, nunca como HTML. Um nome com
  `<` ou `&` aparece como texto e não vira marcação.

## 7. Cores e acessibilidade

- **Decisão**: uma cor de fundo por estado, com texto de contraste alto, e o texto do estado sempre dentro do bloco
  (FR-005). Valores completos em [contracts/screen.md](./contracts/screen.md).

  | Estado | Cor de fundo | Texto |
  | --- | --- | --- |
  | trabalhando | azul `#1d4ed8` | branco |
  | esperando você | âmbar `#f59e0b` | quase preto `#1a1a1a` |
  | parado | verde `#15803d` | branco |
  | sem sinal | cinza `#4b5563` | branco |

- **Motivo**: o âmbar é o único claro, porque "esperando você" é o estado que quem olha não pode perder. Os quatro
  usam texto com contraste de pelo menos 4,5:1 sobre o fundo (os valores foram calculados, ver contrato).
  Azul e verde ficam parecidos para quem tem daltonismo, e por isso o texto do estado é obrigatório e não a cor.
- **Bloco desatualizado**: o bloco fica com a cor tirada (cinza claro listrado), com borda tracejada e a palavra
  "desatualizado" dentro dele. Não se parece com nenhuma das quatro cores, nem com o "sem sinal" cinza escuro.
- **Aviso de conexão**: faixa no topo, `role="alert"`, que leitores de tela anunciam quando ela aparece.
- **Alternativa descartada**: ícones ou animação por estado. Animação e pixel art ficam para a próxima feature (FR-020).

## 8. Atualizar só o que mudou

- **Decisão**: cada bloco é identificado pelo nome do projeto. A função pura `planUpdate(mostrados, recebidos)`
  devolve o que fazer: blocos a criar, a atualizar (só se o estado mudou), a remover e a nova ordem. O `main.js`
  só executa o plano no DOM.
- **Motivo**: cumpre o FR-008 (blocos que não mudaram nem são tocados) e deixa essa regra testável sem DOM.
  Cobre também o servidor reiniciar com outra lista de projetos (blocos novos aparecem, sumidos saem), mesmo a
  spec só exigindo uma lista fixa.
- **Estado desconhecido**: se `state` não for um dos quatro, o bloco aparece com rótulo "desconhecido" e uma
  cor neutra, em vez de sumir ou derrubar a tela (spec, Edge Cases). Um corpo que não tem o formato esperado
  é falha de conexão (item 2), não "estado desconhecido".

## 9. Como testar

- **pytest** (sem mudar nada no jeito de rodar): `snapshot.py`, o `/state` (conteúdo, ordem, cabeçalhos,
  `Host` não local, método diferente de `GET`), a página servida e o tipo de conteúdo, e os arquivos da página
  (sem `<button>`, `<input>`, `<form>`, `<textarea>`, `<select>`, sem `http://` ou `https://`, só `GET /state` no
  JavaScript). O `test_privacy.py` ganha o caso de procurar a pasta do projeto e um marcador secreto nas
  respostas.
- **`node --test "tests/js/*.test.js"`**: `state.js` (validar a resposta, planejar as mudanças) e `watcher.js` (conectada,
  perdida, limite de 2 s, recuperação, nunca duas consultas ao mesmo tempo). O laço recebe `fetch`, temporizadores
  e funções de aviso por parâmetro, então os testes não precisam de navegador. Usa só o que vem no Node, sem pacote
  npm, e, por não ter `package.json`, os arquivos `.js` entram como módulos pela detecção automática do Node 22.7+.
- **Lacuna aceita**: o `main.js` (cerca de 40 linhas que criam elementos, trocam `textContent` e ligam o `fetch`) não
  tem teste automático. É conferido no quickstart, num navegador de verdade, nos passos 4 a 7.
- **Alternativas descartadas**: Playwright ou Selenium (baixam um navegador de centenas de MB e são dependência nova)
  e `jsdom` (dependência npm nova, só para cobrir ~40 linhas). Se você preferir ter o navegador no teste automático,
  é uma dependência a aprovar, e o plano muda só nos testes.

## 10. Dependências

Nenhuma nova.

| Item | Onde | Situação |
| --- | --- | --- |
| `StaticFiles` | execução, vem com o Starlette (já no FastAPI) | sem dependência nova |
| `node --test` | só para testar a lógica da tela, vem com o Node | ferramenta da máquina, sem pacote npm |

O Node 22.7 ou mais novo passa a ser pré-requisito para rodar os testes da tela, não para rodar o servidor.

## 11. A verificar na prática

1. O `Content-Security-Policy: default-src 'self'` não bloqueia o `data:,` do ícone. Se bloquear, troca por um
   ícone servido pelo próprio servidor.
2. A aba em segundo plano e depois à vista mostra o estado atual em até 2 s (spec, história 2, cenário 4).
3. O `AbortSignal` realmente cancela a consulta que passou de 2 s, sem acumular consultas penduradas.

Resultados da verificação, feita em 2026-12-26 com o Firefox em modo headless (perfil temporário) e
capturas de tela, num servidor de teste com `silence_seconds = 10` e três projetos (um com nome de 80
caracteres). Para a captura sair depois da primeira consulta, a página ficou dentro de um `iframe` de
uma página de apoio que segurava o `load` por alguns segundos. A página de apoio e os arquivos de
teste ficaram fora do repositório.

1. **Verificado depois, ver o item 11 e os itens 12 a 17**: o ícone `data:,` com a política `default-src 'self'`. Em modo headless não há
   como ver se o navegador bloqueou o ícone. A página abriu e funcionou normalmente, e como o ícone
   não aparece em captura, o efeito de um bloqueio seria só uma mensagem no console. Fica aberto.
2. **Verificado depois, ver o item 14**: a aba em segundo plano e depois à vista (`visibilitychange`). Em headless não há
   aba em segundo plano. O `pollNow()` está coberto só pelo teste do `watcher`.
3. **Confirmado** (parte do item 3): com o servidor travado por `kill -STOP`, a página mostrou o aviso e
   os blocos desatualizados, à vista na captura feita cerca de 5 s depois do travamento (não medi o
   instante exato do aviso, então o SC-004 não está medido), sem a página ficar pendurada. O cancelamento da consulta pelo
   `AbortSignal` está coberto pelos testes de `watcher.js` (o `signal` fica `aborted`). Não medi no
   navegador quantas conexões ficaram penduradas.
4. **Confirmado** (quickstart, passos 4 a 6): um bloco por projeto, na ordem do arquivo; `trabalhando`
   (azul), `esperando você` (âmbar), `parado` (verde) e `sem sinal` (cinza escuro) com o texto do estado
   em todos; o bloco de um projeto mudou de `parado` para `esperando você` sem recarregar a página; o
   nome de 80 caracteres quebrou em linhas dentro do bloco sem mexer nos outros.
5. **Confirmado** (passo 5): servidor parado, a faixa vermelha `Sem conexão com o servidor. Tentando
   reconectar…` apareceu e os blocos ficaram listrados, com borda tracejada e a palavra `desatualizado`.
   Servidor parado e religado, a faixa sumiu sozinha e os blocos mostraram o estado novo (todos `parado`,
   porque o estado recomeça vazio). Servidor travado e liberado (`kill -CONT`): a faixa sumiu sozinha.
6. **Confirmado** (passo 7, em parte): o servidor escuta só em `127.0.0.1` (`lsof`), as respostas têm os
   cabeçalhos de segurança, `Host` de fora dá `400` e `POST /state` dá `405` (`curl`).
7. **Verificado depois, ver os itens 12 a 17**: duas abas ao mesmo tempo, só pela leitura do código; a aba Rede do navegador; a tentativa de abrir de outra
   máquina; o passo 8 (Claude Code de verdade). Ficam para o seu teste manual.

Achado que mudou o plano: `node --test tests/js` não funciona no Node 25 (e desde o Node 21), porque a
pasta é tratada como arquivo. O comando passou a ser `node --test "tests/js/*.test.js"`, já corrigido
neste conjunto de documentos.

Complemento de 2026-12-26 (tarefa T035, da convergência):

8. **Confirmado**: a lista vazia. Com um servidor de teste (fora do repositório) que chama `create_app` com um
   `Tracker` vazio, o `/state` devolveu `{"projects":[]}` e o Firefox mostrou `Nenhum projeto cadastrado.`, e
   não uma tela em branco. Um teste do `/state` cobre a mesma resposta.
9. **Achado**: esse caso não acontece pelo uso normal, porque a configuração da feature 001 recusa zero projetos
   (`nenhum projeto cadastrado`). O passo 6.3 do quickstart mandava subir o servidor assim e esperava a página,
   o que nunca funcionaria. O passo foi corrigido para conferir a recusa.
10. **Confirmado** (tarefa T037): a pasta `web/` entra no pacote instalado. Uma wheel construída numa cópia
    temporária (`pip wheel . --no-deps`, com o `setuptools` baixado no ambiente isolado do build) trouxe
    `cidadolandia/web/index.html`, `screen.css`, `state.js`, `watcher.js` e `main.js`. O `package-data` do
    `pyproject.toml` está certo. Não instalei a wheel para rodar o servidor, só conferi o conteúdo.
11. **Achado e corrigido** (tarefa T036, feita com você no Firefox): o console mostrou `Content-Security-Policy: The
    page's settings blocked the loading of a resource (img-src) at data:` por causa do ícone `data:,` (item 11,
    resultado 1). A página deixou de declarar o ícone, e o servidor responde `204` em `GET /favicon.ico`. Os
    testes de `test_web_files.py` cobrem as duas coisas.

Verificação manual de 2026-12-26 (tarefa T036), feita com o usuário no Firefox, num servidor de teste com três
projetos (porta 8799) e depois no servidor real. Os tempos foram medidos por percepção, com um sinal sonoro
tocado no instante do evento, e não com cronômetro:

12. **Confirmado**: duas abas abertas ao mesmo tempo mostraram o mesmo estado e as duas atualizaram.
13. **Confirmado** (SC-002): a mudança de estado apareceu junto com o sinal, dentro dos 2 s. Os projetos que
    não mudaram continuaram como estavam. Sem novos eventos, o projeto virou `sem sinal` sozinho no servidor
    de teste (`silence_seconds = 10`).
14. **Confirmado** (US2, cenário 4): com a aba em segundo plano, o estado atual apareceu em até 2 s depois da volta
    à aba. Com `silence_seconds = 300`, para o estado não expirar durante o teste.
15. **Confirmado** (SC-004 e SC-005): servidor parado, a faixa de conexão perdida apareceu em até 2 s (limite de
    5 s). Servidor religado, a faixa sumiu em até 2 s (limite de 10 s), sem recarregar a página.
16. **Confirmado**: a aba Rede só mostrou os arquivos da página e o `GET /state`, sem pedido para outro endereço.
    Outra máquina: não testei de um aparelho de fora. Pelo IP da rede (`<ip-da-rede>`), a partir do próprio
    computador, o `curl` saiu com o código 7 (conexão recusada), e o servidor escuta só em `127.0.0.1`.
17. **Confirmado** (passo 8, com o Claude Code de verdade, no servidor real): o bloco acompanhou `trabalhando`
    (azul) durante os comandos, `esperando você` (âmbar) enquanto havia uma pergunta aberta, e `parado` (verde)
    quando o turno terminou, sempre igual à tabela do terminal. Com o servidor desligado, a chamada do hook
    (`curl -m 2`) recusou a conexão em 16 ms, sem erro e sem demora para o Claude Code.

Observação sem correção: ao fim do passo 8 o console do Firefox mostrou dois avisos de `Content-Security-Policy`
sobre um estilo inline bloqueado em `<anonymous code>:51:18`. Os arquivos da página não têm `<style>`,
`style=`, `cssText` nem `setAttribute` (`grep`), e o local `<anonymous code>` indica código injetado por fora
(extensão ou ferramenta do navegador). A política de segurança fez o que devia ao bloquear. Para confirmar a
origem, abrir a página numa janela privada, onde as extensões ficam desligadas.
