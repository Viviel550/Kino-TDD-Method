import { render, screen, within } from '@testing-library/preact';
import { describe, expect, it } from 'vitest';
import { FilmDetails } from '../../src/components/FilmDetails';
import type { FilmDetails as FilmDetailsData } from '../../src/lib/api/types';

const film: FilmDetailsData = {
  film_id: 7,
  title: 'Nocny pociąg',
  description: 'Thriller w ekspresie do Wiednia.',
  duration_min: 98,
  age_rating: 16,
  genres: ['Thriller', 'Dramat'],
  trailer_url: 'https://example.com/trailer',
  screenings: [
    {
      screening_id: 11,
      room_id: 1,
      room_name: 'Sala 1',
      start_time: '2026-12-15T18:00:00Z', // 19:00 w Warszawie
      base_price_grosze: 2599,
    },
    {
      screening_id: 12,
      room_id: 2,
      room_name: 'Sala 2',
      start_time: '2026-12-16T18:30:00Z', // 19:30
      base_price_grosze: 2199,
    },
  ],
};

describe('FilmDetails', () => {
  it('UC2-M: pokazuje komplet danych filmu', () => {
    render(<FilmDetails film={film} />);

    expect(screen.getByRole('heading', { level: 1, name: 'Nocny pociąg' })).toBeTruthy();
    expect(screen.getByText('Thriller w ekspresie do Wiednia.')).toBeTruthy();
    expect(screen.getByText(/98\s+min/)).toBeTruthy();
    expect(screen.getByText('16+')).toBeTruthy();
    expect(screen.getByText('Thriller')).toBeTruthy();
    expect(screen.getByText('Dramat')).toBeTruthy();
  });

  it('UC2-M: zwiastun jest linkiem do podanego adresu', () => {
    render(<FilmDetails film={film} />);

    const link = screen.getByRole('link', { name: /zwiastun/i });
    expect(link.getAttribute('href')).toBe('https://example.com/trailer');
  });

  it('UC2-M: bez zwiastuna nie ma linku do zwiastuna', () => {
    render(<FilmDetails film={{ ...film, trailer_url: null }} />);

    expect(screen.queryByRole('link', { name: /zwiastun/i })).toBeNull();
  });

  it('UC2-M: lista nadchodzących seansów z godziną, salą, ceną i linkiem do wyboru miejsc', () => {
    render(<FilmDetails film={film} />);

    const items = within(screen.getByRole('list', { name: /seanse/i })).getAllByRole('listitem');
    expect(items).toHaveLength(2);

    const first = within(items[0]);
    expect(first.getByText(/19:00/)).toBeTruthy();
    expect(first.getByText('Sala 1')).toBeTruthy();
    expect(first.getByText(/25,99\s+zł/)).toBeTruthy();
    expect(first.getByRole('link', { name: /wybierz miejsca/i }).getAttribute('href')).toBe(
      '/seanse/11',
    );
  });

  it('UC2-M: film bez opisu (null) nadal się wyświetla', () => {
    render(<FilmDetails film={{ ...film, description: null }} />);

    expect(screen.getByRole('heading', { level: 1, name: 'Nocny pociąg' })).toBeTruthy();
  });

  it('UC2-A2: film bez seansów pokazuje szczegóły i komunikat', () => {
    render(<FilmDetails film={{ ...film, screenings: [] }} />);

    expect(screen.getByRole('heading', { level: 1, name: 'Nocny pociąg' })).toBeTruthy();
    expect(screen.getByRole('status').textContent).toBe('Brak zaplanowanych seansów');
    expect(screen.queryByRole('list', { name: /seanse/i })).toBeNull();
  });
});
