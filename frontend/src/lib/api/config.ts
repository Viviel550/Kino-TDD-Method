/** Adres backendu. Można nadpisać zmienną PUBLIC_API_URL (np. w pliku .env). */
export const API_URL: string = import.meta.env.PUBLIC_API_URL ?? 'http://localhost:8000';
