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
export interface FilmScreening {
  screening_id: number;
  room_id: number;
  room_name: string;
  start_time: string; // ISO, UTC
  base_price_grosze: number;
}

export interface FilmDetails {
  film_id: number;
  title: string;
  description: string | null;
  duration_min: number;
  age_rating: number;
  genres: string[];
  trailer_url: string | null;
  screenings: FilmScreening[];
}

export type SeatStatus = 'free' | 'taken';

export interface Seat {
  seat_id: number;
  row_no: number;
  seat_no: number;
  status: SeatStatus;
}

export interface SeatMapData {
  screening_id: number;
  bookable: boolean;
  seats: Seat[];
}

export interface ReservationRequest {
  screeningId: number;
  seatIds: number[];
  name: string;
  email: string;
}

export interface ReservationCreated {
  code: string;
}
