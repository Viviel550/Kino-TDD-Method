import { http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import { ApiError } from '../../src/lib/api/errors';
import { fetchFilm } from '../../src/lib/api/films';
import { server } from '../mocks/server';

const API = 'http://localhost:8000';

const film = {
  film_id: 7,
  title: 'Nocny pociąg',
  description: 'Thriller w ekspresie do Wiednia.',
  duration_min: 98,
  age_rating: 16,
  genres: ['Thriller', 'Dramat'],
  trailer_url: 'https://example.com/trailer',
  screenings: [],
};

describe('fetchFilm', () => {
  it('UC2-M: pobiera film po id', async () => {
    server.use(http.get(`${API}/movies/7`, () => HttpResponse.json(film)));

    await expect(fetchFilm(7)).resolves.toEqual(film);
  });

  it('UC2-A1: nieistniejący film kończy się ApiError ze statusem 404', async () => {
    server.use(
      http.get(`${API}/movies/999`, () =>
        HttpResponse.json({ detail: 'Film not found' }, { status: 404 }),
      ),
    );

    await expect(fetchFilm(999)).rejects.toMatchObject({
      status: 404,
      name: expect.any(String),
    });
    await expect(fetchFilm(999)).rejects.toBeInstanceOf(ApiError);
  });
});
