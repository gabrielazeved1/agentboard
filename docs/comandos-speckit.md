# Comandos do Spec Kit

Em algumas versões os comandos aparecem com hífen, como `/speckit-constitution`.
Revise o resultado de cada um antes de rodar o próximo.

## 1. Constitution (uma vez)

```
/speckit.constitution Toda feature tem teste. O servidor só age em terminal com o controle
ligado de propósito, e nunca por conta própria. O servidor só aceita conexões da própria máquina.
Não grave código nem segredos em log. Nada é mesclado sem minha revisão.
Seja curto e não acrescente princípios que eu não pedi.
```

## 2. Primeira feature (fase 2 do plano, depois do exercício de hooks)

```
/speckit.specify Quero saber o estado dos agentes de cada projeto sem alternar
entre terminais. O sistema recebe os eventos dos hooks do Claude Code e guarda
o estado de cada projeto cadastrado (nome e pasta): trabalhando, esperando você,
parado ou sem sinal. Várias sessões podem existir no mesmo projeto; se alguma
espera por mim, o projeto aparece como esperando. Sessões em worktrees contam no
mesmo projeto. Sem eventos por um tempo, uma sessão ativa vira sem sinal.
Eventos de pastas não cadastradas são ignorados. Nesta feature não há tela
gráfica; o estado aparece no terminal.
```

Depois:

```
/speckit.clarify
```

```
/speckit.plan Python. Recebe os eventos por HTTP em 127.0.0.1.
Estado em memória. Poucas dependências. Testes automatizados usando exemplos
de eventos sem código nem segredos.
```

```
/speckit.tasks
/speckit.analyze
/speckit.implement somente a primeira fase. Pare ao terminar.
/speckit.converge
```

Rode um de cada vez. O `converge` é só no fim, depois de todas as fases.
