import { API_URL } from './config';
import type { Screening } from './types';

export interface ScreeningsQuery {
  /** Dzień w formacie YYYY-MM-DD */
  date: string;
}

export async function fetchScreenings(query: ScreeningsQuery): Promise<Screening[]> {
  const url = new URL('/screenings', API_URL);
  url.searchParams.set('date', query.date);

  const response = await fetch(url);
  return (await response.json()) as Screening[];
}
