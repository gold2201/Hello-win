/** Чистые функции слота (тестируются через `npm test`). */

export const GRID = 4;

/** Индексы выигрышных ячеек плоского поля 4x4 (row * 4 + col) по комбинациям с сервера. */
export function winningCellsFrom(combinations = []) {
  const cells = new Set();
  let maxLength = 0;
  for (const combo of combinations) {
    maxLength = Math.max(maxLength, combo.length);
    for (let i = 0; i < combo.length; i += 1) {
      cells.add(
        combo.direction === 'horizontal'
          ? combo.index * GRID + combo.start_index + i
          : (combo.start_index + i) * GRID + combo.index,
      );
    }
  }
  return { cells, maxLength };
}

/** Какой набор звуков играть: меньше ставки / до x2 / крупный выигрыш. */
export function winTier(winAmount, bet) {
  if (winAmount < bet) return 'lessWin';
  if (winAmount <= bet * 2) return 'middleWin';
  return 'bigWin';
}
