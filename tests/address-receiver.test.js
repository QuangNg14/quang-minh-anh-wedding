import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';

const source = readFileSync(new URL('../scripts/address-receiver.gs', import.meta.url), 'utf8');

function post(parameter, appendRow, { sheetId = null, lastRow = 1 } = {}) {
  const sheet = { getLastRow: () => lastRow, appendRow };
  const book = { getSheetByName: () => null, getSheets: () => [sheet] };
  return JSON.parse(runInNewContext(`${source}\ndoPost({ parameter });`, {
    parameter,
    LockService: { getScriptLock: () => ({ waitLock() {}, releaseLock() {} }) },
    PropertiesService: { getScriptProperties: () => ({ getProperty: () => sheetId }) },
    SpreadsheetApp: {
      openById: () => book,
      getActiveSpreadsheet: () => book,
    },
    ContentService: { MimeType: { JSON: 'json' }, createTextOutput: text => ({ setMimeType: () => text }) },
  }));
}

test('acknowledges a row with literal guest text and auto-adds headers on an empty sheet', () => {
  const rows = [];
  const result = post(
    { name: '=2+2', address: ' 12 Example St\r\nSample City\r\nCountry ', contact: '=contact' },
    row => rows.push(row),
    { lastRow: 0 },
  );
  assert.equal(result.ok, true);
  assert.deepEqual(Array.from(rows[0]), ['Received', 'Name(s)', 'Mailing Address', 'Preferred Contact']);
  assert.equal(rows[1][1], "'=2+2");
  assert.equal(rows[1][2], "'12 Example St\nSample City\nCountry");
  assert.equal(rows[1][3], "'=contact");
});

test('stores the name-only form submission using the existing Sheets contract', () => {
  const rows = [];
  assert.equal(post({ name: 'Guest', address: 'Not provided' }, row => rows.push(row)).ok, true);
  assert.deepEqual(Array.from(rows[0]).slice(1), ["'Guest", "'Not provided", '']);
});

test('never acknowledges invalid details or a failed write as received', () => {
  assert.equal(post({ name: ' ', address: 'Example' }, assert.fail).ok, false);
  assert.equal(post({ name: 'Guest', address: 'a'.repeat(1501) }, assert.fail).ok, false);
  assert.equal(post({ name: 'Guest', contact: 'a'.repeat(501) }, assert.fail).ok, false);
  assert.throws(() => post({ name: 'Guest', address: 'Example' }, () => { throw Error('write failed'); }), /write failed/);
});
