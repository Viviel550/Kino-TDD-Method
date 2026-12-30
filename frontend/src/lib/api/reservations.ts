import { API_URL } from './config';
import { ApiError } from './error';
import type { ReservationCreated, ReservationRequest } from './types';

export async function createReservation(request: ReservationRequest): Promise<ReservationCreated> {
  const response = await fetch(`${API_URL}/reservations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(response.status, body);
  }

  return (await response.json()) as ReservationCreated;
}

/** Kod błędu backendu, np. "SEAT_TAKEN" (z `{"detail": "SEAT_TAKEN"}`). */
export function errorCode(error: unknown): string | null {
  if (!(error instanceof ApiError)) return null;
  const detail: unknown = error.detail;
  if (typeof detail === 'string') return detail;
  if (detail && typeof detail === 'object' && 'detail' in detail) {
    const inner = (detail as { detail: unknown }).detail;
    return typeof inner === 'string' ? inner : null;
  }
  return null;
}
