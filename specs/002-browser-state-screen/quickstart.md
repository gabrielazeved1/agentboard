# Quickstart: validar a feature

Guia para provar que a tela funciona de ponta a ponta. Os formatos estão em [contracts/](./contracts/) e
as regras de estado em [data-model.md](./data-model.md). A feature 001 precisa estar funcionando: os
passos de eventos de exemplo estão em [../001-agent-state-tracking/quickstart.md](../001-agent-state-tracking/quickstart.md),
passo 4.

## Pré-requisitos

- Tudo do quickstart da feature 001 (Python 3.12 e `.venv` instalado).
- Node 22.7 ou mais novo, só para os testes da tela (`node --version`).
- Um navegador atual no mesmo computador.
- Nenhuma dependência nova (ver [research.md](./research.md), item 10).

## 1. Testes, lint e formato

```sh
.venv/bin/pytest
node --test "tests/js/*.test.js"
.venv/bin/ruff check .
.venv/bin/ruff format --check .
```

Esperado: tudo passa, sem avisos.

## 2. Subir o servidor

```sh
.venv/bin/python -m cidadolandia --config cidadolandia.toml
```

Para ver "sem sinal" sem esperar 5 minutos, ponha `silence_seconds = 10` no arquivo de configuração.

Em outro terminal, defina a função `enviar` do passo 4 do quickstart da feature 001. Nos passos abaixo,
`enviar <evento> <sessão>` manda um evento de exemplo.

## 3. Conferir o `/state` sem navegador

```sh
curl -s -i http://127.0.0.1:8765/state
curl -s -o /dev/null -w "%{http_code}\n" -H 'Host: exemplo.com' http://127.0.0.1:8765/state
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8765/state
```

| Esperado |
| --- |
| `200`, `Content-Type: application/json`, `Cache-Control: no-store`, `Content-Security-Policy: default-src 'self'` e `{"projects": [...]}` com um item por projeto cadastrado |
| `400` para o `Host` não local |
| `405` para o `POST` |

O corpo não pode ter pasta nem nada além de `name`, `state` e `label`.

## 4. Os blocos e as cores

Abra `http://127.0.0.1:8765/` no navegador.

| Passo | Esperado |
| --- | --- |
| Abrir a página | em até 2 s, um bloco por projeto cadastrado, na ordem do arquivo, todos `parado` (verde) |
| `enviar user_prompt_submit a` | em até 2 s, só o bloco do projeto vira `trabalhando` (azul), sem recarregar a página |
| `enviar permission_request a` | o bloco vira `esperando você` (âmbar) |
| `enviar stop a` | o bloco volta a `parado` |
| esperar o tempo limite depois de um `user_prompt_submit` | o bloco vira `sem sinal` (cinza escuro) sozinho |
| comparar com o terminal do servidor | tela e terminal mostram o mesmo estado para cada projeto |
| projeto com uma sessão esperando e outra trabalhando | o bloco mostra `esperando você` |

Confira também: o texto do estado aparece em todos os blocos, e se você desativar as cores
(ou abrir a página em tons de cinza) ainda dá para saber o estado de cada projeto.

## 5. Perda e volta da conexão

Com a página aberta e pelo menos um projeto `trabalhando`:

1. Pare o servidor (Ctrl+C). Esperado: em até 5 s aparece a faixa vermelha
   `Sem conexão com o servidor. Tentando reconectar…` e todos os blocos ficam cinza claro listrado, com a
   palavra `desatualizado`.
2. Deixe parado por 1 minuto. Esperado: o aviso continua à vista, e a tela não mostra nenhum bloco como se
   estivesse atual.
3. Suba o servidor de novo. Esperado: em até 10 s, sem recarregar, o aviso some e os blocos mostram o estado
   atual. Como o estado recomeça vazio, todos aparecem `parado`.
4. Servidor travado: `kill -STOP <pid>` (ache o `pid` com `pgrep -f cidadolandia`). Esperado: em até 5 s o aviso
   aparece. Depois `kill -CONT <pid>`: o aviso some sozinho.

## 6. Várias abas, aba em segundo plano e lista vazia

1. Abra a página em duas abas. Esperado: as duas mostram o mesmo estado e as duas atualizam.
2. Deixe uma aba em segundo plano, mude o estado de um projeto com `enviar` e volte para ela. Esperado: ela
   mostra o estado atual em até 2 s.
3. Pare o servidor, tire todos os projetos do arquivo de configuração e suba de novo. Esperado: o servidor
   recusa a configuração com `nenhum projeto cadastrado: adicione ao menos um [[project]]` e não abre a página
   (regra da feature 001). A mensagem `Nenhum projeto cadastrado.` da página é uma defesa para o caso de o
   `/state` devolver a lista vazia, e por isso é conferida por um teste do `/state` e por um servidor de teste
   com o `Tracker` vazio (research.md, item 11), e não por este passo.
4. Cadastre um projeto com nome longo (mais de 60 caracteres). Esperado: o nome quebra em linhas dentro do
   bloco, os outros blocos não se mexem e a tela rola se for preciso.

## 7. Só observar, só local

1. Procure na página um botão, campo ou link que envie algo. Esperado: não há nenhum.
2. Abra as ferramentas do navegador, aba Rede. Esperado: os únicos pedidos são `GET /`, os arquivos da
   página, um `GET /favicon.ico` que responde `204` e, depois, `GET /state` a cada segundo. Nenhum pedido a outro endereço.
3. Em outra máquina da mesma rede, tente abrir `http://<ip-do-seu-computador>:8765/`. Esperado: a conexão é
   recusada.
4. Com o servidor rodando, procure nos logs e na tela do terminal qualquer prompt, comando, pasta de projeto ou
   texto vindo de evento. Esperado: nada disso aparece.

## 8. Com o Claude Code de verdade

Com os hooks da feature 001 configurados e a página aberta, use o Claude Code numa pasta cadastrada.
Esperado: o bloco do projeto acompanha `trabalhando`, `esperando você` e `parado` ao mesmo tempo que o terminal
do servidor, sem você tocar na página. Com o servidor desligado, o Claude Code continua funcionando sem erro e
sem demora.

## O que este guia cobre que os testes automáticos não cobrem

O `main.js` (criar os elementos, trocar o texto e ligar o `fetch`) não tem teste automático, e as cores, o
contraste e o aviso visível só se conferem olhando. São os passos 4 a 7.
