# API Constraints & Rate Limits

This document details all constraints, rate limits, expiration times, retry policies, and security measures for each endpoint in the MFA Authentication API.

## Table of Contents

- [Authentication Endpoints](#authentication-endpoints)
- [Verification Endpoints](#verification-endpoints)
- [Token Endpoints](#token-endpoints)
- [Public Endpoints](#public-endpoints)
- [General Constraints](#general-constraints)

---

## Authentication Endpoints

### POST `/auth/start`

**Purpose:** Initiates MFA process by sending verification code to email.

#### Rate Limits & Cooldowns
- **Minimum cooldown between requests:** 60 seconds
  - Error: `"Please wait before requesting another code."` (HTTP 429)
  - Applies to requests for the same email address

#### Resend Limits
- **Maximum resend attempts:** 3 per session
- **After 3 resends:** 5-minute lockout period
  - Error: `"Too many attempts. Try again in 5 minutes."` (HTTP 429)
  - Session is deleted after lockout expires, allowing new session creation

#### Expiration Times
- **Email verification code:** 5 minutes
- **Session expiration:** 5 minutes (from creation or last code generation)
- **Session expiration extension:** +5 minutes after each successful verification step

#### Retry Policy
- Failed requests due to cooldown: Wait 60 seconds before retrying
- Failed requests due to resend limit: Wait 5 minutes before retrying
- After lockout expires: Session is deleted, new session can be created

#### Notes
- In TEST_MODE: Code is always `"123456"`
- Each resend generates a new code and resets expiration timer
- `resend_count` increments with each request (including initial request)

---

## Verification Endpoints

### POST `/verify/code`

**Purpose:** Verifies the email verification code.

#### Failed Attempt Limits
- **Maximum failed attempts:** 3 per session
- **After 3 failures:** Session is deleted, MFA must be restarted
  - Error: `"Too many failed attempts. Please restart MFA."` (HTTP 400)

#### Attempt Counter
- Failed attempts increment `failed_attempts` counter
- Error message includes: `"Invalid code. Attempts left: {N}"`
- Counter resets to 0 on successful verification

#### Expiration Times
- **Code expiration:** 5 minutes (from when code was generated)
- **Session expiration:** Extended by +5 minutes on successful verification

#### Retry Policy
- Up to 3 attempts allowed per session
- After 3 failures: Must restart MFA flow from `/auth/start`
- No cooldown between attempts (can retry immediately)

#### Notes
- Code is case-sensitive
- Session must be in `"email_verification"` step
- Expired sessions are automatically deleted

---

### POST `/verify/captcha`

**Purpose:** Verifies CAPTCHA challenge.

#### Failed Attempt Limits
- **Maximum failed attempts:** 3 per session
- **After 3 failures:** Session is deleted, MFA must be restarted
  - Error: `"Too many failed attempts. Please restart MFA."` (HTTP 400)

#### Attempt Counter
- Failed attempts increment `failed_attempts` counter
- Error message includes: `"Invalid CAPTCHA. Attempts left: {N}"`
- Counter resets to 0 on successful verification

#### Expiration Times
- **Session expiration:** Extended by +5 minutes on successful verification

#### Retry Policy
- Up to 3 attempts allowed per session
- After 3 failures: Must restart MFA flow from `/auth/start`
- No cooldown between attempts

#### TEST_MODE Behavior
- **TEST_MODE enabled:** Accepts `"TEST123"` as valid captcha token
- **TEST_MODE disabled:** Requires valid reCAPTCHA token from Google

#### Notes
- Session must be in `"code_verified"` step
- Math challenge is generated automatically after successful CAPTCHA verification

---

### POST `/verify/math`

**Purpose:** Verifies answer to math challenge.

#### Failed Attempt Limits
- **Maximum failed attempts:** 3 per session
- **After 3 failures:** Session is deleted, MFA must be restarted
  - Error: `"Too many failed math attempts. Please restart MFA."` (HTTP 400)

#### Attempt Counter
- Failed attempts increment `failed_attempts` counter
- Error message includes: `"Incorrect answer. Attempts left: {N}"`
- Counter resets to 0 on successful verification

#### Challenge Details
- **Format:** Simple addition (`"What is {a} + {b}?"`)
- **Range:** Numbers between 1-10
- **Answer format:** String representation of sum (e.g., `"15"`)

#### Expiration Times
- **Session expiration:** Extended by +5 minutes on successful verification

#### Retry Policy
- Up to 3 attempts allowed per session
- After 3 failures: Must restart MFA flow from `/auth/start`
- No cooldown between attempts

#### Notes
- Session must be in `"captcha_verified"` step
- Answer is trimmed before comparison
- Word scramble challenge is generated automatically after successful math verification

---

### POST `/verify/word`

**Purpose:** Verifies answer to word scramble challenge (final verification step).

#### Failed Attempt Limits
- **Maximum failed attempts:** 3 per session
- **After 3 failures:** Session is deleted, MFA must be restarted
  - Error: `"Too many failed attempts. Please restart MFA."` (HTTP 400)

#### Attempt Counter
- Failed attempts increment `failed_attempts` counter
- Error message includes: `"Incorrect answer. Attempts left: {N}"`
- Counter resets to 0 on successful verification

#### Challenge Details
- **Word pool:** ONE, TWO, THREE, FOUR, FIVE, SIX, SEVEN, EIGHT, NINE, TEN
- **Answer format:** Case-insensitive comparison
- **Example:** `"Rearrange this word: EHTRE"` → Answer: `"THREE"`

#### Expiration Times
- **Session expiration:** Not extended (this is the final step)

#### Retry Policy
- Up to 3 attempts allowed per session
- After 3 failures: Must restart MFA flow from `/auth/start`
- No cooldown between attempts

#### Notes
- Session must be in `"math_verified"` step
- Answer comparison is case-insensitive
- After successful verification, session step becomes `"word_verified"` and is ready for access token generation

---

## Token Endpoints

### POST `/auth/accesstoken`

**Purpose:** Generates JWT access token and refresh token after completing all MFA steps.

#### Prerequisites
- Session must be in `"word_verified"` step
- Session must not be expired

#### Expiration Times
- **Access token (JWT):** 60 minutes
- **Refresh token:** 7 days
- **Access token expiration in response:** `expires_in: 3600` (seconds)

#### Token Details
- **Access token type:** JWT (RS256 algorithm)
- **Access token payload includes:**
  - `sub`: User email
  - `email`: User email
  - `mfa`: `true`
  - `jti`: Unique token identifier
  - `exp`: Expiration timestamp
  - `iat`: Issued at timestamp

#### Session Cleanup
- **Session deletion:** Session is deleted immediately after token generation
- Session cannot be reused after token generation

#### Retry Policy
- If session is invalid or expired: Must restart MFA flow
- No retry limit (but session is single-use)

#### Notes
- This endpoint consumes the session (deletes it)
- Refresh token is stored server-side and can be revoked
- Access token is stateless JWT (cannot be revoked until expiration)

---

### POST `/auth/refreshtoken`

**Purpose:** Refreshes access token using a valid refresh token (implements token rotation).

#### Refresh Token Validation
- Token must exist in database
- Token must not be revoked (`revoked = false`)
- Token must not be expired (`expires_at > now`)

#### Token Rotation
- **Old refresh token:** Automatically revoked on use
- **New refresh token:** Generated with 7-day expiration
- **New access token:** Generated with 60-minute expiration

#### Expiration Times
- **New access token (JWT):** 60 minutes
- **New refresh token:** 7 days
- **Access token expiration in response:** `expires_in: 3600` (seconds)

#### Failed Request Handling
- **Invalid/expired/revoked token:** Error `"Invalid or expired refresh token."` (HTTP 401)
- **No retry limit:** Can retry with valid token

#### Retry Policy
- If refresh token is invalid: Must complete MFA flow again to get new tokens
- No cooldown between attempts

#### Notes
- Refresh tokens are single-use (old token is revoked when new one is issued)
- This implements refresh token rotation for enhanced security
- Multiple refresh requests with same token will fail after first use

---

## Public Endpoints

### GET `/keys`

**Purpose:** Returns public keys in JWKS format for JWT verification.

#### Constraints
- **No rate limits**
- **No authentication required**
- **No expiration** (keys are static until regenerated)

#### Response Format
- JWKS (JSON Web Key Set) format
- Contains RSA public key parameters (`n`, `e`)
- Key ID (`kid`): `"1"`

#### Notes
- Public endpoint for token verification
- Keys are read from `app/security/keys/public.pem`
- Used by external services to verify JWT tokens

---

### GET `/protected`

**Purpose:** Example protected endpoint requiring valid JWT access token.

#### Authentication Requirements
- **Required header:** `Authorization: Bearer <access_token>`
- **Token validation:** JWT must be valid and not expired

#### Token Validation
- Token signature verified using public key
- Token expiration checked (`exp` claim)
- Token format validated

#### Failed Request Handling
- **Missing/invalid token:** Error `"Invalid token"` (HTTP 401)
- **Expired token:** Error `"Token expired"` (HTTP 401)

#### Expiration Times
- **Access token validity:** 60 minutes (from token generation)

#### Retry Policy
- If token expired: Use `/auth/refreshtoken` to get new access token
- If refresh token expired: Must complete MFA flow again

#### Notes
- This is an example endpoint demonstrating protected route access
- Token payload is returned in response for debugging purposes

---

## General Constraints

### Session Management

#### Session Lifecycle
- **Creation:** When `/auth/start` is called
- **Expiration:** 5 minutes from creation or last successful step
- **Extension:** +5 minutes after each successful verification step
- **Deletion:** 
  - After successful token generation (`/auth/accesstoken`)
  - After 3 failed attempts at any step
  - After expiration (automatic cleanup)

#### Session States (Steps)
1. `"email_verification"` - Initial state, waiting for email code
2. `"code_verified"` - Email code verified, waiting for CAPTCHA
3. `"captcha_verified"` - CAPTCHA verified, waiting for math challenge
4. `"math_verified"` - Math challenge solved, waiting for word challenge
5. `"word_verified"` - All challenges completed, ready for access token

#### Session Cleanup
- **Automatic cleanup:** Runs every 10 minutes (background task)
- **Cleanup scope:** Deletes expired sessions and expired refresh tokens
- **Manual cleanup:** Sessions deleted on failed attempts or after token generation

### Failed Attempts Counter

#### Behavior
- **Counter name:** `failed_attempts`
- **Maximum per step:** 3 attempts
- **Reset:** Counter resets to 0 after successful step completion
- **Persistence:** Counter persists across requests within same session
- **Action on max:** Session is deleted, MFA must be restarted

#### Steps with Attempt Limits
- Email code verification: 3 attempts
- CAPTCHA verification: 3 attempts
- Math challenge: 3 attempts
- Word challenge: 3 attempts

### Token Management

#### Access Tokens (JWT)
- **Type:** Stateless JWT (RS256)
- **Expiration:** 60 minutes
- **Revocation:** Cannot be revoked until expiration (stateless)
- **Storage:** Client-side (sent in Authorization header)
- **Verification:** Uses public key from `/keys` endpoint

#### Refresh Tokens
- **Type:** Opaque token (stored server-side)
- **Expiration:** 7 days
- **Revocation:** Can be revoked immediately (stored in database)
- **Storage:** Server-side database
- **Rotation:** Old token revoked when new one is issued

### Background Tasks

#### Session Cleanup Task
- **Frequency:** Every 10 minutes
- **Purpose:** Removes expired sessions and refresh tokens
- **Scope:** 
  - Sessions with `expires_at < now`
  - Refresh tokens with `expires_at < now`
- **Impact:** Prevents database bloat from expired records

### Error Handling

#### HTTP Status Codes
- **200:** Success
- **400:** Bad request (invalid input, expired session, too many attempts)
- **401:** Unauthorized (invalid/expired token)
- **429:** Too many requests (rate limit exceeded, cooldown active)

#### Error Response Format
- **Format:** JSON object with `detail` field
- **Example:** `{"detail": "Invalid code. Attempts left: 2"}`

### TEST_MODE Behavior

#### When TEST_MODE is enabled (`TEST_MODE=true`):
- **Email code:** Always `"123456"` (no actual email sent)
- **CAPTCHA:** Accepts `"TEST123"` as valid token
- **Email sending:** Code printed to console instead of sending email

#### When TEST_MODE is disabled (`TEST_MODE=false`):
- **Email code:** Random 6-digit code sent via email
- **CAPTCHA:** Requires valid reCAPTCHA token from Google
- **Email sending:** Actual email sent (requires EMAIL_ADDRESS and EMAIL_PASSWORD env vars)


