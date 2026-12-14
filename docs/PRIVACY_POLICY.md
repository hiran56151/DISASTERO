# DISASTERO — Privacy Policy & Data Handling Documentation

1. **Minimal Data Collection**: DISASTERO allows manual district and location selection without requesting browser GPS or location permissions.
2. **Client-Local Personalization**: Saved monitoring locations, language preference (`en`, `hi`, `or`, `te`), theme choice, accessibility preferences, and checklist progress are stored strictly in browser `localStorage` on your device.
3. **Authentication Data (Administrative Accounts Only)**: Public users do not need accounts. Optional administrative accounts use Argon2 password hashes and stateless JWT bearer tokens for RBAC verification.
4. **No Third-Party Tracking**: DISASTERO embeds no third-party advertising trackers or behavioral analytics scripts. External calls go strictly to configured weather/alert endpoints (`api.open-meteo.com`, `power.larc.nasa.gov`, `sachet.ndma.gov.in`, and optional user-configured AI provider).
5. **Security & Redaction**: Server logs redact bearer tokens and API credentials.
