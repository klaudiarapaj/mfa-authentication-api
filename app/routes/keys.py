from fastapi import APIRouter
from app.security.jwt_handler import get_public_keys_jwks

# Router for public keys
router = APIRouter()

# Endpoint to get public keys in JWKS format
@router.get("")
def public_keys():
    # returns mapping kid -> public PEM
    return get_public_keys_jwks()
