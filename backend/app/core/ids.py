from __future__ import annotations

import base64
import os
import time
import uuid


def uuid7(now_s: float | None = None) -> str:
    """UUIDv7 (RFC 9562): 48 bitów czasu w ms + 74 bity losowe. Zapis małymi literami.
    Używany jako identyfikator rezerwacji w bazie."""
    ts_ms = int((time.time() if now_s is None else now_s) * 1000)
    b = bytearray(ts_ms.to_bytes(6, "big") + os.urandom(10))
    b[6] = (b[6] & 0x0F) | 0x70
    b[8] = (b[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(b)))


def encode_reservation_code(reservation_id: str) -> str:
    return base64.b32encode(uuid.UUID(reservation_id).bytes).decode("ascii").rstrip("=")


def decode_reservation_code(code: str) -> str | None:
    """Zamienia kod Base32 lub dotychczasowy kod UUID na identyfikator z bazy."""
    try:
        if len(code) == 36:
            return str(uuid.UUID(code))
        if len(code) == 26 and code.isascii():
            reservation_id = str(uuid.UUID(bytes=base64.b32decode(code + "======", casefold=True)))
            if encode_reservation_code(reservation_id) == code.upper():
                return reservation_id
    except ValueError:
        pass
    return None
