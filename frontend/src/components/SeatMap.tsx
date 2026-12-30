import type { Seat, SeatMapData } from '../lib/api/types';
import styles from './SeatMap.module.css';

interface Props {
  seatMap: SeatMapData;
  selected?: number[];
  onToggle?: (seat: Seat) => void;
}

const STATUS_LABEL = { free: 'wolne', taken: 'zajęte' } as const;

/** Grupuje miejsca w rzędy (rosnąco po numerze rzędu i miejsca). */
function groupByRow(seats: Seat[]): [number, Seat[]][] {
  const rows = new Map<number, Seat[]>();
  for (const seat of seats) {
    rows.set(seat.row_no, [...(rows.get(seat.row_no) ?? []), seat]);
  }
  return [...rows.entries()]
    .sort(([a], [b]) => a - b)
    .map(([row, rowSeats]) => [row, rowSeats.sort((a, b) => a.seat_no - b.seat_no)]);
}

export function SeatMap({ seatMap, selected = [], onToggle }: Props) {
  return (
    <div class={styles.wrapper}>
      {!seatMap.bookable && (
        <p role="status" class={styles.notice}>
          Seans już się rozpoczął, rezerwacja jest wyłączona. Mapa jest tylko do odczytu.
        </p>
      )}

      <div class={styles.screen} aria-hidden="true">
        EKRAN
      </div>

      <div class={styles.rows}>
        {groupByRow(seatMap.seats).map(([row, seats]) => (
          <div key={row} role="group" aria-label={`Rząd ${row}`} class={styles.row}>
            <span class={styles.rowNumber} aria-hidden="true">
              {row}
            </span>
            {seats.map((seat) => {
              const label = `Rząd ${seat.row_no}, miejsce ${seat.seat_no}, ${STATUS_LABEL[seat.status]}`;
              if (seat.status === 'free' && onToggle) {
                const isSelected = selected.includes(seat.seat_id);
                return (
                  <button
                    key={seat.seat_id}
                    type="button"
                    aria-pressed={isSelected}
                    aria-label={label}
                    class={`${styles.seat} ${styles.free} ${styles.button} ${isSelected ? styles.selected : ''}`}
                    onClick={() => onToggle(seat)}
                  >
                    {seat.seat_no}
                  </button>
                );
              }
              return (
                <span
                  key={seat.seat_id}
                  role="img"
                  aria-label={label}
                  class={`${styles.seat} ${seat.status === 'taken' ? styles.taken : styles.free}`}
                >
                  {seat.seat_no}
                </span>
              );
            })}
          </div>
        ))}
      </div>

      <ul class={styles.legend} aria-label="Legenda">
        <li>
          <span class={`${styles.seat} ${styles.free}`} aria-hidden="true" /> Wolne
        </li>
        {onToggle && (
          <li>
            <span class={`${styles.seat} ${styles.selected}`} aria-hidden="true" /> Wybrane
          </li>
        )}
        <li>
          <span class={`${styles.seat} ${styles.taken}`} aria-hidden="true" /> Zajęte
        </li>
      </ul>
    </div>
  );
}
