from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.security.jwt_handler import verify_token

# Define the router for protected routes
# For testing purposes, this route simply verifies the JWT token and returns a success message.
router = APIRouter()
security = HTTPBearer()  # expects Authorization: Bearer <token>

# Protected route example
@router.get("/protected")
def protected_route(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = verify_token(token)
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))

    return {
        "message": "You have access to this protected endpoint!",
        "user_payload": payload
    }
