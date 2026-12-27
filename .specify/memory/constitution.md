# Agentboard Constitution

## Core Principles

### I. Toda feature tem teste

Toda feature DEVE ter teste automatizado. Uma feature sem teste não está pronta.

### II. Ver é opcional e controlar é opt-in

A tela mostra uma pasta por projeto, com visual limpo e profissional. Ela PODE mostrar os painéis do tmux
dos projetos e, quando o controle for ligado explicitamente, enviar texto e teclas a eles. Todas as regras
abaixo são obrigatórias:

- Ver e controlar são opções separadas e ambas DEVEM vir desligadas por padrão. Ligar o controle NÃO liga
  o ver, e ligar o ver NÃO liga o controle.
- Todo pedido de terminal (ver ou controlar) DEVE levar um token ou um acesso aberto com ele, e o servidor
  DEVE recusar o pedido sem eles, com um deles errado, ou com um acesso vencido ou encerrado.
- O servidor DEVE conferir os cabeçalhos Host e Origin de todo pedido de terminal e recusar o que não vier
  da própria origem local.
- O servidor só DEVE agir em painéis que ele mesmo listou. Qualquer outro alvo DEVE ser recusado.
- Nenhum comando DEVE passar por shell. O tmux DEVE ser chamado com lista de argumentos, e o texto e as
  teclas DEVEM ir como argumentos, nunca montados numa linha de comando.
- O conteúdo de terminal NUNCA DEVE ser gravado em disco nem em log.
- O servidor DEVE seguir o princípio III.

Por quê: um terminal executa o que recebe. Limitar o controle a uma opção explícita, autenticada e restrita
aos painéis conhecidos evita que uma página qualquer ou outro processo da máquina assuma os agentes.

### III. Servidor só local

O servidor DEVE aceitar conexões apenas da própria máquina (127.0.0.1).

### IV. Sem código nem segredos em log

Logs NUNCA DEVEM gravar código nem segredos.

### V. Nada é mesclado sem revisão

Nenhuma mudança DEVE ser mesclada sem a revisão do mantenedor.

## Governance

Esta constituição prevalece sobre as outras práticas do projeto. Só muda com a revisão do
mantenedor. A versão segue SemVer: MAJOR remove ou redefine princípio, MINOR adiciona
princípio, PATCH ajusta texto.

**Version**: 2.0.2 | **Ratified**: 2026-12-25 | **Last Amended**: 2026-12-27
