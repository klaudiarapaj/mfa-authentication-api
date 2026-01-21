from sqlalchemy import Column, String, DateTime, Integer
from app.database import Base


class SessionModel(Base):
    """
    Represents an in-progress MFA session.
    Short-lived, deleted once MFA completes or expires.
    """

    __tablename__ = "sessions"

    session_id = Column(String(64), primary_key=True, index=True)

    # User identification
    email = Column(String(255), index=True, nullable=False)
    # Current step in the MFA process
    step = Column(String(50), nullable=False)

    # Email verification
    code = Column(String(10), nullable=True)

    # Challenges (math, word, etc.)
    challenge_question = Column(String(255), nullable=True)
    challenge_answer = Column(String(50), nullable=True)

    # Security / rate limiting
    failed_attempts = Column(Integer, default=0)
    resend_count = Column(Integer, default=0)

    # Timing
    expires_at = Column(DateTime(timezone=True), nullable=False)
    last_request_at = Column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return (
            f"<SessionModel("
            f"email={self.email}, "
            f"step={self.step}, "
            f"expires_at={self.expires_at}"
            f")>"
        )
