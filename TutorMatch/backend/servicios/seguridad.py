import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError


_bearer = HTTPBearer(auto_error=False)


def crear_token_acceso(usuario):
    secreto = os.getenv("JWT_SECRET_KEY")
    if not secreto:
        raise HTTPException(status_code=503, detail="JWT_SECRET_KEY no está configurado.")
    ahora = datetime.now(timezone.utc)
    return jwt.encode({
        "sub": str(usuario["id"]),
        "rol": usuario["rol"],
        "iat": ahora,
        "exp": ahora + timedelta(hours=8),
        "iss": "tutormatch",
    }, secreto, algorithm="HS256")


def requerir_der(credentials: HTTPAuthorizationCredentials = Depends(_bearer)):
    secreto = os.getenv("JWT_SECRET_KEY")
    if not secreto:
        raise HTTPException(status_code=503, detail="JWT_SECRET_KEY no está configurado.")
    if not credentials:
        raise HTTPException(status_code=401, detail="Autenticación requerida.")
    try:
        claims = jwt.decode(
            credentials.credentials,
            secreto,
            algorithms=["HS256"],
            issuer="tutormatch",
        )
    except InvalidTokenError as error:
        raise HTTPException(status_code=401, detail="Sesión inválida o vencida.") from error
    if claims.get("rol") != "der":
        raise HTTPException(status_code=403, detail="Se requiere el rol DER.")
    return claims
