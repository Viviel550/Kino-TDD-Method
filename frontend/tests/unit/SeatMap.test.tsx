import { render, screen, within } from '@testing-library/preact';
import { describe, expect, it } from 'vitest';
import { SeatMap } from '../../src/components/SeatMap';
import type { SeatMapData } from '../../src/lib/api/types';

// Mała sala: 2 rzędy po 3 miejsca
function room(overrides: Partial<SeatMapData> = {}): SeatMapData {
  const seats = [1, 2].flatMap((row_no) =>
    [1, 2, 3].map((seat_no) => ({
      seat_id: row_no * 10 + seat_no,
      row_no,
      seat_no,
      status: 'free' as const,
    })),
  );
  return { screening_id: 5, bookable: true, seats, ...overrides };
}

describe('SeatMap', () => {
  it('UC3-M: pokazuje wszystkie miejsca sali jako wolne, pogrupowane w rzędy', () => {
    render(<SeatMap seatMap={room()} />);

    expect(screen.getAllByRole('img', { name: /wolne/ })).toHaveLength(6);
    expect(screen.queryAllByRole('img', { name: /zajęte/ })).toHaveLength(0);

    const row2 = screen.getByRole('group', { name: 'Rząd 2' });
    expect(within(row2).getAllByRole('img')).toHaveLength(3);
    expect(within(row2).getByRole('img', { name: 'Rząd 2, miejsce 3, wolne' })).toBeTruthy();
  });

  it('UC3-BR3.2: zajęte miejsca są oznaczone jako zajęte', () => {
    const data = room();
    data.seats[0] = { ...data.seats[0], status: 'taken' }; // rząd 1, miejsce 1
    data.seats[4] = { ...data.seats[4], status: 'taken' }; // rząd 2, miejsce 2
    render(<SeatMap seatMap={data} />);

    expect(screen.getAllByRole('img', { name: /zajęte/ })).toHaveLength(2);
    expect(screen.getByRole('img', { name: 'Rząd 1, miejsce 1, zajęte' })).toBeTruthy();
    expect(screen.getByRole('img', { name: 'Rząd 2, miejsce 2, zajęte' })).toBeTruthy();
    expect(screen.getAllByRole('img', { name: /wolne/ })).toHaveLength(4);
  });

  it('UC3-A2: seans, który się rozpoczął, pokazuje mapę tylko do odczytu z komunikatem', () => {
    render(<SeatMap seatMap={room({ bookable: false })} />);

    expect(screen.getByRole('status').textContent).toMatch(/rezerwacja jest wyłączona/i);
    expect(screen.getAllByRole('img')).toHaveLength(6); // mapa nadal widoczna
  });

  it('UC3-M: przy aktywnym seansie nie ma komunikatu o wyłączonej rezerwacji', () => {
    render(<SeatMap seatMap={room()} />);

    expect(screen.queryByRole('status')).toBeNull();
  });
});
