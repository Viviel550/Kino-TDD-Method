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
