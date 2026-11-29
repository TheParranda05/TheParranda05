const { test } = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');

function harness() {
  const elements = new Map();
  function element(id) {
    if (!elements.has(id)) elements.set(id, {
      value: '', textContent: '', disabled: false, handlers: {},
      classList: { add() {}, remove() {} },
      addEventListener(name, callback) { this.handlers[name] = callback; },
      reset() {},
    });
    return elements.get(id);
  }
  const context = vm.createContext({
    document: { getElementById: element, addEventListener() {} },
    Intl, setTimeout() {}, clearTimeout() {},
  });
  const code = fs.readFileSync(path.join(__dirname, '../rghwallet/static/app.js'), 'utf8');
  vm.runInContext(code.replace(/boot\(\);\s*$/, ''), context);
  vm.runInContext(`state.overview = { balance: { asset: '1000000' } };
    var calls = []; api = async (url, options) => { calls.push({url, options}); return {txid: 'test'}; };
    refresh = async () => {};`, context);
  element('to').value = 'B'.repeat(34);
  element('amount').value = '100';
  return { element, run: (code) => vm.runInContext(code, context) };
}

test('editing a reviewed transfer requires another review', async () => {
  const h = harness(); h.run('showConfirm()');
  h.element('amount').value = '200';
  h.element('send-form').handlers.input();
  await h.run('confirmSend()');
  assert.equal(h.run('calls.length'), 0);
});

test('submission uses exactly the reviewed transfer', async () => {
  const h = harness(); h.element('comment').value = 'reviewed';
  h.run('showConfirm()');
  h.element('amount').value = '900'; // Programmatic update without an input event.
  h.element('comment').value = 'changed';
  await h.run('confirmSend()');
  const payload = JSON.parse(h.run('calls[0].options.body'));
  assert.deepEqual(payload, {to: 'B'.repeat(34), amount: 100, comment: 'reviewed'});
});

test('unsafe integers cannot be reviewed', () => {
  const h = harness(); h.element('amount').value = '9007199254740993';
  h.run('showConfirm()');
  assert.equal(h.run('state.confirming'), false);
});
