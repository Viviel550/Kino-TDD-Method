import { http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import { ApiError } from '../../src/lib/api/error';
import { createReservation } from '../../src/lib/api/reservations';
import { server } from '../mocks/server';

const API = 'http://localhost:8000';

const request = {
  screeningId: 5,
  seatIds: [11, 12],
  name: 'Jan Kowalski',
  email: 'jan@example.com',
};

describe('createReservation', () => {
  it('UC4-M: wysyła rezerwację (JSON w konwencji backendu) i zwraca kod', async () => {
    let received: unknown;
    server.use(
      http.post(`${API}/reservations`, async ({ request: req }) => {
        received = await req.json();
        return HttpResponse.json({ code: 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' }, { status: 201 });
      }),
    );

    const result = await createReservation(request);

    expect(received).toEqual(request);
    expect(result.code).toBe('ABCDEFGHIJKLMNOPQRSTUVWXYZ');
  });

  it('UC4-A1: zajęte miejsce kończy się ApiError z kodem 409', async () => {
    server.use(
      http.post(`${API}/reservations`, () =>
        HttpResponse.json({ detail: 'SEAT_TAKEN' }, { status: 409 }),
      ),
    );

    const error = await createReservation(request).catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 409 });
  });
});
