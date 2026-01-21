import jwt, os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend
import base64


# Paths to the RSA keys
PRIVATE_KEY_PATH = Path(os.getenv("JWT_SECRET_KEY", "app/security/keys/private.pem"))
PUBLIC_KEY_PATH = Path(os.getenv("JWT_PUBLIC_KEY", "app/security/keys/public.pem"))

with open(PRIVATE_KEY_PATH, "rb") as f:
    PRIVATE_KEY = f.read()

with open(PUBLIC_KEY_PATH, "rb") as f:
    PUBLIC_KEY = f.read()

ALGORITHM = os.getenv("JWT_ALGORITHM", "RS256")

def create_access_token(subject: str, extra: dict = {}, expires_minutes: int = 60):
    payload = {
        "sub": subject,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=expires_minutes),
        "iat": datetime.now(timezone.utc),
        **extra
    }
    return jwt.encode(payload, PRIVATE_KEY, algorithm=ALGORITHM)


#not used in the current code but kept for reference
#im storing refresh tokens in DB instead because of revocation needs.
def create_refresh_token(subject: str, extra: dict = {}, expires_days: int = 7):
    payload = {
        "sub": subject,
        "exp": datetime.now(timezone.utc) + timedelta(days=expires_days),
        "iat": datetime.now(timezone.utc),
        **extra
    }
    return jwt.encode(payload, PRIVATE_KEY, algorithm=ALGORITHM)


# Verify JWT token for access to protected routes
def verify_token(token: str):
    try:
        payload = jwt.decode(token, PUBLIC_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise Exception("Token expired")
    except jwt.InvalidTokenError:
        raise Exception("Invalid token")

# Get public keys in JWKS format for token verification
def get_public_keys_jwks():
    with open(PUBLIC_KEY_PATH, "rb") as f:
        public_key = serialization.load_pem_public_key(f.read(), backend=default_backend())

    numbers = public_key.public_numbers()
    n = base64.urlsafe_b64encode(numbers.n.to_bytes((numbers.n.bit_length() + 7) // 8, "big")).rstrip(b"=").decode("utf-8")
    e = base64.urlsafe_b64encode(numbers.e.to_bytes((numbers.e.bit_length() + 7) // 8, "big")).rstrip(b"=").decode("utf-8")

    jwks = {
        "keys": [
            {
                "kty": "RSA",
                "use": "sig",
                "kid": "1",
                "alg": "RS256",
                "n": n,
                "e": e
            }
        ]
    }
    return jwks