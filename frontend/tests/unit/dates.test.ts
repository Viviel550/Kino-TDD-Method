import { describe, expect, it } from 'vitest';
import { addDays, cinemaToday, parseDateParam } from '../../src/lib/dates';

describe('cinemaToday', () => {
  it('liczy dzień w czasie kina, a nie w UTC', () => {
    // 23:30 UTC to już 00:30 następnego dnia w Warszawie
    expect(cinemaToday(new Date('2026-12-14T23:30:00Z'))).toBe('2026-12-15');
  });

  it('w ciągu dnia zwraca ten sam dzień', () => {
    expect(cinemaToday(new Date('2026-12-15T12:00:00Z'))).toBe('2026-12-15');
  });
});

describe('addDays', () => {
  it('przechodzi przez granicę miesiąca i roku', () => {
    expect(addDays('2026-12-31', 1)).toBe('2027-01-01');
  });
});

describe('parseDateParam', () => {
  const today = '2026-12-15';

  it('przyjmuje poprawną datę', () => {
    expect(parseDateParam('2026-12-20', today)).toBe('2026-12-20');
  });

  it.each([null, '', 'jutro', '20-12-2026', '2026-13-45', '2026-02-30'])(
    'dla błędnej wartości %j wraca do dzisiaj',
    (value) => {
      expect(parseDateParam(value, today)).toBe(today);
    },
  );
});