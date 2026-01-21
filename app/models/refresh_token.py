from sqlalchemy import Column, String, DateTime, Integer, Boolean
from app.database import Base


class RefreshToken(Base):
    """
    Opaque refresh token stored server-side.
    Used to mint new access tokens.
    """

    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, index=True)

    user_email = Column(String(255), index=True, nullable=False)

    # Opaque token (NOT a JWT)
    token = Column(String(512), unique=True, index=True, nullable=False)

    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)

    revoked = Column(Boolean, default=False, nullable=False)

    def __repr__(self) -> str:
        return (
            f"<RefreshToken("
            f"user_email={self.user_email}, "
            f"revoked={self.revoked}, "
            f"expires_at={self.expires_at}"
            f")>"
        )
