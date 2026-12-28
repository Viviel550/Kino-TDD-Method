import { CINEMA_TIME_ZONE } from './format';

const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;

/** Dzisiejsza data w czasie kina (YYYY-MM-DD), niezależnie od strefy serwera. */
export function cinemaToday(now: Date = new Date()): string {
  // locale en-CA zapisuje datę jako YYYY-MM-DD
  return new Intl.DateTimeFormat('en-CA', { timeZone: CINEMA_TIME_ZONE }).format(now);
}

/** Przesuwa datę YYYY-MM-DD o podaną liczbę dni (dzień kalendarzowy, bez stref czasowych). */
export function addDays(date: string, days: number): string {
  const moment = new Date(`${date}T00:00:00Z`);
  moment.setUTCDate(moment.getUTCDate() + days);
  return moment.toISOString().slice(0, 10);
}

/** Zwraca poprawną datę z parametru adresu albo `fallback`, gdy parametr jest pusty lub błędny. */
export function parseDateParam(value: string | null, fallback: string): string {
  if (!value || !DATE_PATTERN.test(value)) return fallback;
  const valid = !Number.isNaN(new Date(`${value}T00:00:00Z`).getTime());
  return valid && addDays(value, 0) === value ? value : fallback;
}

const weekdayFormat = new Intl.DateTimeFormat('pl-PL', { weekday: 'short', timeZone: 'UTC' });
const longFormat = new Intl.DateTimeFormat('pl-PL', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  year: 'numeric',
  timeZone: 'UTC',
});

/** "2026-12-15" -> "wt." */
export function formatWeekday(date: string): string {
  return weekdayFormat.format(new Date(`${date}T00:00:00Z`));
}

/** "2026-12-15" -> "wtorek, 15 grudnia 2026" */
export function formatLongDate(date: string): string {
  return longFormat.format(new Date(`${date}T00:00:00Z`));
}

/** "2026-12-15" -> 15 */
export function dayOfMonth(date: string): number {
  return Number(date.slice(8, 10));
}