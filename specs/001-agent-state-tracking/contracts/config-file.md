# Contrato: arquivo de configuração

Arquivo TOML mantido pelo usuário. É lido uma vez, na partida. Para mudar algo, reinicie o servidor.

- **Caminho**: `--config <arquivo>`. Padrão: `cidadolandia.toml` na pasta onde o servidor é iniciado.
- **No git**: `cidadolandia.toml` fica fora (tem caminhos da máquina). O repositório traz
  `cidadolandia.example.toml`.

## Formato

```toml
[server]
port = 8765              # opcional, padrão 8765

[tracking]
silence_seconds = 300    # opcional, padrão 300 (5 minutos): sem eventos por esse tempo → sem sinal

[[project]]
name = "cidadolandia"
path = "~/projects/portfolio/cidadolandia"

[[project]]
name = "outro-projeto"
path = "~/projects/outro-projeto"
```

## Regras

| Regra | Se não cumprida |
| --- | --- |
| ao menos um `[[project]]` | o servidor não sobe e diz o que falta |
| cada projeto tem `name` (não vazio) e `path` | idem, com o número do projeto no arquivo |
| `name` único | idem, com o nome repetido |
| `path` único, depois de expandir `~` e resolver o caminho | idem, com o caminho repetido |
| `path` é uma pasta que existe | idem, com o caminho |
| `port` entre 1 e 65535, `silence_seconds` maior que 0 | idem, com o valor |

O endereço `127.0.0.1` não é configurável (constituição, princípio III). Mensagens de erro em português,
sem imprimir mais do que o necessário do arquivo.
