import { useState } from 'preact/hooks';
import { ApiError } from '../lib/api/error';
import { createReservation, errorCode } from '../lib/api/reservations';
import { fetchSeatMap } from '../lib/api/seats';
import type { Seat, SeatMapData } from '../lib/api/types';
import { SeatMap } from './SeatMap';
import styles from './SeatPicker.module.css';

const MAX_SEATS = 6; // BR4.1
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

interface Props {
  seatMap: SeatMapData;
}

const seatLabel = (seat: Seat) => `Rząd ${seat.row_no}, miejsce ${seat.seat_no}`;

export function SeatPicker({ seatMap: initialMap }: Props) {
  const [seatMap, setSeatMap] = useState(initialMap);
  const [selected, setSelected] = useState<number[]>([]);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [fieldErrors, setFieldErrors] = useState<{ name?: string; email?: string }>({});
  const [limitNotice, setLimitNotice] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [code, setCode] = useState<string | null>(null);

  if (!seatMap.bookable) {
    return <SeatMap seatMap={seatMap} />;
  }

  const chosenSeats = seatMap.seats.filter((seat) => selected.includes(seat.seat_id));

  if (code) {
    return (
      <section class={styles.success} aria-labelledby="reservation-done">
        <h2 id="reservation-done">Rezerwacja przyjęta</h2>
        <p>Twój kod rezerwacji:</p>
        <p class={styles.code}>{code}</p>
        <p>Płatność w kasie kina. Zapisz kod, będzie potrzebny do odbioru lub anulowania.</p>
      </section>
    );
  }

  function toggle(seat: Seat) {
    setFormError(null);
    if (selected.includes(seat.seat_id)) {
      setLimitNotice(false);
      setSelected(selected.filter((id) => id !== seat.seat_id));
    } else if (selected.length >= MAX_SEATS) {
      setLimitNotice(true);
    } else {
      setSelected([...selected, seat.seat_id]);
    }
  }

  async function handleSubmit(event: Event) {
    event.preventDefault();
    const errors: { name?: string; email?: string } = {};
    if (name.trim() === '') errors.name = 'Podaj imię i nazwisko';
    if (!EMAIL_PATTERN.test(email.trim())) errors.email = 'Podaj poprawny adres e-mail';
    setFieldErrors(errors);
    if (errors.name || errors.email) return;

    setSubmitting(true);
    setFormError(null);
    try {
      const result = await createReservation({
        screeningId: seatMap.screening_id,
        seatIds: selected,
        name: name.trim(),
        email: email.trim(),
      });
      setCode(result.code);
    } catch (error) {
      await handleError(error);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleError(error: unknown) {
    const reason = errorCode(error);
    if (reason === 'SEAT_TAKEN') {
      setFormError('Któreś z wybranych miejsc zostało już zajęte. Wybierz inne miejsca.');
      setSelected([]);
      try {
        setSeatMap(await fetchSeatMap(seatMap.screening_id));
      } catch {
        // mapa zostanie odświeżona przy następnym wejściu na stronę
      }
    } else if (reason === 'SCREENING_NOT_BOOKABLE') {
      setSeatMap({ ...seatMap, bookable: false });
    } else if (error instanceof ApiError && error.status === 400) {
      setFormError('Sprawdź dane w formularzu i spróbuj ponownie.');
    } else {
      setFormError('Nie udało się zapisać rezerwacji. Spróbuj ponownie za chwilę.');
    }
  }

  return (
    <div class={styles.picker}>
      <SeatMap seatMap={seatMap} selected={selected} onToggle={toggle} />

      {limitNotice && (
        <p role="status" class={styles.notice}>
          Możesz wybrać maksymalnie {MAX_SEATS} miejsc w jednej rezerwacji.
        </p>
      )}

      {chosenSeats.length > 0 && (
        <ul class={styles.chosen} aria-label="Wybrane miejsca">
          {chosenSeats.map((seat) => (
            <li key={seat.seat_id}>{seatLabel(seat)}</li>
          ))}
        </ul>
      )}

      <form class={styles.form} onSubmit={handleSubmit} noValidate>
        <div class={styles.field}>
          <label for="customer-name">Imię i nazwisko</label>
          <input
            id="customer-name"
            name="name"
            autocomplete="name"
            value={name}
            onInput={(e) => setName((e.target as HTMLInputElement).value)}
            aria-invalid={fieldErrors.name ? 'true' : undefined}
          />
          {fieldErrors.name && <span class={styles.error}>{fieldErrors.name}</span>}
        </div>
        <div class={styles.field}>
          <label for="customer-email">E-mail</label>
          <input
            id="customer-email"
            name="email"
            type="email"
            autocomplete="email"
            value={email}
            onInput={(e) => setEmail((e.target as HTMLInputElement).value)}
            aria-invalid={fieldErrors.email ? 'true' : undefined}
          />
          {fieldErrors.email && <span class={styles.error}>{fieldErrors.email}</span>}
        </div>

        {formError && (
          <p role="alert" class={styles.formError}>
            {formError}
          </p>
        )}

        <button class="button" type="submit" disabled={selected.length === 0 || submitting}>
          Zarezerwuj
        </button>
      </form>
    </div>
  );
}
