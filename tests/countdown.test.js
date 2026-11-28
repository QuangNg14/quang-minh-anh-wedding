import { test } from 'node:test';
import assert from 'node:assert/strict';
import { getCountdown } from '../js/countdown.js';
import { WEDDING_START, VENUE_UTC_OFFSET_MINUTES } from '../js/config.js';

const target = Date.parse(WEDDING_START);
const at = (iso) => getCountdown(Date.parse(iso), target, VENUE_UTC_OFFSET_MINUTES);

test('wedding starts at midnight Hà Nội, which is 17:00 UTC the day before', () => {
  assert.equal(target, Date.UTC(2027, 11, 18, 17, 0, 0));
});

test('splits the remaining time into days, hours, minutes and seconds', () => {
  assert.deepEqual(at('2027-12-17T21:56:56+07:00'), { state: 'before', days: 1, hours: 2, minutes: 3, seconds: 4 });
  assert.deepEqual(at('2026-11-28T00:00:00+07:00'), { state: 'before', days: 386, hours: 0, minutes: 0, seconds: 0 });
});

test('never shows zero before the moment arrives', () => {
  assert.deepEqual(getCountdown(target - 1, target, VENUE_UTC_OFFSET_MINUTES), { state: 'before', days: 0, hours: 0, minutes: 0, seconds: 1 });
});

test('the whole wedding day in Hà Nội is "today"', () => {
  assert.deepEqual(at('2027-12-19T00:00:00+07:00'), { state: 'today' });
  assert.deepEqual(at('2027-12-19T23:59:59+07:00'), { state: 'today' });
});

test('after midnight Hà Nội the wedding is in the past', () => {
  assert.deepEqual(at('2027-12-20T00:00:00+07:00'), { state: 'after', daysSince: 1 });
  assert.deepEqual(at('2028-12-19T12:00:00+07:00'), { state: 'after', daysSince: 366 });
});

test('a guest in New York sees the Hà Nội moment, not their local midnight', () => {
  // 23:00 on 18 Dec in Hà Nội is 11:00 the same day in New York.
  assert.deepEqual(at('2027-12-18T11:00:00-05:00'), { state: 'before', days: 0, hours: 1, minutes: 0, seconds: 0 });
  // 18 Dec evening in New York is already the wedding day in Hà Nội.
  assert.deepEqual(at('2027-12-18T23:30:00-05:00'), { state: 'today' });
  // 19 Dec evening in New York is already 20 Dec in Hà Nội.
  assert.deepEqual(at('2027-12-19T20:00:00-05:00'), { state: 'after', daysSince: 1 });
});
