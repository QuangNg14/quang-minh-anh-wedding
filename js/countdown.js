const SECOND = 1000;
const MINUTE = 60 * SECOND;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;

// Calendar day number in a fixed-offset time zone, independent of the device's zone.
export function dayNumber(ms, utcOffsetMinutes) {
  return Math.floor((ms + utcOffsetMinutes * MINUTE) / DAY);
}

/**
 * @returns {{ state: 'before', days: number, hours: number, minutes: number, seconds: number }
 *   | { state: 'today' }
 *   | { state: 'after', daysSince: number }}
 */
export function getCountdown(nowMs, targetMs, utcOffsetMinutes) {
  if (nowMs < targetMs) {
    // Round up so the last second reads 00:00:01, never 00:00:00 before the moment.
    const total = Math.ceil((targetMs - nowMs) / SECOND) * SECOND;
    return {
      state: 'before',
      days: Math.floor(total / DAY),
      hours: Math.floor((total % DAY) / HOUR),
      minutes: Math.floor((total % HOUR) / MINUTE),
      seconds: Math.floor((total % MINUTE) / SECOND),
    };
  }
  const daysSince = dayNumber(nowMs, utcOffsetMinutes) - dayNumber(targetMs, utcOffsetMinutes);
  return daysSince === 0 ? { state: 'today' } : { state: 'after', daysSince };
}
