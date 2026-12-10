import random
import secrets
import time

_EPOCH = 1700000000000  # custom epoch (ms) - Nov 2023
_WORKER_ID = random.randint(0, 31)
_SEQUENCE = 0
_LAST_TIMESTAMP = -1


def generate_64bit_int_uuid() -> int:
    """Snowflake-style 63-bit integer ID: timestamp + worker + sequence."""
    global _SEQUENCE, _LAST_TIMESTAMP

    timestamp = int(time.time() * 1000) - _EPOCH

    if timestamp == _LAST_TIMESTAMP:
        _SEQUENCE = (_SEQUENCE + 1) & 0xFFF
        if _SEQUENCE == 0:
            while timestamp <= _LAST_TIMESTAMP:
                timestamp = int(time.time() * 1000) - _EPOCH
    else:
        _SEQUENCE = 0

    _LAST_TIMESTAMP = timestamp
    return (timestamp << 22) | (_WORKER_ID << 17) | _SEQUENCE


def generate_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)
