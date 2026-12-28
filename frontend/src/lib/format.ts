/** Strefa czasowa kina. Backend zwraca czas w UTC, użytkownik ma widzieć czas lokalny kina. */
export const CINEMA_TIME_ZONE = 'Europe/Warsaw';

const timeFormat = new Intl.DateTimeFormat('pl-PL', {
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
  timeZone: CINEMA_TIME_ZONE,
});

/** "2026-12-15T18:00:00Z" -> "19:00" */
export function formatTime(iso: string): string {
  return timeFormat.format(new Date(iso));
}

const priceFormat = new Intl.NumberFormat('pl-PL', {
  style: 'currency',
  currency: 'PLN',
});

/** 2599 -> "25,99 zł" (cena w bazie jest w groszach) */
export function formatPrice(grosze: number): string {
  return priceFormat.format(grosze / 100);
}

export function formatDuration(minutes: number): string {
  return `${minutes}\u00a0min`;
}


const dateTimeFormat = new Intl.DateTimeFormat('pl-PL', {
  weekday: 'short',
  day: 'numeric',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
  timeZone: CINEMA_TIME_ZONE,
});

/** "2026-12-15T18:00:00Z" -> "wt., 15 gru, 19:00" */
export function formatDateTime(iso: string): string {
  return dateTimeFormat.format(new Date(iso));
}
