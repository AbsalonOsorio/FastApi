import os
from datetime import datetime, timedelta, timezone

import jwt  # librería PyJWT (pip install PyJWT)
from dotenv import load_dotenv

# Lee el archivo .env (si existe) y lo carga como variables de entorno
load_dotenv()

# En producción la clave viene de una variable de entorno.
# El valor por defecto 'misecret' es solo para practicar.
SECRET_KEY = os.getenv('SECRET_KEY', 'misecret')
ALGORITHM = 'HS256'
TOKEN_MINUTES = 30  # tiempo de vida del token


def createToken(data: dict) -> str:
    """Genera un JWT firmado que expira en TOKEN_MINUTES minutos."""
    payload = data.copy()
    payload['exp'] = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_MINUTES)
    token: str = jwt.encode(payload=payload, key=SECRET_KEY, algorithm=ALGORITHM)
    return token


def validateToken(token: str) -> dict:
    """Verifica la firma y la expiración del token y devuelve sus datos.

    Lanza jwt.ExpiredSignatureError si venció, o jwt.PyJWTError si es inválido.
    """
    data: dict = jwt.decode(token, key=SECRET_KEY, algorithms=[ALGORITHM])
    return data