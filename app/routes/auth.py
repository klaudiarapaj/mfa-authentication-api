from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from app.database import SessionLocal
from app.services import auth_service

# Router setup
router = APIRouter()

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Pydantic models
class StartMFARequest(BaseModel):
    email: EmailStr

class AccessTokenRequest(BaseModel):
    session_token: str

class RefreshTokenRequest(BaseModel):
    refresh_token: str

# Routes

# Start MFA process
@router.post("/start")
def start_mfa(request: StartMFARequest, db: Session = Depends(get_db)):
    try:
        return auth_service.start_mfa_logic(request.email, db)
    except Exception as e:
        raise HTTPException(status_code=429, detail=str(e))

# Generate access token after word verification (last step)
@router.post("/accesstoken")
def generate_access_token(request: AccessTokenRequest, db: Session = Depends(get_db)):
    session = db.query(auth_service.SessionModel).filter(
        auth_service.SessionModel.session_id == request.session_token
    ).first()
    if not session or session.step != "word_verified":
        raise HTTPException(status_code=400, detail="Invalid or incomplete session.")

    return auth_service.generate_tokens_for_session(session, db)

# Refresh access token
@router.post("/refreshtoken")
def refresh_access_token(request: RefreshTokenRequest, db: Session = Depends(get_db)):
    try:
        return auth_service.refresh_access_token_logic(request.refresh_token, db)
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))
