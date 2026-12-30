const test = require('node:test');
const assert = require('node:assert');
const {validateItem} = require('../static/validate.js');

test('trims and accepts a valid item', () => {
  assert.deepStrictEqual(validateItem('  Blue widget ', '3').item, {name: 'Blue widget', quantity: 3});
});

test('rejects invalid input', () => {
  assert.ok(validateItem('   ', '1').error);
  for (const q of ['', '0', '-1', '1.5', '1e3', 'abc', '9007199254740992']) {
    assert.ok(validateItem('Widget', q).error, q);
  }
});
