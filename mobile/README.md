# mobile/ — AREA Android client

Native mobile client built with **Expo (React Native)** and TypeScript. It consumes and monitors workflows: list, enable/disable, and view what they did. **Building workflows is out of scope** here (web only).

## Why Expo and not Capacitor

A real native client with its own codebase, native accessibility (TalkBack), and the same language and React model as the web client. Full rationale and trade-offs: `docs/` (front-end selection, section 10).

## Stack

| Concern       | Choice                                                       |
| ------------- | ------------------------------------------------------------ |
| Framework     | Expo (React Native), TypeScript                              |
| OAuth / OIDC  | `expo-auth-session` (PKCE, redirect back to the app)         |
| Token storage | `expo-secure-store` (Android Keystore)                       |
| API client    | Typed client generated from the server's OpenAPI description |
| Target        | Android (iOS is a bonus)                                     |

## Server address

The application server address is **editable in the app** and stored on the device. It is never fixed at build time.

## Reproducible APK

EAS Build compiles in Expo's cloud, which does not meet the Docker Compose requirement. The APK is built locally in a Docker image that contains the Android SDK.

## Scope and requirements

- Screens: registration, login, services, workflow list (enable/disable), execution history.
- WCAG AA and at least two languages on the main flow.
- Business logic stays on the server.
