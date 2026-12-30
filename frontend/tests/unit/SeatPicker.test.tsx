import { fireEvent, render, screen, within } from '@testing-library/preact';
import { http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import { SeatPicker } from '../../src/components/SeatPicker';
import type { SeatMapData } from '../../src/lib/api/types';
import { server } from '../mocks/server';

const API = 'http://localhost:8000';

// Jeden rząd, 8 miejsc: seat_id 11..18
function room(overrides: Partial<SeatMapData> = {}): SeatMapData {
  const seats = Array.from({ length: 8 }, (_, i) => ({
    seat_id: 11 + i,
    row_no: 1,
    seat_no: i + 1,
    status: 'free' as const,
  }));
  return { screening_id: 5, bookable: true, seats, ...overrides };
}

const seatButton = (n: number) => screen.getByRole('button', { name: `Rząd 1, miejsce ${n}, wolne` });
const submitButton = () => screen.getByRole('button', { name: 'Zarezerwuj' }) as HTMLButtonElement;

function fillCustomer(name: string, email: string) {
  fireEvent.input(screen.getByLabelText('Imię i nazwisko'), { target: { value: name } });
  fireEvent.input(screen.getByLabelText('E-mail'), { target: { value: email } });
}

describe('SeatPicker', () => {
  it('UC4-M: wybór miejsc, dane klienta i wysłanie rezerwacji pokazują kod', async () => {
    let received: unknown;
    server.use(
      http.post(`${API}/reservations`, async ({ request }) => {
        received = await request.json();
        return HttpResponse.json({ code: 'KODREZERWACJI234567ABCDEFG' }, { status: 201 });
      }),
    );
    render(<SeatPicker seatMap={room()} />);

    fireEvent.click(seatButton(1));
    fireEvent.click(seatButton(2));

    const chosen = within(screen.getByRole('list', { name: 'Wybrane miejsca' }));
    expect(chosen.getAllByRole('listitem')).toHaveLength(2);

    fillCustomer('Jan Kowalski', 'jan@example.com');
    fireEvent.click(submitButton());

    expect(await screen.findByText('KODREZERWACJI234567ABCDEFG')).toBeTruthy();
    expect(received).toEqual({
      screeningId: 5,
      seatIds: [11, 12],
      name: 'Jan Kowalski',
      email: 'jan@example.com',
    });
  });

  it('UC4-A3 / BR4.1: bez miejsc nie można rezerwować, a wybrać można najwyżej 6', () => {
    render(<SeatPicker seatMap={room()} />);
    expect(submitButton().disabled).toBe(true);

    for (let n = 1; n <= 7; n++) fireEvent.click(seatButton(n));

    expect(screen.getAllByRole('button', { pressed: true })).toHaveLength(6);
    expect(screen.getByRole('status').textContent).toMatch(/maksymalnie 6/i);
  });

  it('UC4-A2: błędne dane klienta pokazują komunikaty i nie wysyłają żądania', () => {
    // brak handlera MSW: każde żądanie zakończyłoby test błędem
    render(<SeatPicker seatMap={room()} />);
    fireEvent.click(seatButton(1));
    fillCustomer('  ', 'zly-adres');

    fireEvent.click(submitButton());

    expect(screen.getByText('Podaj imię i nazwisko')).toBeTruthy();
    expect(screen.getByText('Podaj poprawny adres e-mail')).toBeTruthy();
  });

  it('UC4-A1: miejsce zajęte w międzyczasie pokazuje komunikat i odświeża mapę', async () => {
    const refreshed = room();
    refreshed.seats[0] = { ...refreshed.seats[0], status: 'taken' };
    server.use(
      http.post(`${API}/reservations`, () =>
        HttpResponse.json({ detail: 'SEAT_TAKEN' }, { status: 409 }),
      ),
      http.get(`${API}/screenings/5/seats`, () => HttpResponse.json(refreshed)),
    );
    render(<SeatPicker seatMap={room()} />);
    fireEvent.click(seatButton(1));
    fillCustomer('Jan Kowalski', 'jan@example.com');

    fireEvent.click(submitButton());

    expect((await screen.findByRole('alert')).textContent).toMatch(/zostało już zajęte/i);
    expect(await screen.findByRole('img', { name: 'Rząd 1, miejsce 1, zajęte' })).toBeTruthy();
    expect(screen.queryByRole('list', { name: 'Wybrane miejsca' })).toBeNull();
  });

  it('UC3-A2: seans, który się rozpoczął, nie ma formularza rezerwacji', () => {
    render(<SeatPicker seatMap={room({ bookable: false })} />);

    expect(screen.queryByRole('button', { name: 'Zarezerwuj' })).toBeNull();
    expect(screen.getByRole('status').textContent).toMatch(/rezerwacja jest wyłączona/i);
  });
});
