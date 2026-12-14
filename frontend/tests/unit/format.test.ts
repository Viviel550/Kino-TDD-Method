// UC1 (frontend): formatowanie danych seansu do wyświetlenia
import { expect, it } from 'vitest';
import { formatTime, formatPrice, formatDuration } from '../../src/lib/format';

it('pokazuje godzinę seansu w czasie kina (Europa/Warszawa)', () => {
  // zimą Polska to UTC+1, więc 18:00 UTC to 19:00 w kinie
  expect(formatTime('2026-12-15T18:00:00Z')).toBe('19:00');
});

it('pokazuje cenę w złotych z groszy', () => {
  expect(formatPrice(2599)).toBe('25,99\u00a0zł');
});

it('uwzględnia czas letni (UTC+2)', () => {
  expect(formatTime('2026-07-15T18:00:00Z')).toBe('20:00');
});

it('pokazuje czas trwania w minutach', () => {
  expect(formatDuration(98)).toBe('98\u00a0min');
});
