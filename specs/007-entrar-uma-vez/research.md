# Research: Entrar uma vez com o token

Cada item: decisão, por quê e o que foi descartado. Onde algo foi medido nesta máquina (macOS, Python 3.12, Starlette do projeto), está dito.

## 1. Uma credencial só por pedido: o acesso, num cookie

**Decisão**: o token do servidor passa a servir **só para entrar** (`POST /terminals/login`). Todo pedido de terminal (listar sessões,
WebSocket de ver e de digitar) leva só o **acesso**, num cookie. A primeira mensagem do WebSocket perde o campo `token`, e o cabeçalho
`Authorization: Bearer` deixa de ser aceito.

**Por quê**: a página não guarda mais o token, então não teria como mandá-lo. Aceitar também o token a cada pedido deixaria um caminho que
nenhuma página usa, só para os testes, e dois jeitos de provar quem pede em vez de um. Com o token só no `login`, ele passa por um lugar
só e uma vez por entrada.

**Descartado**:
- **Aceitar o token ou o acesso** em cada pedido: mexeria em menos testes, mas mantém um caminho morto e mais superfície.
- **`localStorage` ou `sessionStorage`** com o token: qualquer script da página leria o token. O usuário escolheu o cookie.
- **Token em cookie** (sem acesso separado): o cookie viraria o próprio segredo mestre, e Sair não teria efeito sobre ele.

## 2. O cookie

**Decisão**: `agentboard_access=<valor>; Max-Age=28800; Path=/terminals; HttpOnly; SameSite=Strict`, sem `Domain` e sem `Secure`.
O valor é `secrets.token_urlsafe(32)` (256 bits).

- `HttpOnly`: os scripts da página não leem (FR-015).
- `SameSite=Strict`: o navegador não manda o cookie em pedidos que partem de outro *site*.
- `Path=/terminals`: o cookie só vai aos pedidos de terminal, de entrar e de sair. A tela das pastas, `/state` e `/events` nunca o recebem.
- `Max-Age=28800`: o navegador o guarda por 8 horas, inclusive fechado e reaberto (spec, história 1, cenário 5). O servidor é quem decide se
  vale (item 6). O navegador só ajuda a apagar.
- Sem `Domain`: o cookie é só do endereço onde foi criado, então `127.0.0.1` e `localhost` são separados (caso de borda da spec).
- Sem `Secure`: o servidor fala HTTP na própria máquina. O Safari recusa cookies `Secure` em `http://`, e o prefixo `__Host-` exige `Secure`.

**Cuidado conhecido, coberto pelo item 3**: cookies **não separam portas**, e o `SameSite` também não ("site" ignora a porta). Uma página
servida por outro programa em `http://127.0.0.1:3000` é do mesmo *site* e faria o navegador mandar o cookie a `127.0.0.1:8765`. O que barra
isso é a conferência de origem, que separa portas. Um programa local do mesmo usuário que forje cabeçalhos está fora do modelo de ameaça,
como hoje: ele já pode chamar o tmux direto.

## 3. Conferência de origem por tipo de pedido

**Decisão**:

| Pedido | Regra |
| --- | --- |
| WebSocket `/terminals/ws` | `Origin` obrigatório e da própria porta (como hoje). |
| `POST /terminals/login` e `POST /terminals/logout` | `Origin` obrigatório e da própria porta. Corpo só `application/json`. |
| `GET /terminals/sessions` e `GET /terminals/access` | `Origin`, se vier, da própria porta. `Sec-Fetch-Site`, se vier, igual a `same-origin`. |

**Por quê**: o navegador sempre manda `Origin` no WebSocket e em `POST`, mas **não** num `GET` da própria origem. Por isso os `GET` não podem
exigir `Origin`. O `Sec-Fetch-Site` diz `same-site` para outra porta do mesmo endereço e `same-origin` só para a mesma porta. É a defesa que
pega o caso do item 2 nos navegadores atuais (Chrome 76+, Firefox 90+, Safari 16.4+). Mesmo sem nenhum dos dois cabeçalhos, a resposta de um
`GET` não é legível por outra origem (não há CORS), e esses `GET` não mudam nada. Exigir JSON no `login` impede que um formulário de outro site
o dispare (um formulário só manda `application/x-www-form-urlencoded`, `multipart/form-data` ou `text/plain`), o que cobre o FR-019 junto com
o `Origin`.

**Descartado**: exigir `Origin` em todo `GET` quebraria a própria página. Um cabeçalho próprio (`X-Agentboard`) faz o mesmo que o
`Sec-Fetch-Site` com mais código na página.

## 4. Os pedidos novos

**Decisão**: três rotas, todas com `Cache-Control: no-store` (contrato em [contracts/access-api.md](./contracts/access-api.md)).

- `POST /terminals/login` com `{"token": "..."}`: abre um acesso e devolve `{"expires_in": 28800}` com o cookie. Já havendo um acesso válido
  neste navegador, ele é trocado pelo novo e as conexões do antigo fecham.
- `POST /terminals/logout`: encerra o acesso do cookie (se houver) e apaga o cookie. Responde 204 sempre, para não dizer se havia acesso.
- `GET /terminals/access`: `{"expires_in": n}` com acesso válido, 401 sem. É como as abas sabem, sem pedir o token, se podem mostrar terminais
  e até que horas.

`expires_in` vai em segundos que faltam, e a página calcula a hora com o próprio relógio. Assim, um relógio do navegador diferente do do
servidor não muda o que a tela diz.

## 5. Onde o servidor guarda os acessos

**Decisão**: um módulo novo, `src/agentboard/logins.py`, com a classe `Logins`, só em memória. Guarda cada acesso pela **impressão SHA-256 do
valor do cookie**, nunca pelo valor. Cada registro tem os dois momentos de abertura (item 6) e as conexões abertas com ele.

- **Limite de acessos abertos**: 32. Passado, `login` responde 503 com mensagem. Os vencidos são retirados a cada operação.
- **Tentativas erradas**: 5 em 60 s travam o `login` por 60 s, mesmo com o token certo. A trava é do servidor todo, porque todo pedido vem de
  127.0.0.1. Durante a trava, `login` responde 429 com `Retry-After` em segundos.
- Os relógios entram pelo construtor, como no `Tracker` e no `KeyDelivery`, para os testes andarem o tempo sem esperar.

**Por quê**: guardar a impressão faz com que nem um `repr`, nem um despejo de memória tenham um valor que funcione como cookie. O token tem
256 bits, então 5 tentativas por minuto não abrem nada. A trava existe porque o FR-006 pede. Uma trava global pode ser disparada por um
programa local, mas não por uma página de outro site (o item 3 barra o `login` vindo de fora).

**Descartado**: guardar o valor puro, que é mais simples, mas o `repr` poderia vazá-lo. Trava por endereço não faz sentido quando todo pedido
vem de 127.0.0.1.

## 6. O prazo de 8 horas e os relógios

**Medido nesta máquina**: `time.monotonic()` usa `mach_absolute_time()`, que **para enquanto o Mac dorme**. `time.time()` anda com a máquina
dormindo, mas pode ser ajustado.

**Decisão**: o acesso vence quando **qualquer um** dos dois relógios marcar 8 horas desde a entrada. Além disso, o cookie tem `Max-Age` de
8 horas no navegador.

| Situação | `monotonic` | `time` | Resultado |
| --- | --- | --- | --- |
| Uso normal | 8 h | 8 h | vence em 8 h |
| O Mac dorme 6 h | 2 h | 8 h | vence em 8 h reais |
| Relógio atrasado 3 h | 8 h | 5 h | vence em 8 h reais |
| Relógio adiantado 3 h | 5 h | 8 h | vence em 5 h reais (lado seguro) |

**Por quê**: só um relógio deixa um dos casos estender o prazo. Com os dois, nada passa de 8 horas (FR-008, ajustado na spec).

## 7. Conexões abertas quando o acesso acaba

**Decisão**: cada WebSocket aberto se registra no seu acesso. Uma tarefa por conexão confere o prazo a cada segundo. Ao vencer, fecha com
**4402**. `logout`, ou um `login` novo que troca o acesso, fecha as conexões daquele acesso na hora com **4410**. Reiniciar o servidor zera
tudo, e a reconexão recebe **4401** (sem acesso).

| Código | Quer dizer | A página |
| --- | --- | --- |
| 4401 | sem acesso válido (novo) ou acesso desconhecido | se estava ao vivo antes de cair, diz que o servidor foi reiniciado. Senão, mostra a tela de entrar. |
| 4402 | o acesso venceu | diz que o acesso venceu e mostra a tela de entrar |
| 4410 | o acesso foi encerrado (Sair, ou trocado por outro) | diz que o acesso foi encerrado e mostra a tela de entrar |

O 4401 já existe ("token recusado") e muda só de sentido: "acesso recusado". A página já para de tentar de novo com ele.

**Por quê**: o FR-010 e o FR-011 pedem que os terminais parem em até 5 s. Conferir a cada segundo cabe com folga e pega também os saltos de
relógio do item 6, que um único `sleep` até o prazo perderia.

**Descartado**: só recusar na próxima conexão, porque um terminal aberto continuaria mostrando a sessão depois do prazo.

## 8. Avisar as outras abas

**Decisão**: a página usa um `BroadcastChannel("agentboard-access")` para dizer às outras abas do mesmo endereço que alguém entrou ou saiu. As
mensagens são só `"entered"` e `"left"`, sem token nem acesso. Ao ouvir uma, a aba pergunta `GET /terminals/access` e se atualiza.

**Por quê**: o caso de borda "duas abas com a tela de entrar" e o FR-010 ("cada aba passa a pedir o token") ficam imediatos. É troca de
mensagens entre abas, não armazenamento, e não guarda nada. Mesmo sem ele (um navegador que não o tenha), a aba descobre na próxima ação:
a lista de sessões responde 401 e o WebSocket fecha com 4401 ou 4410.

**Descartado**: perguntar `/terminals/access` de tempos em tempos (pedidos sem necessidade) e o evento `storage` (precisaria gravar algo no
armazenamento).

## 9. A página

**Decisão**: um módulo novo, `src/agentboard/web/access.js`, cuida de entrar, sair, saber o prazo, ler o token do endereço (e tirá-lo de lá)
e avisar as abas. `terminals.js` e `terminal.js` perdem a variável `token` e passam a perguntar a ele. A aba de tela cheia deixa de receber
o token no fragmento. `fetchTerminalSessions` manda o cookie (mesma origem, padrão do `fetch`) e não manda mais `Authorization`.

O token passa pela página só entre o campo (ou o endereço) e o `POST /terminals/login`, numa variável local da função que entra, e o campo é
limpo logo depois.

**Medido**: o `websocket_connect` do `TestClient` do Starlette sempre fala com `ws://testserver`, qualquer que seja o `base_url`. Por isso ele
**não** manda o cookie guardado para `127.0.0.1` no aperto de mão (com `base_url="http://testserver"` manda). Os testes mandam o cabeçalho
`Cookie` de forma explícita, e o teste com o Uvicorn de verdade confere o caminho do navegador, com o cookie no aperto de mão.

## 10. Regras do projeto

- **Constituição, princípio II**: "Todo pedido de terminal (ver ou controlar) DEVE levar um token". Proposta de PATCH (2.0.2): "DEVE levar um
  token ou um acesso aberto com ele, e o servidor DEVE recusar o pedido sem eles, com um deles errado, ou com um acesso vencido ou encerrado".
  O princípio continua o mesmo (credencial em todo pedido). Só a redação acompanha. **Precisa da sua revisão** (princípio V e Governance).
- **`CLAUDE.md`**: a regra "O token vive na memória do servidor e, na página, numa variável (nunca em armazenamento, cookie ou endereço)" passa
  a ser: o token vive na memória do servidor e só serve para entrar. A página nunca o guarda. O acesso vive na memória do servidor (só a
  impressão dele) e, no navegador, num cookie `HttpOnly`, `SameSite=Strict`, `Path=/terminals`, que vence em 8 horas.
- **Sem dependência nova**: `Response.set_cookie` do Starlette, `hashlib`, `secrets` e `BroadcastChannel` do navegador.
