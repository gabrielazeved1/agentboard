const MIN_FONT_SIZE = 11;
const MAX_FONT_SIZE = 22;
// proporções de uma fonte monoespaçada comum, um pouco folgadas para o terminal nunca passar da área
const CELL_WIDTH_RATIO = 0.62;
const CELL_HEIGHT_RATIO = 1.25;

// o maior tamanho de letra em que as colunas e as linhas da sessão cabem na área, sem sair do limite
export function fontSizeToFit({ columns, rows, width, height }) {
  const byWidth = width / (columns * CELL_WIDTH_RATIO);
  const byHeight = height / (rows * CELL_HEIGHT_RATIO);
  const size = Math.floor(Math.min(byWidth, byHeight));
  return Math.min(MAX_FONT_SIZE, Math.max(MIN_FONT_SIZE, size));
}
