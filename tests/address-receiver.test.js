import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';

const source = readFileSync(new URL('../scripts/address-receiver.gs', import.meta.url), 'utf8');

function post(parameter, appendRow) {
  return JSON.parse(runInNewContext(`${source}\ndoPost({ parameter });`, {
    parameter,
    PropertiesService: { getScriptProperties: () => ({ getProperty: () => 'fixture' }) },
    SpreadsheetApp: { openById: () => ({ getSheetByName: () => ({ appendRow }) }) },
    ContentService: { MimeType: { JSON: 'json' }, createTextOutput: text => ({ setMimeType: () => text }) },
  }));
}

test('acknowledges a row with literal guest text and the full multiline address', () => {
  let written;
  const result = post({ name: '=2+2', address: ' 12 Example St\nSample City\nCountry ', contact: '=contact' }, row => { written = row; });
  assert.equal(result.ok, true);
  assert.equal(written[1], "'=2+2");
  assert.equal(written[2], "'12 Example St\nSample City\nCountry");
  assert.equal(written[3], "'=contact");
});

test('never acknowledges missing fields or a failed write as received', () => {
  assert.equal(post({ name: ' ', address: 'Example' }, assert.fail).ok, false);
  assert.throws(() => post({ name: 'Guest', address: 'Example' }, () => { throw Error('write failed'); }), /write failed/);
});
