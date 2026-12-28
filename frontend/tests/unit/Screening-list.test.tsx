// UC1 (frontend): lista seansów w repertuarze
import { render, screen } from '@testing-library/preact';
import { expect, it } from 'vitest';
import { ScreeningList } from '../../src/components/ScreeningList';
import type { Screening } from '../../src/lib/api/types';

const nightTrain: Screening = {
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

it('pokazuje godzinę, tytuł, czas trwania, wiek, salę i cenę seansu', () => {
  // UC1-M
  render(<ScreeningList screenings={[nightTrain]} />);

  expect(screen.getByText('19:00')).toBeInTheDocument(); // czas kina, nie UTC
  expect(screen.getByText('Nocny Pociąg')).toBeInTheDocument();
  expect(screen.getByText(/98\s+min/)).toBeInTheDocument();
  expect(screen.getByText(/16\+/)).toBeInTheDocument();
  expect(screen.getByText('Sala 1')).toBeInTheDocument();
  expect(screen.getByText(/25,99\s+zł/)).toBeInTheDocument();
});

it('pokazuje komunikat, gdy nie ma seansów', () => {
  // UC1-A1 (dzień bez seansów) i UC1-A2 (filtry bez wyników)
  render(<ScreeningList screenings={[]} />);

  expect(screen.getByRole('status')).toHaveTextContent(/brak seansów/i);
  expect(screen.queryByRole('list')).not.toBeInTheDocument();
});

it('zachowuje kolejność seansów z odpowiedzi API', () => {
  // UC1-BR1.2: sortowanie robi backend, frontend niczego nie przestawia
  const morning: Screening = {
    ...nightTrain,
    screening_id: 5,
    film_title: 'Mała Wielka Podróż',
    start_time: '2026-12-15T09:00:00Z',
  };
  render(<ScreeningList screenings={[morning, nightTrain]} />);
 
  const titles = screen.getAllByRole('heading', { level: 3 }).map((h) => h.textContent);
  expect(titles).toEqual(['Mała Wielka Podróż', 'Nocny Pociąg']);
});


it('prowadzi z seansu do filmu i do wyboru miejsc', () => {
  render(<ScreeningList screenings={[nightTrain]} />);
 
  expect(screen.getByRole('link', { name: 'Nocny Pociąg' })).toHaveAttribute('href', '/filmy/3');
  expect(screen.getByRole('link', { name: /wybierz miejsca/i })).toHaveAttribute(
    'href',
    '/seanse/7',
  );
});