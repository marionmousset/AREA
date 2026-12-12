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

## Connecting OAuth2 services

Authenticated clients start a service connection with
`GET /api/v1/subscriptions/{service_id}/authorize`. The provider returns to the
matching `/callback` endpoint; a signed, short-lived state binds the response to the
initiating AREA user. `GET /api/v1/subscriptions` reports connected services and
granted scopes without exposing credentials, and `DELETE /api/v1/subscriptions/{service_id}`
disconnects one.

Configure `AREA_GOOGLE__CLIENT_ID` and `AREA_GOOGLE__CLIENT_SECRET` for Google Calendar
(service id `calendar`, with read/write access to events) and Gmail (service id `gmail`,
with read-only access to email). These services share the same Google OAuth application
but use separate subscriptions and scopes. Enable both the Google Calendar API and
Gmail API in Google Cloud and register both callback URIs, built from `AREA_PUBLIC_API_URL`:
`/api/v1/subscriptions/calendar/callback` and `/api/v1/subscriptions/gmail/callback`.
Leave `AREA_GOOGLE__REDIRECT_URI` unset because the two services require different callback paths.
`AREA_MICROSOFT__CLIENT_ID` and `AREA_MICROSOFT__CLIENT_SECRET` for Outlook, or
`AREA_GITHUB__CLIENT_ID` and `AREA_GITHUB__CLIENT_SECRET` for GitHub. Register the
matching callback URI built from `AREA_PUBLIC_API_URL` and
`/api/v1/subscriptions/{service_id}/callback`, or set the provider-specific
`AREA_<PROVIDER>__REDIRECT_URI` when a provider has a single service. Tokens are encrypted at rest using a key derived
from `AREA_SECRET_KEY`. Hooks use `app.hooks.oauth_tokens.get_hook_access_token`,
which refreshes expiring credentials before returning them.

The authorization endpoint accepts `client=web` or `client=mobile`. The default is
`mobile` for compatibility. A web authorization redirects to
`AREA_WEB_URL/services?connected=<service>` after the callback; a mobile authorization
redirects to `mobile://services?connected=<service>`.
