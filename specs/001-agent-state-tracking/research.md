# Research: Estado dos agentes por projeto

Fonte dos fatos sobre hooks: documentação dos hooks do Claude Code (`code.claude.com/docs/en/hooks`),
consultada em 2026-12-25.

## 1. Como os eventos chegam

- **Decisão**: hook do tipo `command` que roda `curl` para fazer `POST` do JSON do evento (lido da
  entrada padrão) para `http://127.0.0.1:<porta>/events`, com `-m 2` e `|| true`. O comando completo
  está em [contracts/events-endpoint.md](./contracts/events-endpoint.md).
- **Motivo**: o `|| true` faz o hook terminar sempre com sucesso, então o Claude Code não mostra aviso
  nenhum quando o servidor está desligado. O `-m 2` limita a espera quando ele está travado. Medido em
  2026-12-25: servidor desligado, 0,05 s; servidor travado, 2,06 s; nos dois casos código de saída 0 e
  nenhuma saída. O comando é fixo e nosso, não executa nada vindo do agente (constituição, princípio II).
- **Alternativa descartada**: hook do tipo `http`, que era a escolha da primeira versão do plano.
  Fatos: a documentação diz que falha de conexão não bloqueia o Claude Code, e o teste real confirmou
  (o Claude respondeu normalmente, em 0 s). Mas, com o servidor desligado, o Claude Code mostrou a
  cada evento um aviso `hook failed: connect ECONNREFUSED 127.0.0.1:8765`. Não bloqueia, só faz barulho,
  e o hook `http` não tem como engolir o erro. Num `settings.json` global o aviso apareceria em todo
  projeto, cadastrado ou não, sempre que o servidor estivesse desligado. Custo da troca: um processo
  `curl` por evento.

## 2. Servidor desligado ou lento não pode afetar o Claude Code

- **Decisão**:
  - O hook termina sempre com código 0 (`|| true`), então uma falha nunca bloqueia nem é mostrada.
  - Dois limites de tempo: `curl -m 2` (`-m 1` em `SessionEnd`) e, como segunda barreira, o `timeout`
    do hook (3 s, e 2 s em `SessionEnd`). O padrão da documentação é 600 s, o que deixaria um
    servidor travado atrasando o Claude Code.
  - O servidor responde `204` sem corpo. A documentação diz que 2xx com corpo JSON é lido como
    decisão do hook (por exemplo `permissionDecision`), e a cidade não pode dar nenhuma.
  - O tratamento de um evento não faz I/O de rede nem de disco além de consultar poucos arquivos
    `.git` (item 6).
- **Alternativa descartada**: tentar de novo ou enfileirar eventos quando o servidor cai. Complica sem
  ganho, porque o próximo evento corrige o estado.

## 3. Quais eventos assinar e como viram estado

| Evento do hook | Efeito na sessão |
| --- | --- |
| `SessionStart` | cria a sessão como parado |
| `UserPromptSubmit`, `PreToolUse`, `PostToolUse` | trabalhando |
| `PermissionRequest` | esperando você |
| `Notification` com `notification_type` = `permission_prompt` ou `elicitation_dialog` | esperando você |
| `Stop` | parado |
| `SessionEnd` | remove a sessão |
| qualquer outro evento ou tipo | ignorado, sem efeito |

- **Motivo**: `PostToolUse` tira a sessão de "esperando você" quando a permissão é dada.
  `PermissionRequest` avisa na hora, e `Notification` cobre pedidos que ele não cobre (formulários de
  servidores MCP). Quanto menos eventos, menos tráfego.
- **A verificar na prática** (quickstart, passo 6): se a pergunta que o Claude faz ao usuário gera
  `PermissionRequest` ou `Notification`. Se não gerar, entra o tipo de notificação que faltar.
- **Risco aceito**: uma `Notification` de permissão que chegue depois da resposta do usuário pode marcar
  "esperando você" por engano até o próximo evento. A documentação diz que ela só dispara se o prompt
  ainda estiver esperando, então o caso é raro.

## 4. O que ler de cada evento

- **Decisão**: ler só `session_id`, `cwd`, `hook_event_name` e `notification_type`. O resto do corpo
  (prompt, `tool_input`, `last_assistant_message`, caminho do transcript) é descartado sem ser lido
  nem guardado.
- **Motivo**: princípio IV e FR-012. Os eventos reais trazem comandos e textos de prompt.
- **Erros de validação**: o FastAPI por padrão devolve no erro 422 o corpo recebido. Um tratador
  próprio devolve uma mensagem fixa sem repetir o que veio.

## 5. Só aceitar conexões locais

- **Decisão**: ligar em `127.0.0.1` (fixo no código, só a porta é configurável) e adicionar o
  `TrustedHostMiddleware` do Starlette com `127.0.0.1` e `localhost`.
- **Motivo**: o bind já impede acesso de outras máquinas. O filtro de `Host` impede que uma página web
  aberta no navegador consiga, por DNS rebinding, enviar eventos falsos. Vem com o Starlette, sem
  dependência nova.
- **Alternativa descartada**: token de autenticação nos hooks. Mais configuração para um risco que só
  muda o que aparece na tela.

## 6. Reconhecer worktrees

- **Decisão**: candidatos a pasta do projeto = `cwd` e, se `cwd` estiver numa worktree, a raiz do
  repositório principal. A worktree é reconhecida subindo as pastas a partir de `cwd` até achar `.git`:
  se for um arquivo, ele contém `gitdir: <repo>/.git/worktrees/<nome>`, e a raiz do repositório principal
  é a pasta que contém esse `.git`. O projeto escolhido é o cadastrado de caminho mais longo que contém
  algum candidato.
- **Motivo**: cobre worktrees fora da pasta do projeto, subpastas, e projetos aninhados (spec,
  Edge Cases), sem rodar `git`. Rodar `git` seria executar comandos, e a cidade só observa.
- **Só para sessões desconhecidas**: depois do primeiro evento a sessão fica presa ao projeto, então
  mudar de pasta (inclusive para fora de qualquer projeto) não solta a sessão nem a deixa presa em
  trabalhando.
- **Sem cache**: guardar pastas já vistas guardaria também pastas não cadastradas, e FR-010 diz que nada
  sobre elas é guardado. O custo é poucas consultas de arquivo por evento.
- **Limite**: repositórios criados com `--separate-git-dir` ou submódulos usam outro formato de `.git`
  e não são reconhecidos como worktree.

## 7. Configuração

- **Decisão**: arquivo TOML lido uma vez na partida, com `tomllib` da biblioteca padrão. Caminho por
  `--config`, padrão `cidadolandia.toml` na pasta atual. O arquivo real fica no `.gitignore`, porque
  tem caminhos da máquina, e o repositório traz `cidadolandia.example.toml`.
- **Validação na partida**: nome ou pasta repetidos, pasta que não existe e campos faltando recusam a
  partida com mensagem clara (spec, Edge Cases).
- **Alternativas descartadas**: YAML ou JSON (exigem biblioteca ou são piores de editar à mão) e recarregar
  o arquivo sem reiniciar (mais código, e o cadastro muda raramente).

## 8. Mostrar no terminal

- **Decisão**: o próprio servidor redesenha a tabela a cada 1 s (limpa a tela com sequências ANSI e
  imprime), numa tarefa iniciada com o app. O texto é gerado por uma função pura, `render(...)`.
  O Uvicorn roda com `log_level="warning"` e `access_log=False`, para os logs dele não bagunçarem a tela.
- **Motivo**: um processo só, sem biblioteca de terminal. Redesenhar por tempo, e não só quando um
  evento chega, é o que faz "sem sinal" aparecer sozinho.
- **Alternativas descartadas**: `rich` ou `textual` (dependência nova para uma tabela de poucas
  linhas) e um comando separado que consulta o servidor (precisaria de mais um endpoint).
- **Falha da tela**: uma exceção ao desenhar é registrada (sem conteúdo de evento) e a tarefa segue. Ela
  não derruba o servidor.
- **Escrita fora do laço de eventos**: o texto é escrito com `asyncio.to_thread`. Se o terminal travar a
  saída, só a tarefa da tela espera, e o servidor segue respondendo aos hooks dentro do timeout.

## 9. Sem sinal é calculado, não guardado

- **Decisão**: cada sessão guarda o estado e o horário do último evento. Ao montar a tela, uma sessão
  trabalhando ou esperando cujo último evento é mais velho que o limite conta como sem sinal. Um novo
  evento atualiza o horário e o estado. O tempo vem de uma função de relógio recebida pelo `Tracker`
  (padrão `time.monotonic`).
- **Motivo**: não precisa de temporizador por sessão, e os testes avançam o relógio sem esperar.
- **Limite conhecido**: uma sessão cujo terminal foi fechado sem `SessionEnd` fica sem sinal para sempre,
  e o projeto dela mostra sem sinal até o servidor reiniciar. A spec não define quando uma sessão sem sinal
  é esquecida. Fica como decisão para uma próxima versão da spec.

## 10. Dependências

| Dependência | Onde | Justificativa | Situação |
| --- | --- | --- | --- |
| `fastapi` | execução | você pediu | aprovada |
| `uvicorn` (sem extras) | execução | você pediu | aprovada |
| `pytest` | desenvolvimento | você pediu | aprovada |
| `ruff` | desenvolvimento | você pediu | aprovada |
| `httpx2` | desenvolvimento | o `TestClient` do FastAPI não funciona sem ele, e o Starlette considera o `httpx` obsoleto nele | aprovada |
| `setuptools` | só de build | backend de build do `pyproject.toml`, baixado pelo `pip` e que não entra na execução | aprovada |

- **Por que o `httpx2`** (aprovado no lugar do `httpx`, que o Starlette marca como obsoleto no `TestClient`): sem ele, os testes do endpoint teriam de subir um Uvicorn de verdade e usar
  `urllib`, o que é mais lento e dá mais código. O `Pydantic` e o `Starlette` já vêm com o FastAPI.
- **Ambiente**: `venv` e `pip` com `pyproject.toml`. Não adiciono gerenciador de pacotes.

## 11. A verificar com o Claude Code de verdade

Resultados do teste real, feito em 2026-12-25 com o hook `http` da primeira versão do plano:

1. **Confirmado**: o hook `http` aceitou `http://127.0.0.1:8765`, e a tabela mudou de `parado` para
   `trabalhando` e de volta.
2. **Confirmado**: a pergunta que o Claude faz ao usuário aparece como `esperando você`, sem evento
   novo a tratar.
3. **Achado que mudou o plano**: com o servidor desligado, o hook `http` mostra um aviso por evento
   (`hook failed: connect ECONNREFUSED`), sem bloquear. Por isso o item 1 passou a usar `curl` com
   `|| true`.
4. **Confirmado**: com o servidor travado (`kill -STOP`) e o hook `http` com `timeout: 2`, o Claude Code
   esperou 2 s, mostrou `hook timed out after 2s` e respondeu normalmente (4 s no total, contra os 600 s
   do padrão). Não bloqueou, mas também mostrou um aviso.
5. **Não exercitado**: o pedido de permissão ao vivo (`PermissionRequest`), porque a sessão de teste
   libera as ações sem perguntar. Fica coberto pelos testes automáticos.

Repetido em 2026-12-25 com o hook de comando (`curl`), em três terminais (servidor, Claude Code e
controle), todos com o resultado esperado, segundo o relato do usuário:

6. **Confirmado**: servidor ligado, a tabela mudou para `trabalhando` e voltou a `parado`.
7. **Confirmado**: servidor desligado, o Claude Code respondeu normalmente, sem aviso de hook falhou e
   sem demora.
8. **Confirmado**: servidor travado (`kill -STOP`), o Claude Code respondeu com atraso curto e sem aviso.
9. **Confirmado**: depois do `kill -CONT`, a tabela voltou a acompanhar os eventos sozinha.

Os tempos exatos do teste 8 não foram medidos no Claude Code. O que está medido é o comando isolado
(item 1: 2,06 s com o servidor travado).

### Verificações ainda abertas (revisão depois do merge)

- **Vazamento no Claude Code real (quickstart, passo 6.6)**: não há resultado registrado por quem fez o
  teste. O que está verificado: os testes automáticos (`tests/test_privacy.py`) e o servidor real com
  `curl`, em duas execuções em 2026-12-25, com zero ocorrências do texto marcador na saída do servidor.
- **Limite de 2 s (SC-006)**: o comando isolado levou 2,06 s com o servidor travado. Os cerca de 60 ms a
  mais são a partida do processo `curl`. A spec diz "por mais de 2 segundos". Decidir se a spec aceita
  "cerca de 2 segundos" ou se o `-m` diminui.
- **Atraso acumulado**: cada chamada de ferramenta dispara dois eventos (`PreToolUse` e `PostToolUse`),
  então, com o servidor travado, o atraso por ferramenta pode chegar a cerca de 4 s. O limite de 2 s é
  por evento.
