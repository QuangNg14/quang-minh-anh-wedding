import { test } from 'node:test';
import assert from 'node:assert/strict';
import { getCountdown } from '../js/countdown.js';
import { WEDDING_START, VENUE_UTC_OFFSET_MINUTES } from '../js/config.js';

const target = Date.parse(WEDDING_START);
const at = (iso) => getCountdown(Date.parse(iso), target, VENUE_UTC_OFFSET_MINUTES);

test('vows start at 16:00 Hanoi time, which is 09:00 UTC', () => {
  assert.equal(target, Date.UTC(2027, 11, 19, 9, 0, 0));
});

test('splits the remaining time into days, hours, minutes and seconds', () => {
  assert.deepEqual(at('2027-12-18T13:56:56+07:00'), { state: 'before', days: 1, hours: 2, minutes: 3, seconds: 4 });
  assert.deepEqual(at('2026-11-28T00:00:00+07:00'), { state: 'before', days: 386, hours: 16, minutes: 0, seconds: 0 });
});

test('never shows zero before the moment arrives', () => {
  assert.deepEqual(getCountdown(target - 1, target, VENUE_UTC_OFFSET_MINUTES), { state: 'before', days: 0, hours: 0, minutes: 0, seconds: 1 });
});

test('the countdown continues until vows and then celebrates until midnight', () => {
  assert.deepEqual(at('2027-12-19T00:00:00+07:00'), { state: 'before', days: 0, hours: 16, minutes: 0, seconds: 0 });
  assert.deepEqual(at('2027-12-19T16:00:00+07:00'), { state: 'today' });
  assert.deepEqual(at('2027-12-19T23:59:59+07:00'), { state: 'today' });
});

test('after midnight Hanoi time the wedding is in the past', () => {
  assert.deepEqual(at('2027-12-20T00:00:00+07:00'), { state: 'after', daysSince: 1 });
  assert.deepEqual(at('2028-12-19T12:00:00+07:00'), { state: 'after', daysSince: 366 });
});

test('a guest in New York sees the Hanoi moment, not their local midnight', () => {
  assert.deepEqual(at('2027-12-19T03:00:00-05:00'), { state: 'before', days: 0, hours: 1, minutes: 0, seconds: 0 });
  assert.deepEqual(at('2027-12-19T04:30:00-05:00'), { state: 'today' });
  assert.deepEqual(at('2027-12-19T20:00:00-05:00'), { state: 'after', daysSince: 1 });
});
