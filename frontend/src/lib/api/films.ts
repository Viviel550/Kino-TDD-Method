import { API_URL } from './config';
import { ApiError } from './error';
import type { FilmDetails } from './types';

export async function fetchFilm(id: number): Promise<FilmDetails> {
  const response = await fetch(`${API_URL}/movies/${id}`);

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(response.status, body);
  }

  return (await response.json()) as FilmDetails;
}
