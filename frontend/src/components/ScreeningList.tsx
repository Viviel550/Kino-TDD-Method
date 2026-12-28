import type { Screening } from '../lib/api/types';
import { formatDuration, formatPrice, formatTime } from '../lib/format';
import styles from './ScreeningList.module.css';

interface Props {
  screenings: Screening[];
}

export function ScreeningList({ screenings }: Props) {
  if (screenings.length === 0) {
    return (
      <p role="status" class={styles.empty}>
        Brak seansów do wyświetlenia.
      </p>
    );
  }

  return (
    <ul class={styles.list}>
      {screenings.map((screening) => (
        <li key={screening.screening_id} class={styles.item}>
          <span class={styles.time}>{formatTime(screening.start_time)}</span>
          <div class={styles.film}>
            <h3 class={styles.title}>
              <a href={`/filmy/${screening.film_id}`}>{screening.film_title}</a>
            </h3>
            <p class={styles.meta}>
              <span>{formatDuration(screening.duration_min)}</span>
              <span class={styles.age}>{screening.age_rating}+</span>
            </p>
          </div>
          <span class={styles.room}>{screening.room_name}</span>
          <span class={styles.price}>{formatPrice(screening.base_price_grosze)}</span>
          <a
            class={styles.choose}
            href={`/seanse/${screening.screening_id}`}
            aria-label={`Wybierz miejsca: ${screening.film_title}, ${formatTime(screening.start_time)}`}
          >
            Wybierz miejsca
          </a>
        </li>
      ))}
    </ul>
  );
}