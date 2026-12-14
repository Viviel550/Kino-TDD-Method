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
