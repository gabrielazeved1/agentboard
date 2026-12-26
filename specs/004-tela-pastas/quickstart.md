# Quickstart: validar a feature

Guia para provar que a tela de pastas funciona de ponta a ponta. Os formatos estão em [contracts/](./contracts/)
e as regras dos dados em [data-model.md](./data-model.md). Os passos de servidor, eventos de exemplo e conexão
são os do [quickstart da feature 002](../002-browser-state-screen/quickstart.md) e os de "enviar evento" são
os do [quickstart da feature 001](../001-agent-state-tracking/quickstart.md), que continuam valendo.

## Pré-requisitos

- Tudo do quickstart da feature 002 (Python 3.12, `.venv` instalado, Node 22.7 ou mais novo).
- Um navegador atual no mesmo computador, com a janela em 1280×720 ou maior.
- Nenhuma dependência nova (ver [research.md](./research.md), item 1).
- Em `cidadolandia.toml`, **12 projetos** cadastrados, com nomes variados (um deles com mais de 40 letras) e
  `silence_seconds = 10`, para ver "sem sinal" sem esperar.

## 1. Testes, lint e formato

```sh
.venv/bin/pytest
node --test "tests/js/*.test.js"
.venv/bin/ruff check .
.venv/bin/ruff format --check .
```

Esperado: tudo passa, sem avisos. O número de testes de `pytest` cai, porque saem os testes das imagens da
cidade, e o de `node --test` sobe, com os casos de cor e de contagem.

## 2. O pixel art saiu

```sh
ls src/cidadolandia/web
ls art 2>&1
git grep -n -i "pixel\|skyline\|prédio\|cidade em" -- src tests
```

Esperado: a pasta `web` só com `index.html`, `main.js`, `state.js`, `watcher.js` e `screen.css`; `art` não
existe; e nenhuma linha de código ou de teste que fale de pixel art, prédio ou cidade (só a palavra
"Cidadolândia", que é o nome do projeto).

## 3. Os arquivos servidos

```sh
.venv/bin/python -m cidadolandia --config cidadolandia.toml
```

Em outro terminal:

```sh
curl -s -o /dev/null -w "%{http_code} %{content_type}\n" http://127.0.0.1:8765/
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8765/img/working.png
curl -s -o /dev/null -w "%{http_code}\n" -H 'Host: exemplo.com' http://127.0.0.1:8765/
curl -s http://127.0.0.1:8765/state
```

| Esperado |
| --- |
| `200 text/html` para `/` |
| `404` para `/img/working.png`, que não existe mais |
| `400` para o `Host` não local |
| o `/state` no mesmo formato de antes, com `projects`, `name`, `state` e `label` |

## 4. As pastas e as cores

Abra `http://127.0.0.1:8765/` e confira:

1. Aparecem 12 pastas, cada uma com o nome e o selo de estado, sem rolar a página.
2. Nenhum par de pastas tem a mesma cor, e os nomes se leem bem sobre todas.
3. O nome comprido quebra dentro da pasta, sem empurrar as outras.
4. Anote a cor de cada projeto, pare o servidor (Ctrl+C), suba de novo e recarregue a página. As cores são as
   mesmas. Depois troque a ordem de dois `[[project]]` no `cidadolandia.toml`, reinicie e confira que cada
   projeto continua com a sua cor.
   - Nas ferramentas do navegador, aba Aplicativo (Armazenamento), `localStorage` de `127.0.0.1:<porta>`: há uma
     chave só, `cidadolandia.cores`, com `{ "nome": número }` de 12 projetos e nada mais.
   - Acrescente um 13º `[[project]]`, reinicie, e confira que os 12 anteriores não mudaram de cor e que o novo
     usa uma cor já usada. Tire o 13º e confira que o mapa volta a ter 12 nomes.
   - Troque o nome de um projeto, reinicie, e confira que só ele ganhou uma cor nova e que a antiga ficou livre.
5. Não há cenário, personagem, céu nem imagem. Abra as ferramentas do navegador, aba Rede, e confira que só
   `/`, `screen.css`, `state.js`, `watcher.js`, `main.js` e o `/state` são pedidos.

## 4b. O navegador sem armazenamento

1. Apague a chave `cidadolandia.cores`, recarregue, e confira que as 12 pastas voltam a ter cores distintas.
   Elas podem ser diferentes das de antes, e isso é esperado.
2. Abra a página numa janela anônima com o armazenamento de sites bloqueado (ou, no console do navegador, troque
   `localStorage` por algo que lance erro). A tela aparece completa, com 12 cores distintas e sem erro à vista.
3. Escreva um valor inválido na chave (`"lixo"`, `[1,2]`, `{"api": 99}`), recarregue, e confira que a tela
   aparece normal e que o valor ruim foi trocado por um mapa certo.

## 5. O selo, o destaque e a contagem

Com a função `enviar <evento> <sessão>` do quickstart da feature 001:

1. Deixe os projetos em estados variados (trabalhando, esperando você, parado e, esperando 10 s, sem sinal).
2. Confira que cada pasta mostra o selo com o ícone e o texto do estado, e que o selo é igual (fundo branco)
   em pastas de cores diferentes.
3. No topo, confira que cada número bate com as pastas nesse estado, que o estado sem projetos aparece com `0`
   e que a soma dos números é 12.
4. Faça um projeto passar de trabalhando para esperando você. A pasta dele ganha borda grossa e selo escuro, o
   número de "esperando você" sobe, o de "trabalhando" desce, e **nenhuma pasta muda de lugar**.
5. Tire o projeto desse estado e confira que o destaque some.
6. Em "esperando você", confira que a pasta destacada se distingue das outras sem olhar a cor (passo 6).

## 6. Tons de cinza e movimento

1. Ponha o sistema ou o navegador em tons de cinza (nas ferramentas do navegador, "emular deficiência de
   visão: acromatopsia", ou o filtro de cores do sistema).
2. Confira que os quatro estados se distinguem só pelo selo, e que as pastas que esperam se destacam das outras.
3. Nada na página se mexe nem pisca, com ou sem "reduzir movimento" ligado.

## 7. Teclado e leitor de tela

1. Sem usar o mouse, aperte Tab. O foco passa por cada pasta, na ordem da tela, com o anel azul bem visível.
2. Com o foco numa pasta, mude o estado de qualquer projeto (passo 5). O foco continua na mesma pasta.
3. Aperte Enter e espaço numa pasta. Nada acontece.
4. Com um leitor de tela ligado (VoiceOver: Cmd+F5), vá por cada pasta e confira que ele lê o nome e o texto do
   estado, e a palavra "desatualizado" quando for o caso. Os ícones não são lidos.

## 8. Conexão perdida e recuperação

1. Com a página aberta, pare o servidor. Em até 5 s aparece o aviso `Sem conexão com o servidor. Tentando
   reconectar…`, e as pastas e a contagem ficam tracejadas e com "desatualizado".
2. Suba o servidor de novo. Em até 10 s o aviso some, e tudo mostra o estado atual.
3. Abra a página com o servidor desligado. Aparece o aviso, sem pastas inventadas.

## 9. Sem internet e janela estreita

1. Desligue a rede (Wi-Fi e cabo) e recarregue a página. Ela aparece completa.
2. Estreite a janela até uns 320 px de largura. As pastas se reorganizam, sem cortar nem sobrepor nome e selo.
3. Cadastre um único projeto e confira que a tela continua com boa aparência. Tire todos e confira a mensagem
   `Nenhum projeto cadastrado.`

## 10. Só observar e só local

```sh
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8765/
git grep -n -i "<button\|<input\|<form\|<a " -- src/cidadolandia/web
```

Esperado: `405` para o `POST /`, e nenhuma linha no `grep`. Tente abrir a página a partir de outro computador da
rede, e a conexão é recusada.

## Resultado

Quando a implementação estiver pronta, registre aqui a data e o que viu em cada passo, no estilo das
verificações das features 002 e 003.
