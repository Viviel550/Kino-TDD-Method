import { API_URL } from './config';
import { ApiError } from './error';
import type { SeatMapData } from './types';

export async function fetchSeatMap(screeningId: number): Promise<SeatMapData> {
  const response = await fetch(`${API_URL}/screenings/${screeningId}/seats`);

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(response.status, body);
  }

  return (await response.json()) as SeatMapData;
}
