import type { FilmDetails as FilmDetailsData } from '../lib/api/types';
import { formatDateTime, formatDuration, formatPrice } from '../lib/format';
import styles from './FilmDetails.module.css';

interface Props {
  film: FilmDetailsData;
}

export function FilmDetails({ film }: Props) {
  return (
    <article class={styles.film}>
      <header class={styles.header}>
        <h1>{film.title}</h1>
        <p class={styles.meta}>
          <span>{formatDuration(film.duration_min)}</span>
          <span class={styles.age}>{film.age_rating}+</span>
        </p>
        <ul class={styles.genres} aria-label="Gatunki">
          {film.genres.map((genre) => (
            <li key={genre}>{genre}</li>
          ))}
        </ul>
      </header>

      {film.description && <p class={styles.description}>{film.description}</p>}

      {film.trailer_url && (
        <a class={styles.trailer} href={film.trailer_url} target="_blank" rel="noopener noreferrer">
          Obejrzyj zwiastun
        </a>
      )}

      <section aria-labelledby="film-screenings">
        <h2 id="film-screenings">Nadchodzące seanse</h2>
        {film.screenings.length === 0 ? (
          <p role="status">Brak zaplanowanych seansów</p>
        ) : (
          <ul class={styles.screenings} aria-label="Seanse">
            {film.screenings.map((screening) => (
              <li key={screening.screening_id}>
                <span class={styles.when}>{formatDateTime(screening.start_time)}</span>
                <span>{screening.room_name}</span>
                <span>{formatPrice(screening.base_price_grosze)}</span>
                <a
                  href={`/seanse/${screening.screening_id}`}
                  aria-label={`Wybierz miejsca: ${formatDateTime(screening.start_time)}`}
                >
                  Wybierz miejsca
                </a>
              </li>
            ))}
          </ul>
        )}
      </section>
    </article>
  );
}
