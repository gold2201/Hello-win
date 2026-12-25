import assert from 'node:assert/strict';
import { test } from 'node:test';
import { winTier, winningCellsFrom } from './slot.js';

test('горизонтальная и вертикальная комбинации', () => {
  const { cells, maxLength } = winningCellsFrom([
    { direction: 'horizontal', index: 1, start_index: 1, length: 2 },
    { direction: 'vertical', index: 3, start_index: 0, length: 4 },
  ]);
  assert.deepEqual([...cells].sort((a, b) => a - b), [3, 5, 6, 7, 11, 15]);
  assert.equal(maxLength, 4);
});

test('winTier', () => {
  assert.equal(winTier(4, 5), 'lessWin');
  assert.equal(winTier(10, 5), 'middleWin');
  assert.equal(winTier(11, 5), 'bigWin');
});
