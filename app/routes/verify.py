from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database import SessionLocal
from app.services import verify_service

# Router setup
router = APIRouter()

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Pydantic models
class VerifyCodeRequest(BaseModel):
    session_token: str
    code: str

class VerifyCaptchaRequest(BaseModel):
    session_token: str
    captcha_token: str

class VerifyMathRequest(BaseModel):
    session_token: str
    answer: str

class VerifyWordRequest(BaseModel):
    session_token: str
    answer: str

# Routes

# Verify the code sent to the user
@router.post("/code")
def verify_code(request: VerifyCodeRequest, db: Session = Depends(get_db)):
    try:
        return verify_service.verify_code(request.session_token, request.code, db)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Verify that the user is not a bot via captcha
@router.post("/captcha")
def verify_captcha(request: VerifyCaptchaRequest, db: Session = Depends(get_db)):
    try:
        return verify_service.verify_captcha(request.session_token, request.captcha_token, db)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Verify that the user can solve a math problem
@router.post("/math")
def verify_math(request: VerifyMathRequest, db: Session = Depends(get_db)):
    try:
        return verify_service.verify_math(request.session_token, request.answer, db)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Verify that the user can solve a word problem
@router.post("/word")
def verify_word(request: VerifyWordRequest, db: Session = Depends(get_db)):
    try:
        return verify_service.verify_word(request.session_token, request.answer, db)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
