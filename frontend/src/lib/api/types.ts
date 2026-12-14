/** Seans na liście repertuaru (odpowiedź GET /screenings). Pola jak w ScreeningOut w backendzie. */
export interface Screening {
  screening_id: number;
  film_id: number;
  film_title: string;
  duration_min: number;
  age_rating: number;
  room_id: number;
  room_name: string;
  /** ISO 8601 w UTC, np. "2026-12-15T18:00:00Z" */
  start_time: string;
  base_price_grosze: number;
}
