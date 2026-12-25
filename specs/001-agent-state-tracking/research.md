# Research: Estado dos agentes por projeto

Fonte dos fatos sobre hooks: documentação dos hooks do Claude Code (`code.claude.com/docs/en/hooks`),
consultada em 2026-12-25.

## 1. Como os eventos chegam

- **Decisão**: hook do tipo `http`, que faz `POST` do JSON do evento para `http://127.0.0.1:<porta>/events`.
- **Motivo**: não roda comando de shell em cada evento, e a documentação diz que falha de conexão,
  status não-2xx e timeout não bloqueiam o Claude Code por padrão.
- **Alternativa descartada**: hook `command` com `curl`. Executa um processo por evento e precisa de
  `|| true` para não falhar.

## 2. Servidor desligado ou lento não pode afetar o Claude Code

- **Decisão**:
  - Não usar `onFailure: "block"`. O padrão já não bloqueia.
  - Pôr `timeout` curto em cada hook (2 s, e 1 s em `SessionEnd`). O padrão da documentação é 600 s,
    o que deixaria um servidor travado atrasando o Claude Code.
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

Dois pontos que a documentação não deixa claros e que o quickstart confere:

1. O hook `http` aceita uma URL `http://127.0.0.1:...` (os exemplos da documentação usam `https`).
   Se o sandbox do Bash estiver ligado, pode ser preciso liberar o host em
   `sandbox.network.allowedDomains`.
2. Quais eventos aparecem quando o Claude faz uma pergunta ao usuário (item 3).
