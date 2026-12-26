# Data Model: Tela de estado no navegador

Esta feature não guarda nada. Não há arquivo, banco nem estado novo no servidor: tudo vem do `Tracker`
da feature 001. O que existe aqui é o formato do que o servidor devolve e o que a página guarda na
memória da aba.

## ProjectSnapshot (servidor → página)

Uma entrada por projeto cadastrado, montada por `snapshot.py` a cada `GET /state` a partir de
`Tracker.project_states()`. Não é guardada.

| Campo | Regra |
| --- | --- |
| `name` | nome do projeto, como no arquivo de configuração. É a identidade do bloco. |
| `state` | `working`, `waiting`, `stopped` ou `no_signal`. O mesmo valor do `ProjectState` da feature 001. |
| `label` | texto em português do estado, o mesmo do terminal (`LABELS` em `display.py`). |

Não saem do servidor: pasta do projeto, sessões, identificadores, horários, nem qualquer campo de evento
(FR-017). A lista segue a ordem do arquivo de configuração e tem sempre todos os projetos cadastrados, mesmo
parados.

Formato completo em [contracts/state-endpoint.md](./contracts/state-endpoint.md).

## Block (na página)

O que a página mostra para cada projeto. Vive só no DOM da aba, identificado pelo `name`.

| Campo | Origem | Regra |
| --- | --- | --- |
| `name` | `ProjectSnapshot.name` | texto do bloco, inserido como texto puro (nunca como HTML) |
| `state` | `ProjectSnapshot.state` | decide a cor. Se não for um dos quatro valores, o bloco usa `unknown`. |
| `label` | `ProjectSnapshot.label` | texto do estado dentro do bloco. Para `unknown`, a página usa "desconhecido". |
| `stale` | `Connection` | verdadeiro quando a conexão está perdida. O bloco fica marcado como desatualizado. |

Regras:

- Um bloco por `name`. Dois nomes iguais não acontecem, porque a feature 001 recusa o cadastro duplicado.
- Só o bloco cujo `state` (ou `label`) mudou é alterado no DOM (FR-008). A marca `stale` é a exceção: muda em
  todos os blocos de uma vez, porque vale para a tela inteira.
- Blocos aparecem na ordem recebida. Se o servidor reiniciar com outra lista, blocos novos entram, os que sumiram
  saem e a ordem acompanha a nova lista.

## Connection (na página)

A situação da tela em relação ao servidor. Uma só por aba.

| Valor | Quando | O que a tela mostra |
| --- | --- | --- |
| `connecting` | desde que a página abre até a primeira consulta terminar | "Conectando ao servidor…", sem blocos |
| `connected` | a última consulta funcionou | blocos com o estado atual, sem aviso |
| `lost` | a última consulta falhou (erro de rede, mais de 2 s, status diferente de 200 ou corpo fora do formato) | aviso de conexão perdida e blocos marcados como desatualizados |

Transições:

| De | Evento | Para |
| --- | --- | --- |
| `connecting` | consulta boa | `connected` |
| `connecting` | consulta falhou | `lost` |
| `connected` | consulta falhou | `lost` |
| `lost` | consulta boa | `connected` |
| `lost` | consulta falhou | `lost` (segue tentando a cada 1 s) |

A spec chama de "reconectando" o período em que a tela está perdida e tentando de novo. Para quem olha é a mesma
situação de `lost`: o aviso continua à vista até uma consulta funcionar. Por isso não é um valor à parte.

## Estados mostrados

Os quatro da feature 001, mais `unknown` só para o caso defensivo.

| `state` | Rótulo | Cor de fundo |
| --- | --- | --- |
| `working` | trabalhando | azul |
| `waiting` | esperando você | âmbar |
| `stopped` | parado | verde |
| `no_signal` | sem sinal | cinza escuro |
| `unknown` | desconhecido | cinza muito escuro |

Cores exatas e contraste em [contracts/screen.md](./contracts/screen.md).
