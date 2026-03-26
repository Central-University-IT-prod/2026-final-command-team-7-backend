import datetime
from src.core.settings import settings
from jose import JWTError, jwt
from src.api.schemas.config import JWTResult
from fastapi import HTTPException

def create_jwt_token(user_id: str, role: str):
    now = datetime.datetime.utcnow()
    iat = int(now.timestamp())
    exp = int((now + datetime.timedelta(hours=24)).timestamp())
    payload = {"sub": str(user_id), "role": role, "iat": iat, "exp": exp}
    return jwt.encode(payload, settings.random_secret, algorithm=settings.algorithm)


def decode_jwt_token(token) -> JWTResult:
    credentials_exception = HTTPException(status_code=401)
    try:
        payload = jwt.decode(token, settings.random_secret, algorithms=[settings.algorithm])

        sub = payload.get("sub")
        if sub is None:
            raise credentials_exception
        user_id = sub

        role = payload.get("role")
        if role is None:
            raise credentials_exception

        if role not in ("ADMIN", "USER"):
            raise credentials_exception
        user_role = role

    except (JWTError, ValueError):
        raise credentials_exception
    return JWTResult(t_id=user_id, role=user_role)