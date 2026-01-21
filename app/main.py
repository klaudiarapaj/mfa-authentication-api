from fastapi import FastAPI
from contextlib import asynccontextmanager
import asyncio

from app.routes import auth, keys, verify, protected
from app.database import Base, engine
from app.utils.session_cleanup import cleanup_expired_sessions


async def cleanup_loop():
    """
    Periodically removes expired MFA sessions and refresh tokens.
    Runs for the lifetime of the application.
    """
    while True:
        try:
            cleanup_expired_sessions()
        except Exception as e:
            print(f"⚠️ Cleanup error: {e}")

        await asyncio.sleep(600)  # 10 minutes


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup
    Base.metadata.create_all(bind=engine)
    print("📦 Database tables ensured.")

    # Start background cleanup task
    cleanup_task = asyncio.create_task(cleanup_loop())
    print("🧭 Cleanup background task started.")

    yield

    # Shutdown
    cleanup_task.cancel()
    print("🧹 Cleanup task stopped.")


app = FastAPI(
    title="MFA Authentication API",
    lifespan=lifespan
)


# Root endpoint
@app.get("/")
async def root():
    return {"message": "Welcome to this MFA Authentication API by Klaudia Rapaj"}

# Include routers
app.include_router(auth.router, prefix="/auth", tags=["Auth"])
app.include_router(verify.router, prefix="/verify", tags=["Verification"])
app.include_router(keys.router, prefix="/keys", tags=["Keys"])
app.include_router(protected.router, prefix="", tags=["Protected"])
