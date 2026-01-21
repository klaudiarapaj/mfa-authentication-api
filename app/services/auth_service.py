import os
from sqlalchemy.orm import Session
from app.models import SessionModel, RefreshToken
from app.security.jwt_handler import create_access_token
from app.utils.email_sender import send_email 
import secrets, datetime, random, string
from datetime import timezone

# Environment variable to control test mode
TEST_MODE = os.getenv("TEST_MODE", "true").lower() == "true"

def generate_verification_code(length: int = 6) -> str:
    if TEST_MODE:
        return "123456"  # ✅ fixed test code
    return ''.join(random.choices(string.digits, k=length))

# MFA Logic
def start_mfa_logic(email: str, db: Session) -> dict:
    """Starts or resends MFA session for a given email"""
    now = datetime.datetime.now(timezone.utc)
    session = db.query(SessionModel).filter(SessionModel.email == email).first()

    # Check cooldowns and limits
    # If session exists, check last request time and resend count
    if session:
        last_request = session.last_request_at or now
        last_request = last_request.replace(tzinfo=timezone.utc) if last_request.tzinfo is None else last_request
        seconds_since_last = (now - last_request).total_seconds()

        if seconds_since_last < 60:
            raise Exception("Please wait before requesting another code.")
        if session.resend_count >= 3:
            if seconds_since_last < 300:
                raise Exception("Too many attempts. Try again in 5 minutes.")
            else:
                db.delete(session)
                db.commit()
                session = None

    # Create or update session
    if not session:
        # Create new session
        session_id = secrets.token_urlsafe(16)
        code = generate_verification_code()
        expiry = now + datetime.timedelta(minutes=5)

        session = SessionModel(
            session_id=session_id,
            email=email,
            step="email_verification",
            code=code,
            expires_at=expiry,
            resend_count=1,
            last_request_at=now
        )
        db.add(session)
        db.commit()
    else:
        # Update existing session
        code = generate_verification_code()
        session.code = code
        session.expires_at = now + datetime.timedelta(minutes=5)
        session.resend_count += 1
        session.last_request_at = now
        db.commit()
        session_id = session.session_id

    # Send email
    send_email(
        email,
        "Your MFA Verification Code",
        f"Hello,\n\nYour verification code is: {code}\n\nIt expires in 5 minutes."
    )

    # Return session info
    return {
        "message": "Verification code sent to email.",
        "session_token": session.session_id, 
        "next_step": "/verify/code"}

# Complete MFA Logic
def generate_tokens_for_session(session: SessionModel, db: Session) -> dict:
    """Generate access & refresh tokens for a completed MFA session"""
    now = datetime.datetime.now(datetime.timezone.utc)

    # Access token
    access_token = create_access_token(
        subject=session.email,
        extra={"email": session.email, "mfa": True, "jti": secrets.token_hex(16)},
        expires_minutes=60
    )

    # Refresh token
    refresh_token_str = secrets.token_urlsafe(64)
    refresh_token = RefreshToken(
        user_email=session.email,
        token=refresh_token_str,
        expires_at=now + datetime.timedelta(days=7),
        created_at=now,
        revoked=False
    )
    # Add refresh token to DB, needed for rotation later
    db.add(refresh_token)

    # Remove session
    db.delete(session)
    db.commit()

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": 60*60,
        "refresh_token": refresh_token_str
    }

# Refresh Access Token Logic
def refresh_access_token_logic(refresh_token_str: str, db: Session) -> dict:
    """Rotate refresh token and return new access token"""
    now = datetime.datetime.now(datetime.timezone.utc)

    # Validate existing refresh token
    token_row = db.query(RefreshToken).filter(
        RefreshToken.token == refresh_token_str,
        RefreshToken.revoked == False,
        RefreshToken.expires_at > now
    ).first()

    if not token_row:
        raise Exception("Invalid or expired refresh token.")

    # Revoke old
    token_row.revoked = True

    # New refresh token
    new_refresh_token_str = secrets.token_urlsafe(64)
    new_refresh_token = RefreshToken(
        user_email=token_row.user_email,
        token=new_refresh_token_str,
        expires_at=now + datetime.timedelta(days=7),
        created_at=now,
        revoked=False
    )
    # Add new refresh token to DB
    db.add(new_refresh_token)

    # New access token
    access_token = create_access_token(
        subject=token_row.user_email,
        extra={"email": token_row.user_email, "mfa": True, "jti": secrets.token_hex(16)},
        expires_minutes=60
    )

    db.commit()

    # Return new tokens
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": 60*60,
        "refresh_token": new_refresh_token_str
    }
