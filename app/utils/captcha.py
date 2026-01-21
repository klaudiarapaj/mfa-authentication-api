import requests
import os
from dotenv import load_dotenv

load_dotenv()

RECAPTCHA_SECRET = os.getenv("RECAPTCHA_SECRET_KEY")
TEST_MODE = os.getenv("TEST_MODE", "true").lower() == "true"


def verify_recaptcha(token: str) -> bool:
    """
    Verifies Google reCAPTCHA token.

    - In TEST_MODE: only accepts token "TEST123"
    - In PROD: verifies against Google API
    """

    # 🧪 Test mode bypass
    if TEST_MODE:
        return token == "TEST123"

    if not RECAPTCHA_SECRET:
        print("⚠️ reCAPTCHA secret not configured")
        return False

    url = "https://www.google.com/recaptcha/api/siteverify"
    data = {
        "secret": RECAPTCHA_SECRET,
        "response": token,
    }

    try:
        response = requests.post(url, data=data, timeout=5)
        result = response.json()
        return result.get("success", False)
    except Exception as e:
        print(f"❌ reCAPTCHA verification failed: {e}")
        return False
