# MFA Authentication API (FastAPI)

## Project Overview

This project is a secure Multi-Factor Authentication (MFA) API built with FastAPI.
It has implemented concepts including email verification, challenge-based MFA, JWT access tokens, refresh token rotation, and public key exposure via JWKS.

The API is designed for educational purposes and follows security best practices
such as stateless JWT verification, short-lived MFA sessions, and token revocation.

## Features

- Email-based MFA initiation
- Step-based MFA flow (Email → CAPTCHA → Math → Word challenge)
- Short-lived MFA sessions with automatic cleanup
- JWT access tokens (RS256)
- Refresh token rotation and revocation
- Public JWKS endpoint (`/keys`) for token verification
- TEST_MODE for easy local and Docker testing

## Tech Stack

- FastAPI
- SQLAlchemy
- SQLite (default, zero configuration)
- JWT (RS256)
- Docker
- OpenSSL

## Prerequisites
To run this project locally, you need:

- Python 3.10 or newer
- pip (comes with Python)
- Git
- OpenSSL (preinstalled on macOS/Linux)

Optional (for Docker run only):
- Docker Desktop

## Setup steps

LOCAL SETUP
1. **Clone the repo**
git clone <repo-url>
cd mfa-fastapi-api

2. **Create & activate a virtual environment**
#### macOS / Linux
python3 -m venv venv
source venv/bin/activate

#### Windows
python -m venv venv
venv\Scripts\activate

3. **Install dependencies**
pip install --upgrade pip
pip install -r requirements.txt

4. **Generate PEM keys** (test keys):
#### macOS / Linux
mkdir -p app/security/keys
openssl genrsa -out app/security/keys/private.pem 2048
openssl rsa -in app/security/keys/private.pem -pubout -out app/security/keys/public.pem

#### Windows (PowerShell)
New-Item -ItemType Directory -Force -Path app\security\keys
openssl genrsa -out app\security\keys\private.pem 2048
openssl rsa -in app\security\keys\private.pem -pubout -out app\security\keys\public.pem

5. **Create .env** based on .env.example.
#### macOS / Linux
cp .env.example .env

#### Windows
copy .env.example .env

6. **Run the application**
uvicorn app.main:app --reload


DOCKER SETUP
1. **Clone the repo**
git clone <repo-url>
cd mfa-fastapi-api

2. **Generate PEM keys** (test keys):
#### macOS / Linux
mkdir -p app/security/keys
openssl genrsa -out app/security/keys/private.pem 2048
openssl rsa -in app/security/keys/private.pem -pubout -out app/security/keys/public.pem

#### Windows (PowerShell)
New-Item -ItemType Directory -Force -Path app\security\keys
openssl genrsa -out app\security\keys\private.pem 2048
openssl rsa -in app\security\keys\private.pem -pubout -out app\security\keys\public.pem

3. **Create .env** based on .env.example.
#### macOS / Linux
cp .env.example .env

#### Windows
copy .env.example .env

4. **Build Docker image** (inside project root):
docker build -t mfa-api .

5. **Run the container**:
#### macOS / Linux
docker run -p 8000:8000 \
  -v $(pwd):/app \
  -v $(pwd)/.env:/app/.env \
  mfa-api

#### Windows (PowerShell)
docker run -p 8000:8000 `
  -v ${PWD}:/app `
  -v ${PWD}/.env:/app/.env `
  mfa-api

## How to Use the API

Once the application is running, it will be available at `http://localhost:8000`.

### API Endpoints

#### 1. Start MFA Process
**POST** `/auth/start`

Initiates the MFA authentication flow by sending a verification code to the provided email.

**Request Body:**
```json
{
  "email": "user@example.com"
}
```

**Response:**
```json
{
  "session_token": "abc123...",
  "message": "Verification code sent to email"
}
```

#### 2. Verify Email Code
**POST** `/verify/code`

Verifies the code sent to the user's email.

**Request Body:**
```json
{
  "session_token": "abc123...",
  "code": "123456"
}
```

**Response:**
```json
{
  "session_token": "abc123...",
  "step": "captcha",
  "message": "Email verification successful. Proceed to CAPTCHA challenge.",
}
```

#### 3. Verify CAPTCHA
**POST** `/verify/captcha`

Verifies the CAPTCHA challenge. In TEST_MODE, token is TEST123.

**Request Body:**
```json
{
  "session_token": "abc123...",
  "captcha_token": "captcha_token_here"
}
```

**Response:**
```json
{
  "session_token": "abc123...",
  "step": "math",
  "message": "CAPTCHA verified. Proceed to solve the math challenge.",
  "challenge": "What is x + y?"
}
```

#### 4. Verify Math Challenge
**POST** `/verify/math`

Verifies the answer to a math problem challenge.

**Request Body:**
```json
{
  "session_token": "abc123...",
  "answer": "42"
}
```

**Response:**
```json
{
  "session_token": "abc123...",
  "step": "word",
  "message": "Math challenge solved. Please solve the word challenge."
}
```

#### 5. Verify Word Challenge
**POST** `/verify/word`

Verifies the answer to a word challenge (last step before getting access token).

**Request Body:**
```json
{
  "session_token": "abc123...",
  "answer": "correct_answer"
}
```

**Response:**
```json
{
  "session_token": "abc123...",
  "step": "word_verified",
  "message": "Word challenge solved successfully. Proceed to access token generation.",
}
```

#### 6. Get Access Token
**POST** `/auth/accesstoken`

Retrieves JWT access token and refresh token after completing all MFA steps.

**Request Body:**
```json
{
  "session_token": "abc123..."
}
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "refresh_token_here",
  "token_type": "bearer"
}
```

#### 7. Refresh Access Token
**POST** `/auth/refreshtoken`

Refreshes an expired access token using a valid refresh token.

**Request Body:**
```json
{
  "refresh_token": "refresh_token_here"
}
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "new_refresh_token_here",
  "token_type": "bearer"
}
```

#### 8. Get Public Keys (JWKS)
**GET** `/keys`

Returns public keys in JWKS format for JWT token verification.

**Response:**
```json
{
  "keys": [
    {
      "kid": "default",
      "kty": "RSA",
      "use": "sig",
      "n": "...",
      "e": "AQAB"
    }
  ]
}
```

#### 9. Protected Route (Example)
**GET** `/protected`

Example protected endpoint that requires a valid JWT access token.

**Headers:**
```
Authorization: Bearer <access_token>
```

**Response:**
```json
{
  "message": "You have access to this protected endpoint!",
  "user_payload": {
    "email": "user@example.com",
    "exp": 1234567890
  }
}
```

### Complete Authentication Flow Example

1. **Start MFA:**
   ```bash
   curl -X POST http://localhost:8000/auth/start \
     -H "Content-Type: application/json" \
     -d '{"email": "user@example.com"}'
   ```

2. **Verify Email Code:**
   ```bash
   curl -X POST http://localhost:8000/verify/code \
     -H "Content-Type: application/json" \
     -d '{"session_token": "your_session_token", "code": "123456"}'
   ```

3. **Verify CAPTCHA:**
   ```bash
   curl -X POST http://localhost:8000/verify/captcha \
     -H "Content-Type: application/json" \
     -d '{"session_token": "your_session_token", "captcha_token": "TEST123"}'
   ```

4. **Verify Math Challenge:**
   ```bash
   curl -X POST http://localhost:8000/verify/math \
     -H "Content-Type: application/json" \
     -d '{"session_token": "your_session_token", "answer": "42"}'
   ```

5. **Verify Word Challenge:**
   ```bash
   curl -X POST http://localhost:8000/verify/word \
     -H "Content-Type: application/json" \
     -d '{"session_token": "your_session_token", "answer": "correct_answer"}'
   ```

6. **Get Access Token:**
   ```bash
   curl -X POST http://localhost:8000/auth/accesstoken \
     -H "Content-Type: application/json" \
     -d '{"session_token": "your_session_token"}'
   ```

7. **Use Protected Route:**
   ```bash
   curl -X GET http://localhost:8000/protected \
     -H "Authorization: Bearer your_access_token"
   ```

### API Documentation

Once the server is running, you can access:
- **Interactive API Docs (Swagger UI):** `http://localhost:8000/docs`
- **Alternative API Docs (ReDoc):** `http://localhost:8000/redoc`

