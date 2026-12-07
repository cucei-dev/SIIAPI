import uuid
from datetime import datetime, timedelta

import jwt
from passlib.context import CryptContext
from ShieldCipher.encryption.symmetric import decrypt as sc_decrypt
from ShieldCipher.encryption.symmetric import encrypt as sc_encrypt

from app.core.config import settings
from app.modules.auth.schemas import AccessTokenData, RefreshTokenData, Token

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(
    plain_password: str, hashed_password: str = settings.DUMMY_HASH
) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: AccessTokenData) -> Token:
    # now = datetime.now(timezone.utc)
    now = datetime.now()
    expire = now + timedelta(days=1)

    data.exp = int(expire.timestamp())
    data.iat = int(now.timestamp())
    data.iss = settings.APP_SITE
    data.jti = str(uuid.uuid4())

    JWT = jwt.encode(
        data.model_dump(), settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    HASH = hash_password(JWT)

    return Token(token=JWT, data=data, hash=HASH)


def create_refresh_token(data: RefreshTokenData) -> Token:
    # now = datetime.now(timezone.utc)
    now = datetime.now()
    expire = now + timedelta(days=1)

    data.exp = int(expire.timestamp())
    data.iat = int(now.timestamp())
    data.jti = str(uuid.uuid4())

    JWT = jwt.encode(
        data.model_dump(), settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    HASH = hash_password(JWT)

    return Token(token=JWT, data=data, token_hash=HASH)


def _decode_payload(token: str) -> dict:
    """Verifica firma, expiración y audiencia de un JWT.

    Mantiene la semántica que tenía python-jose: el claim ``aud`` es opcional
    (los refresh tokens no lo incluyen), pero si está presente debe coincidir
    con ``APP_ENV``; un ``aud`` nulo o con formato inválido se rechaza.
    """
    payload = jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[settings.ALGORITHM],
        options={"verify_aud": False},
    )

    if "aud" in payload:
        audience = payload["aud"]
        if isinstance(audience, str):
            audience = [audience]
        if (
            not isinstance(audience, list)
            or any(not isinstance(aud, str) for aud in audience)
            or settings.APP_ENV not in audience
        ):
            raise jwt.InvalidAudienceError("Invalid audience")

    return payload


def check_token(token: str, token_type: str) -> dict | None:
    try:
        payload = _decode_payload(token)
        if payload.get("type") == token_type:
            return payload
        else:
            return None
    except jwt.PyJWTError:
        return None


def encrypt(message: str) -> str:
    encrypted_result = sc_encrypt(secret=settings.SECRET_KEY, message=message)
    return f"{encrypted_result[0]}${encrypted_result[1]}${encrypted_result[2].hex()}${encrypted_result[3].hex()}"


def decrypt(encrypted_text: str, split="$") -> str:
    encrypted = encrypted_text.split(split)
    algorithm = encrypted[0]
    length = int(encrypted[1])
    salt = bytes.fromhex(encrypted[2])
    ciphertext = bytes.fromhex(encrypted[3])

    return sc_decrypt(
        settings.SECRET_KEY,
        algorithm,
        length,
        salt,
        ciphertext,
    )
