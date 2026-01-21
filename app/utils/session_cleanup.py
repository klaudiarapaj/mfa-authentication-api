# app/utils/session_cleanup.py

from datetime import datetime, timezone
from app.database import SessionLocal
from app.models import SessionModel, RefreshToken


def cleanup_expired_sessions():
    """
    Deletes expired MFA sessions and refresh tokens.
    Runs independently from request lifecycle.
    """
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)

        db.query(SessionModel).filter(
            SessionModel.expires_at < now
        ).delete(synchronize_session=False)

        db.query(RefreshToken).filter(
            RefreshToken.expires_at < now
        ).delete(synchronize_session=False)

        db.commit()
    finally:
        db.close()
