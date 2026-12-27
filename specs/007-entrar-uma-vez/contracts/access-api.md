# Contrato: entrar, sair e o acesso no servidor

O que muda no que o servidor expõe. O [contrato da 005](../../005-terminal-ao-vivo/contracts/terminal-api.md) e o
[da 006](../../006-digitar-no-terminal/contracts/control-api.md) continuam valendo em tudo o que não está aqui.

## Linha de comando e tela do servidor

As opções não mudam. As linhas da tela do servidor também não, exceto a do controle:

| Linha | Texto |
| --- | --- |
| link (só com `--view-terminals`) | `Terminais ao vivo ligados. Abra: http://127.0.0.1:<porta>/#token=<token>` (igual) |
| controle (com as duas opções) | `Controle ligado: quem tiver o token pode digitar nas sessões. Quem entrar fica com acesso por 8 horas.` |

Nenhuma linha vai a `logging`.

## O cookie

```text
Set-Cookie: agentboard_access=<43 caracteres url-safe>; Max-Age=28800; Path=/terminals; HttpOnly; SameSite=Strict
```

Para apagar (sair): o mesmo nome e o mesmo `Path`, com `Max-Age=0` e valor vazio. Nunca há `Domain` nem `Secure` (research.md, item 2).

## Regras comuns a todas as rotas `/terminals/*`

- Com a visualização desligada, toda rota (menos `/terminals/status`) responde **403** `{"detail": "visualização desligada"}`, e o WebSocket é
  recusado no aperto de mão, como hoje.
- `Host` fora de `127.0.0.1` e `localhost`: **400** (o filtro de host que já existe).
- Toda resposta tem `Cache-Control: no-store`. Nenhuma resposta repete o token, o valor do cookie nem o corpo recebido.
- Origem (research.md, item 3):
  - `POST`: `Origin` obrigatório e igual a `http://127.0.0.1:<porta>` ou `http://localhost:<porta>`. Senão, **403** `{"detail": "origem não permitida"}`.
  - `GET`: `Origin`, se vier, como acima. `Sec-Fetch-Site`, se vier, igual a `same-origin`. Senão, **403** com o mesmo corpo.

## `POST /terminals/login`

Pedido: `Content-Type: application/json`, corpo `{"token": "<texto>"}`, até 1 KiB. Espaços e quebras de linha em volta do token são ignorados.

| Situação | Resposta |
| --- | --- |
| token certo | **200** `{"expires_in": 28800}` + `Set-Cookie` de um acesso novo. Se o pedido trouxe um cookie de acesso válido, aquele acesso é encerrado e as conexões dele fecham com 4410 |
| token errado | **401** `{"detail": "token inválido"}`. Conta uma tentativa errada |
| a 5ª tentativa errada em 60 s, e qualquer tentativa durante a trava de 60 s (mesmo com o token certo) | **429** `{"detail": "muitas tentativas", "retry_after": <s>}` + cabeçalho `Retry-After: <s>` |
| já há 32 acessos abertos (sem contar os vencidos) | **503** `{"detail": "muitos acessos abertos"}`. Os acessos que existem continuam |
| corpo que não é JSON, sem `token`, com outro campo, `token` que não é texto, ou acima de 1 KiB | **400** `{"detail": "pedido inválido"}`. Não conta como tentativa errada |
| `Content-Type` diferente de `application/json` | **415** `{"detail": "pedido inválido"}` |

A ordem das conferências é fixa: visualização desligada → origem → formato → trava → token → limite de acessos.

## `POST /terminals/logout`

Sem corpo. Responde sempre **204** (com ou sem acesso, para não dizer se havia um) + `Set-Cookie` que apaga. Se o cookie era de um acesso
válido, ele é encerrado, e as conexões dele fecham com **4410** na hora. A origem é conferida como em todo `POST`.

## `GET /terminals/access`

| Situação | Resposta |
| --- | --- |
| cookie de um acesso válido | **200** `{"expires_in": <segundos que faltam>}` |
| sem cookie, desconhecido ou vencido | **401** `{"detail": "sem acesso"}` |

## `GET /terminals/sessions` (muda)

Deixa de ler `Authorization: Bearer`. Exige o cookie de um acesso válido, senão **401** `{"detail": "sem acesso"}`. O resto da resposta não muda.
Um cabeçalho `Authorization` é ignorado, e sozinho não dá acesso.

## `GET /terminals/status` (não muda)

`{"enabled": true|false}`, sem pedir nada.

## `WS /terminals/ws` (muda)

1. Aperto de mão: visualização ligada e `Origin` da própria porta, senão é recusado (como hoje).
2. Primeira mensagem: `{"type":"open","project":"…","session":"…"}`, mais `"mode":"view"|"control"` opcional. Malformada, com campo a mais
   (inclusive `token`) ou depois de 5 s: fecha com **4400**, como hoje.
3. O cookie do aperto de mão precisa ser de um acesso válido. Senão, fecha com **4401**.
4. Daí em diante, como na 005 e na 006. A conexão fica registrada no acesso:
   - o acesso vence: fecha com **4402** em até 2 s (a conferência roda a cada segundo);
   - Sair, ou um `login` novo no mesmo navegador: fecha com **4410** na hora;
   - nada do que estava na fila de teclas sai depois de fechar (regra da 006).

| Código | Novo? | Quer dizer |
| --- | --- | --- |
| 4401 | muda de sentido | sem acesso válido (antes: token recusado) |
| 4402 | novo | o acesso venceu |
| 4410 | novo | o acesso foi encerrado (Sair, ou trocado por um novo) |

## O que nunca vai a log, disco ou resposta

O token, o valor do cookie e a impressão dele. Uma tentativa errada é contada, mas nunca registrada com o texto recebido. O `repr` de
`TerminalAccess`, `Logins` e `Login` não mostra nenhum dos três.
