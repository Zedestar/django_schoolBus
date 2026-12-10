from datetime import datetime, timedelta, timezone

import jwt
from django.conf import settings

ALGORITHM = "HS256"


class JWTService:

    @staticmethod
    def generate_access_token(user) -> str:
        now = datetime.now(tz=timezone.utc)
        payload = {
            "sub": str(user.pk),
            "user_id": user.pk,
            "username": user.username,
            "role": user.role,
            "type": "access",
            "iat": now,
            "exp": now + timedelta(minutes=settings.TOKEN_EXPIRY_MINUTES),
        }
        return jwt.encode(payload, settings.JWT_SECRET, algorithm=ALGORITHM)

    @staticmethod
    def decode(token: str) -> dict:
        """The token's claims; ValueError when it is expired, forged or not an access token."""
        try:
            payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[ALGORITHM])
        except jwt.ExpiredSignatureError:
            raise ValueError("Token has expired.")
        except jwt.InvalidTokenError:
            raise ValueError("Invalid token.")
        if payload.get("type") != "access":
            raise ValueError("Invalid token.")
        return payload
