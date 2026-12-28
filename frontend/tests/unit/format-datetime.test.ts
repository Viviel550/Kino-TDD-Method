import { describe, expect, it } from 'vitest';
import { formatDateTime } from '../../src/lib/format';

describe('formatDateTime', () => {
  it('pokazuje dzień i godzinę w czasie kina (zima)', () => {
    expect(formatDateTime('2026-12-15T18:00:00Z')).toMatch(/15.*19:00/);
  });

  it('uwzględnia czas letni', () => {
    expect(formatDateTime('2026-07-15T18:00:00Z')).toMatch(/15.*20:00/);
  });
});
