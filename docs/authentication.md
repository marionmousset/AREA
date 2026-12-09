# Authentication decision

## Local accounts

Users sign in with their username or email and their password. Passwords are stored
as Argon2 hashes and are never included in API responses. Invalid credentials and
disabled accounts return the same `401` response.

New local accounts remain pending until email confirmation. Registration sends a
signed confirmation link valid for 24 hours. Opening the link displays a confirmation
form; the account is only confirmed after an explicit submit, so automated email-link
scanners do not confirm accounts by visiting the link. Resend requests are limited to
one email per account per minute and return a generic response to avoid exposing
whether an email address has an account.

Configure `AREA_SMTP_HOST`, `AREA_SMTP_PORT`, `AREA_SMTP_USERNAME`,
`AREA_SMTP_PASSWORD`, `AREA_SMTP_STARTTLS`, `AREA_EMAIL_FROM`, and `AREA_PUBLIC_API_URL`
to send email. Registration returns `503` if SMTP delivery fails and does not create
the account. Existing accounts are marked verified by the feature migration to
preserve their ability to sign in; newly seeded admin accounts are also verified.

## Web and mobile sessions

The API issues short-lived, signed JWT access tokens (HS256), using `AREA_SECRET_KEY`
and the configured `AREA_ACCESS_TOKEN_EXPIRE_MINUTES` lifetime (30 minutes by default).
The token contains the user ID as `sub`; protected endpoints resolve the user on every
request and reject disabled or deleted accounts.

- Web clients request a `web` login. The API sets an `area_session` cookie with
  `HttpOnly`, `SameSite=Lax`, and the API path. It is marked `Secure` in production.
  The token is not returned in the response body. Web requests that need the cookie
  must include credentials, and the server must be configured with explicit CORS
  origins.
- Mobile clients request a `mobile` login. The API returns the token as a Bearer
  access token; the client should keep it in platform-secure storage and send it in
  the `Authorization` header.
- `GET /api/v1/auth/me` validates either the cookie or a Bearer token.
- `POST /api/v1/auth/logout` clears the web cookie. Mobile clients discard their
  token locally.
- `POST /api/v1/auth/resend-confirmation` requests a new confirmation email.

This is a stateless access-token strategy: there are no refresh tokens or server-side
revocation list. Logging out does not invalidate a copied token; it remains usable
until its short expiry. Production traffic must use HTTPS. Cookie authentication
uses `SameSite=Lax`; any future cross-site cookie deployment must revisit CSRF
protection and cookie settings.
