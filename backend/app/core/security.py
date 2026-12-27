"""Password hashing and signed bearer-token management."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

from app.core.config import get_settings

settings = get_settings()

password_hasher = PasswordHash((Argon2Hasher(),))

TOKEN_ISSUER = "twiggy-genie"
TOKEN_AUDIENCE = "twiggy-genie-api"

# Used to reduce timing differences for nonexistent accounts.
DUMMY_PASSWORD_HASH = password_hasher.hash(uuid4().hex)


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(
    password: str,
    stored_hash: str | None,
) -> bool:
    candidate_hash = stored_hash or DUMMY_PASSWORD_HASH

    try:
        valid = password_hasher.verify(
            password,
            candidate_hash,
        )
    except (ValueError, TypeError):
        return False

    return valid and stored_hash is not None


def create_access_token(
    user_id: UUID,
    token_version: int,
) -> str:
    now = datetime.now(UTC)

    expires = now + timedelta(minutes=settings.access_token_expire_minutes)

    payload = {
        "sub": str(user_id),
        "ver": token_version,
        "type": "access",
        "iss": TOKEN_ISSUER,
        "aud": TOKEN_AUDIENCE,
        "iat": now,
        "nbf": now,
        "exp": expires,
        "jti": str(uuid4()),
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> tuple[UUID, int]:
    payload = jwt.decode(
        token,
        settings.jwt_secret_key.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
        issuer=TOKEN_ISSUER,
        audience=TOKEN_AUDIENCE,
        options={
            "require": [
                "sub",
                "ver",
                "type",
                "iss",
                "aud",
                "iat",
                "nbf",
                "exp",
                "jti",
            ],
        },
    )

    if payload["type"] != "access":
        raise jwt.InvalidTokenError("Invalid token type.")

    version = payload["ver"]

    if type(version) is not int or version < 0:
        raise jwt.InvalidTokenError("Invalid token version.")

    try:
        user_id = UUID(payload["sub"])
    except (ValueError, TypeError, AttributeError) as error:
        raise jwt.InvalidTokenError("Invalid token subject.") from error

    return user_id, version
