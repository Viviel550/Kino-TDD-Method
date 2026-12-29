import { http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import { ApiError } from '../../src/lib/api/errors';
import { fetchSeatMap } from '../../src/lib/api/seats';
import { server } from '../mocks/server';

const API = 'http://localhost:8000';

describe('fetchSeatMap', () => {
  it('UC3-M: pobiera mapę miejsc seansu', async () => {
    const body = {
      screening_id: 5,
      bookable: true,
      seats: [{ seat_id: 1, row_no: 1, seat_no: 1, status: 'free' }],
    };
    server.use(http.get(`${API}/screenings/5/seats`, () => HttpResponse.json(body)));

    await expect(fetchSeatMap(5)).resolves.toEqual(body);
  });

  it('UC3-A1: nieistniejący seans kończy się ApiError z kodem 404', async () => {
    server.use(
      http.get(`${API}/screenings/999/seats`, () =>
        HttpResponse.json({ detail: 'Screening not found' }, { status: 404 }),
      ),
    );

    const error = await fetchSeatMap(999).catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 404 });
  });
});
