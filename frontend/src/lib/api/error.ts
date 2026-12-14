/** Błąd odpowiedzi API: serwer odpowiedział kodem innym niż 2xx. */
export class ApiError extends Error {
  readonly status: number;
  readonly detail: unknown;

  constructor(status: number, detail: unknown) {
    super(`API odpowiedziało kodem ${status}`);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}
