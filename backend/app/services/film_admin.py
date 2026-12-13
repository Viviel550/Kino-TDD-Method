"""Zarządzanie filmami (UC8): przypisywanie gatunków."""

from __future__ import annotations

import sqlite3

from app.core.errors import DomainError


def set_genres(conn: sqlite3.Connection, film_id: int, names: list[str]) -> None:
    """Przypisuje filmowi gatunki podane po nazwie (lub zamienia na nowe). Nieznana nazwa to 400 UNKNOWN_GENRE.

    Wywoływać wewnątrz write_tx, żeby błąd wycofał też zapis samego filmu.
    """
    conn.execute("DELETE FROM film_genres WHERE film_id = ?", (film_id,))

    genre_ids: set[int] = set()  # zbiór usuwa duplikaty w żądaniu
    for name in names:
        row = conn.execute("SELECT id FROM genres WHERE name = ?", (name,)).fetchone()
        if row is None:
            raise DomainError(400, "UNKNOWN_GENRE")
        genre_ids.add(row["id"])
    conn.executemany(
        "INSERT INTO film_genres (film_id, genre_id) VALUES (?, ?)",
        [(film_id, genre_id) for genre_id in sorted(genre_ids)],
    )


def ensure_film_active(conn: sqlite3.Connection, film_id: int) -> None:
    """404 gdy film nie istnieje (FILM_NOT_FOUND) lub został usunięty (FILM_DELETED)."""
    film = conn.execute("SELECT deleted_at FROM films WHERE id = ?", (film_id,)).fetchone()
    if film is None:
        raise DomainError(404, "FILM_NOT_FOUND")
    if film["deleted_at"] is not None:
        raise DomainError(404, "FILM_DELETED")
