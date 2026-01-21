from sqlalchemy.orm import Session
from app.models import SessionModel
import datetime, random
from datetime import timezone
from app.utils.captcha import verify_recaptcha
import os

# Determine if we are in test mode
TEST_MODE = os.getenv("TEST_MODE", "true").lower() == "true"

# Helper functions to manage session and verification steps

# Retrieve session and check expiration
def get_session(db: Session, session_token: str) -> SessionModel:
    session = db.query(SessionModel).filter(SessionModel.session_id == session_token).first()
    if not session:
        raise Exception("Session not found")
    now = datetime.datetime.now(timezone.utc)
    expires_at = session.expires_at.replace(tzinfo=timezone.utc) if session.expires_at.tzinfo is None else session.expires_at
    if expires_at < now:
        db.delete(session)
        db.commit()
        raise Exception("Session expired")
    return session

# Check if current step matches expected step
def check_step(session: SessionModel, expected_step: str):
    if session.step != expected_step:
        raise Exception(f"Invalid step: {session.step}")

# Check if failed attempts exceed maximum allowed
def check_attempts(session: SessionModel, db: Session, max_attempts: int = 3):
    if session.failed_attempts >= max_attempts:
        db.delete(session)
        db.commit()
        raise Exception(f"Too many failed attempts. Please restart MFA.")

# Verification functions for each step
def verify_code(session_token: str, code: str, db: Session) -> dict:
    session = get_session(db, session_token)
    check_step(session, "email_verification")
    check_attempts(session, db)

    # Verify code
    if session.code != code:
        session.failed_attempts += 1
        db.commit()
        attempts_left = 3 - session.failed_attempts
        raise Exception(f"Invalid code. Attempts left: {attempts_left}")

    # Code correct → proceed to CAPTCHA
    session.step = "code_verified"
    session.failed_attempts = 0
    session.expires_at = datetime.datetime.now(timezone.utc) + datetime.timedelta(minutes=5)
    db.commit()
    return {
        "message": "Email verification successful. Proceed to CAPTCHA challenge.", 
        "next_step": "/verify/captcha", 
        "session_token": session.session_id}

# Verify CAPTCHA step
def verify_captcha(session_token: str, captcha_token: str, db: Session) -> dict:
    session = get_session(db, session_token)
    check_step(session, "code_verified")
    check_attempts(session, db)

    # Verify CAPTCHA
    valid = True
    if TEST_MODE:
        valid = captcha_token == "TEST123"
    else:
        valid = verify_recaptcha(captcha_token)

    if not valid:
        session.failed_attempts += 1
        db.commit()
        attempts_left = 3 - session.failed_attempts
        raise Exception(f"Invalid CAPTCHA. Attempts left: {attempts_left}")

    # Passed CAPTCHA → generate math challenge
    session.step = "captcha_verified"
    session.failed_attempts = 0
    session.expires_at = datetime.datetime.now(timezone.utc) + datetime.timedelta(minutes=5)
    a, b = random.randint(1, 10), random.randint(1, 10)
    session.challenge_question = f"What is {a} + {b}?"
    session.challenge_answer = str(a + b)
    db.commit()

    return {
        "message": "CAPTCHA verified. Proceed to solve the math challenge.",
        "next_step": "/verify/math",
        "session_token": session.session_id,
        "challenge": session.challenge_question
    }

# Verify math challenge step
def verify_math(session_token: str, answer: str, db: Session) -> dict:
    session = get_session(db, session_token)
    check_step(session, "captcha_verified")
    check_attempts(session, db)

    if session.challenge_answer != answer.strip():
        session.failed_attempts += 1
        db.commit()
        if session.failed_attempts >= 3:
            db.delete(session)
            db.commit()
            raise Exception("Too many failed math attempts. Please restart MFA.")
        raise Exception(f"Incorrect answer. Attempts left: {3 - session.failed_attempts}")

    # Math correct → generate word scramble challenge
    words = ["ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE", "TEN"]
    word = random.choice(words)
    scrambled = ''.join(random.sample(word, len(word)))
    if scrambled == word:
        scrambled = ''.join(random.sample(word, len(word)))
    
    session.step = "math_verified"
    session.challenge_question = f"Rearrange this word: {scrambled}"
    session.challenge_answer = word
    session.failed_attempts = 0
    session.expires_at = datetime.datetime.now(timezone.utc) + datetime.timedelta(minutes=5)
    db.commit()

    return {
        "message": "Math challenge solved successfully. Next: unscramble the word (topic:Numbers).",
        "next_step": "/verify/word",
        "challenge": session.challenge_question,
        "session_token": session.session_id
    }

# Verify word scramble challenge step
def verify_word(session_token: str, answer: str, db: Session) -> dict:
    session = get_session(db, session_token)
    check_step(session, "math_verified")
    check_attempts(session, db)
    
    if session.challenge_answer.upper() != answer.strip().upper():
        session.failed_attempts += 1
        db.commit()
        if session.failed_attempts >= 3:
            db.delete(session)
            db.commit()
            raise Exception("Too many failed attempts. Please restart MFA.")
        raise Exception(f"Incorrect answer. Attempts left: {3 - session.failed_attempts}")

    # Word correct → proceed to access token step
    session.step = "word_verified"
    session.failed_attempts = 0
    db.commit()

    return {
        "message": "Word challenge solved successfully. Proceed to access token generation.",
        "next_step": "/verify/accesstoken",
        "session_token": session.session_id
    }
