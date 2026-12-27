# Código de terceiros

## xterm.js

Desenha o terminal na página. Copiado para dentro do repositório, sem alterar nenhum byte, e servido
pelo próprio servidor (a página não carrega nada de fora).

- Origem: pacote `@xterm/xterm`, versão 6.0.0, no npm (`npm pack @xterm/xterm@6.0.0`).
- Licença: MIT, com o aviso de copyright em `src/cidadolandia/web/xterm.LICENSE`.
- Os arquivos não foram alterados. Cada um tem o sha256 abaixo, e `tests/test_terminal_files.py` o confere.

| Arquivo no repositório | Arquivo no pacote | sha256 |
| --- | --- | --- |
| `src/cidadolandia/web/xterm.mjs` | `lib/xterm.mjs` | `b336ec65a086c056d4804b3d4c2347da5663d3f23c3f25be866467bd8857ad59` |
| `src/cidadolandia/web/xterm.css` | `css/xterm.css` | `854a7c0fb70e8b1a083c16797ab827299fb18744f5ad34f227b48337e33293c6` |
| `src/cidadolandia/web/xterm.LICENSE` | `LICENSE` | `b569f629d00f2626a8100df2a1798210535621e42164dfd426a6fe5aac7b0ccd` |

O repositório não tem `package.json` nem `node_modules`: o pacote só foi baixado para copiar esses três arquivos.
