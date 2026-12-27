# Contrato: entrar e sair na tela

O que a tela das pastas (`index.html`) e a aba do terminal (`terminal.html`) mostram e fazem com o acesso. Os contratos de tela da
[005](../../005-terminal-ao-vivo/contracts/terminal-screen.md) e da [006](../../006-digitar-no-terminal/contracts/control-screen.md)
continuam valendo em tudo o que não está aqui.

## Ao abrir qualquer página

1. A página pergunta `GET /terminals/status`. Visualização desligada: como hoje. Não há tela de entrar nem barra de acesso.
2. Se o endereço tem `#token=…` (o link do servidor), a página **tira o token do endereço antes de qualquer outra coisa** (`history.replaceState`)
   e entra com ele (`POST /terminals/login`). O token fica só numa variável local dessa função.
3. Senão, pergunta `GET /terminals/access`: 200 vira `signed-in` com a hora, 401 vira `signed-out`.

A tela das pastas e os estados dos agentes aparecem sem esperar por nada disso, e não pedem token (FR-023).

## A barra de acesso (nova)

Nas duas páginas, um elemento `#access` com:

| Parte | Conteúdo |
| --- | --- |
| `#access-until` | `Acesso até 18:30`: a hora local (24 h, `HH:MM`) de `Date.now() + expires_in`. Com o vencimento em outro dia, `Acesso até amanhã, 08:15` |
| `#access-leave` (botão) | `Sair` |

- Na tela das pastas, fica no `header`, depois das contagens. Na aba do terminal, fica no fim do `#terminal-bar`. No quadro da pasta
  (`data-mode="embed"`), fica escondido: a página de fora já mostra.
- `hidden` quando a visualização está desligada ou não há acesso.
- O texto é atualizado só quando o acesso muda (entrar, sair, aviso de outra aba). Não há relógio contando.

## A tela de entrar (o `#token-form`, que já existe)

| Parte | Hoje | Com a 007 |
| --- | --- | --- |
| rótulo | `Token do servidor` | igual |
| campo | `type="password"`, `autocomplete="off"` | igual. Limpo depois de cada tentativa |
| botão | `Mostrar terminal` | `Entrar` |
| ajuda | `Copie o link que o servidor mostra no terminal onde ele foi iniciado, ou só o token.` | o mesmo, mais: ` O acesso vale 8 horas neste navegador.` |
| erro (`#token-error`, `role="alert"`) | `O token não confere. Copie de novo do terminal onde o servidor foi iniciado.` | o mesmo texto para 401. Os outros motivos estão na tabela abaixo |

O campo aceita o token puro ou o link inteiro, com espaços em volta (`parseTokenInput`, como hoje).

### Textos por motivo (aparecem em `#token-error`, ou acima do formulário quando não houve tentativa)

| Motivo | Texto |
| --- | --- |
| token errado (401) | `O token não confere. Copie de novo do terminal onde o servidor foi iniciado.` |
| trava (429) | `Muitas tentativas erradas. Espere N segundos e tente de novo.` (N = `retry_after`) |
| muitos acessos (503) | `Há acessos demais abertos. Saia em outro navegador ou espere algum vencer.` |
| o acesso venceu (4402, ou a hora passou) | `O acesso venceu. Entre de novo com o token.` |
| encerrado (4410, ou Sair noutra aba) | `O acesso foi encerrado. Entre de novo com o token para ver os terminais.` |
| servidor reiniciado (4401 depois de uma queda numa aba que estava ao vivo) | `O servidor foi reiniciado. Entre com o token novo, que aparece no terminal onde ele foi iniciado.` |
| sem conexão ao entrar | `Sem conexão com o servidor. Tente de novo em instantes.` |

Nenhum texto repete o token nem o que foi digitado no campo.

## Entrar

- Pelo formulário: `POST /terminals/login`. Com 200, a página avisa as outras abas (`"entered"`), mostra a barra de acesso e segue o fluxo
  que a 005 seguia depois de aceitar o token: lista as sessões ou abre o terminal.
- Pelo link: igual, sem formulário. Se o token do link não confere e já havia acesso, o acesso continua, e a tela mostra o texto de token errado
  uma vez.

## Sair

- `Sair` faz `POST /terminals/logout`, avisa as outras abas (`"left"`) e passa a página para `signed-out`: o quadro da pasta fecha o terminal
  (o iframe volta a `about:blank`) e mostra a tela de entrar com o texto "encerrado". A aba de tela cheia também mostra a tela de entrar.
- As conexões abertas fecham no servidor (4410) mesmo se o aviso entre abas não chegar.
- O foco vai para o campo do token.

## Aviso entre abas

`BroadcastChannel("agentboard-access")`, só com as mensagens `"entered"` e `"left"`. Quem ouve pergunta `GET /terminals/access` e:
- com acesso: some a tela de entrar, aparece a barra, e o terminal pedido é aberto (a aba que estava esperando segue sozinha);
- sem acesso: fecha os terminais da página e mostra a tela de entrar com o texto "encerrado".

## A aba de tela cheia

- Abre sem token no fragmento: `terminal.html#project=…&session=…`. Com acesso, mostra o terminal direto. Sem acesso, a tela de entrar.
- 4401, 4402 e 4410 param as tentativas de reconectar (como o 4401 de hoje), põem o estado do teclado da 006 em `waiting` e mostram a tela de
  entrar com o texto do motivo. Nada digitado nesse tempo é guardado (regra da 006).
- Depois de entrar de novo (nesta aba ou por aviso de outra), a aba reconecta sozinha, sem recarregar.

## Nada guardado

A página não grava token nem acesso em armazenamento, cookie (o cookie é do servidor, e o script nem o lê), endereço ou `console`. A hora de
vencimento só vive na memória da página.
