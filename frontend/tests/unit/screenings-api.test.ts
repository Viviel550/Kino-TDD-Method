// UC1 (frontend): klient API repertuaru, GET /screenings
import { http, HttpResponse } from 'msw';
import { expect, it } from 'vitest';
import { fetchScreenings } from '../../src/lib/api/screenings';
import { server } from '../mocks/server';

const API = 'http://localhost:8000';

// odpowiedź w formacie uzgodnionym z backendem (snake_case, czas ISO 8601 w UTC)
const nightTrain = {
  screening_id: 7,
  film_id: 3,
  film_title: 'Nocny Pociąg',
  duration_min: 98,
  age_rating: 16,
  room_id: 1,
  room_name: 'Sala 1',
  start_time: '2026-12-15T18:00:00Z',
  base_price_grosze: 2599,
};

it('pobiera seanse wskazanego dnia', async () => {
  // UC1-M
  let requested: URL | undefined;
  server.use(
    http.get(`${API}/screenings`, ({ request }) => {
      requested = new URL(request.url);
      return HttpResponse.json([nightTrain]);
    }),
  );

  const screenings = await fetchScreenings({ date: '2026-12-15' });

  expect(requested?.searchParams.get('date')).toBe('2026-12-15');
  expect(screenings).toEqual([nightTrain]);
});

it('przekazuje filtry tytułu i gatunku', async () => {
  // UC1-A2 (filtrowanie)
  let requested: URL | undefined;
  server.use(
    http.get(`${API}/screenings`, ({ request }) => {
      requested = new URL(request.url);
      return HttpResponse.json([]);
    }),
  );

  await fetchScreenings({ date: '2026-12-15', title: 'Nocny', genre: 'Thriller' });

  expect(requested?.searchParams.get('date')).toBe('2026-12-15');
  expect(requested?.searchParams.get('title')).toBe('Nocny');
  expect(requested?.searchParams.get('genre')).toBe('Thriller');
});

it('pomija puste filtry', async () => {
  // UC1-A2 (filtrowanie)
  let requested: URL | undefined;
  server.use(
    http.get(`${API}/screenings`, ({ request }) => {
      requested = new URL(request.url);
      return HttpResponse.json([]);
    }),
  );

  await fetchScreenings({ date: '2026-12-15', title: '', genre: '' });

  expect(requested?.searchParams.has('title')).toBe(false);
  expect(requested?.searchParams.has('genre')).toBe(false);
});

it('zgłasza błąd, gdy serwer odpowie kodem innym niż 2xx', async () => {
  // błąd serwera nie może wyglądać jak lista seansów
  server.use(
    http.get(`${API}/screenings`, () =>
      HttpResponse.json({ detail: 'Internal Server Error' }, { status: 500 }),
    ),
  );

  await expect(fetchScreenings({ date: '2026-12-15' })).rejects.toMatchObject({ status: 500 });
});
