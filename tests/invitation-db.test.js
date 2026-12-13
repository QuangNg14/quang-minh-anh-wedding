import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import { test } from 'node:test';
import worker from '../receiver/worker.js';

function request(fields) {
  const body = new FormData();
  for (const [k, v] of Object.entries(fields)) body.set(k, v);
  return new Request('https://wedding.example/invitations', {
    method: 'POST', headers: { Origin: 'https://quangng14.github.io' }, body,
  });
}

test('stores the name in SQLite with either, both or neither optional detail', async () => {
  const db = new DatabaseSync(':memory:');
  try {
    db.exec(readFileSync(new URL('../receiver/schema.sql', import.meta.url), 'utf8'));
    const env = { DB: { prepare: sql => ({ bind: (...args) => ({
      run: () => ({ success: db.prepare(sql).run(...args).changes === 1 }),
    }) }) } };
    const address = '12 Sample St\nCountry', contact = 'Chat: sample';
    for (const fields of [{ address, contact }, { address }, { address: ' ', contact }, {}]) {
      const response = await worker.fetch(request({ name: ' Sample household ', ...fields }), env);
      assert.equal(response.status, 201);
      assert.deepEqual(await response.json(), { ok: true });
    }
    const rows = db.prepare('SELECT * FROM invitations ORDER BY id').all();
    assert.deepEqual(rows.map(r => [r.name, r.mailing_address, r.preferred_contact]), [
      ['Sample household', address, contact], ['Sample household', address, null],
      ['Sample household', '', contact], ['Sample household', '', null],
    ]);
  } finally { db.close(); }
});

test('rejects invalid details and does not expose a guest list', async () => {
  for (const fields of [{ name: ' ', address: 'Example' }, { name: 'Guest', address: 'a'.repeat(1501) }, { name: 'Guest', contact: 'a'.repeat(501) }]) {
    assert.equal((await worker.fetch(request(fields), {})).status, 422);
  }
  assert.equal((await worker.fetch(new Request('https://wedding.example/invitations'), {})).status, 405);
  const unapproved = request({ name: 'Test', address: 'Test address' });
  unapproved.headers.set('Origin', 'https://other.example');
  assert.equal((await worker.fetch(unapproved, {})).status, 403);
});
