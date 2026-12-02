# MEDIA MARKET

A full-stack accessories storefront: Flutter/Android customer app, Flask REST API, PostgreSQL-backed catalog and orders, OTP authentication, and a separate protected web admin. The API and admin dashboard deploy together as a Render web service; Android releases are built by GitHub Actions.

> **Deployment status:** source, migrations, app configuration and CI are included. Real OTP delivery and online settlement require merchant credentials and provider-side callback registration. The app deliberately does not fabricate delivered SMS or successful payments. The public API URL defaults to `https://media-market-qjky.onrender.com`; set the GitHub Actions variable `API_BASE_URL` if your deployed Render URL differs. The Flutter client adds the backend `/api` prefix to API requests automatically.

## Repository map

```text
.
├── android_app/                 Flutter application and Android Gradle project
│   ├── lib/                     App screens, REST client, branding
│   └── android/                 Android manifest, Gradle and Kotlin entry point
├── backend/
│   ├── app/                     Flask app, SQLAlchemy models, REST routes, integrations
│   ├── migrations/              Alembic / Flask-Migrate revisions
│   ├── tests/                   Backend API tests
│   ├── requirements.txt
│   ├── wsgi.py
│   └── .env.example
├── admin/                       Responsive, secure web admin dashboard
├── brand/                       MEDIA MARKET SVG logo
├── scripts/prepare_android_wrapper.sh
├── .github/workflows/build-apk.yml
├── render.yaml
└── README.md
```

## Implemented

- **Android customer app:** animated brand launch, phone registration/login, six-digit OTP UI and resend timer, secure local token storage, catalog search/category/stock/price filters, product details and stock, favorites, bag quantities/removal/totals, saved delivery addresses, checkout, order history/status/payment tracking, profile editing and logout/revocation.
- **Flask API:** versioned-by-prefix REST routes for auth/profile, products/categories, addresses, cart, favorites, orders, payments, admin and health. Bearer JWT authentication, administrator role checks, password hashing for admin provisioning, validation, JSON errors, CORS configuration and request size limits.
- **Relational database:** User (unique optional Telegram identity), Admin, Product, Category, ProductImage, Cart, CartItem, Favorite, Address, Order, OrderItem, Payment, OTPVerification, TelegramAuthChallenge and RevokedToken. Alembic migrations ship in `backend/migrations/`; Postgres is the deployment database and SQLite is convenient for local work. Checkout locks the cart and decrements stock conditionally to avoid overselling.
- **Telegram authentication:** one-use bot deep links, a webhook guarded by Telegram's secret-token header, explicit own-contact sharing and phone match, Telegram-account-to-customer uniqueness, HMAC-digested six-digit OTPs, 3-minute expiry, 60-second resend cooldown, five attempts and a temporary lock. `OTP_MODE=telegram` disables the old SMS endpoint; Eskiz integration remains available but unused unless explicitly selected.
- **Payments:** Payme checkout link and authenticated JSON-RPC callback; Click hosted-checkout parameters plus signature-verified prepare/complete callbacks. Provider transaction IDs are unique/idempotent. Orders become paid **only** after a valid provider callback. Missing merchant setup returns a clear service error.
- **Admin web dashboard:** independent admin sign-in; customer/product/order/revenue KPIs; product create/edit/archive, stock/price/category controls and image uploads; category CRUD; searchable/filterable orders, customer/delivery details and order status changes. Payment settlement cannot be manually forged as `paid`.
- **Deployment/CI:** Render blueprint for web service, PostgreSQL and persistent image disk; Gunicorn; GitHub Actions analyzer/release APK workflow with downloadable artifact.

## Local backend

Python 3.11+ is recommended.

```bash
python -m venv .venv
# Linux/macOS
. .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp backend/.env.example backend/.env
```

Set `SECRET_KEY`, `JWT_SECRET`, `ADMIN_PHONE`, and a unique `ADMIN_PASSWORD` of at least 12 characters in `backend/.env`. The supported default authentication mode is `OTP_MODE=telegram`; the Telegram bot token is server-only and the bot sends a code only after the user presses Start and explicitly shares their own matching contact. The backend rejects the legacy SMS OTP endpoint while Telegram mode is active. Eskiz remains available as a separately configured alternative only if you intentionally switch `OTP_MODE=eskiz`; console OTP is development-only and is not used by this Telegram flow.

```bash
cd backend
# load environment values from backend/.env (Flask/python-dotenv is installed)
set -a; . ./.env; set +a                 # bash/zsh
flask --app wsgi db upgrade
flask --app wsgi seed
flask --app wsgi seed-admin
flask --app wsgi run --host 0.0.0.0 --port 5000
```

The default development database is SQLite in Flask's instance directory. The application creates that directory before SQLite is opened. Render production requires a PostgreSQL `DATABASE_URL` (Neon is supported); startup fails clearly instead of silently falling back to an ephemeral SQLite file. SQLite on Render is not made persistent by the uploads disk. Migration changes should be generated from `backend/` with `flask --app wsgi db migrate -m "describe change"`, reviewed, and committed; do not use `create_all()` as a production migration strategy. Render runs `backend/render_migrate.sh` in both pre-deploy and server startup. The script pins `FLASK_APP=wsgi` and `migrations/`, prints safe target metadata and each migration step, runs Alembic upgrade/current/check, then verifies `/api/health` before Gunicorn can start. A failure is logged and stops startup; upgrades do not reset existing rows. The `/health` endpoint returns HTTP 503 and lists missing model tables if the deployed schema is incomplete. For a live Telegram webhook, configure the public HTTPS URL and run `flask --app wsgi telegram-set-webhook`; the Render start command runs and verifies this automatically. Localhost webhooks are not publicly reachable by Telegram.

- Store API: `http://127.0.0.1:5000/api`
- Health: `http://127.0.0.1:5000/api/health`
- Endpoint index: `http://127.0.0.1:5000/api/docs`
- Admin portal: `http://127.0.0.1:5000/admin`

For Android Emulator local-backend builds, pass `--dart-define=API_BASE_URL=http://10.0.2.2:5000`. The debug Android manifest permits local cleartext HTTP; release builds disable cleartext traffic and should use HTTPS.

### Tests

```bash
cd backend
python -m unittest discover -s tests -v
```

## Flutter / Android

Install Flutter stable and Android SDK/JDK 17. The checked-in Gradle project is compatible with the Flutter Gradle plugin. The standard Gradle wrapper JAR is generated from Flutter's Android scaffold (rather than committed as a binary); prepare it locally with `bash scripts/prepare_android_wrapper.sh` before building.

```bash
# Run from the repository root
bash scripts/prepare_android_wrapper.sh
cd android_app
flutter pub get
flutter analyze --fatal-infos
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:5000
flutter build apk --release --dart-define=API_BASE_URL=https://YOUR-RENDER-SERVICE.onrender.com
```

The release APK is an installable debug-key-signed build for CI/testing. Before publishing through Google Play, configure a privately held upload keystore and signing secrets; never commit the keystore or passwords.

## Render deployment

1. Create/sync the Render Blueprint and review `render.yaml`. It declares `media-market-api`, retains the existing Render-managed PostgreSQL resource, a persistent disk for uploaded product images, Gunicorn startup, health checks and Alembic pre-deploy migrations. The web service's `DATABASE_URL` is deliberately `sync: false` so it can be set to Neon without committing credentials; configure it in Render → service → Environment.
2. Before the first successful deploy, set the unsynced service variables `ADMIN_PHONE`, `ADMIN_PASSWORD` (12+ chars), `TELEGRAM_BOT_TOKEN`, and `TELEGRAM_WEBHOOK_SECRET` in Render. The Blueprint sets `TELEGRAM_BOT_USERNAME=MediaMarketUzBot` and defaults `TELEGRAM_WEBHOOK_URL` to `https://media-market-qjky.onrender.com/api/telegram/webhook`; change that URL only if Render shows a different public service domain. Render generates distinct `SECRET_KEY` and `JWT_SECRET` values. The pre-deploy command runs migrations, seeds the eight Uzbek starter categories, and provisions/updates the admin using a **hashed** password. Set Render's Root Directory to `backend` and `FLASK_APP=wsgi`. Set `DATABASE_URL` to the Neon-provided PostgreSQL URI (direct or pooled), preserving its `sslmode=require` option; the app normalizes `postgresql://` and `postgres://` to SQLAlchemy's `postgresql+psycopg://`. Never commit the URI. The Start Command runs `bash render_migrate.sh`, verifies the Telegram webhook, then starts Gunicorn with `wsgi:app`; the script explicitly checks the working directory and `migrations/env.py`, prints migration progress, and exits on migration/health errors so Gunicorn cannot start over an incomplete schema. No `create_all()` or destructive reset is used.
3. The `render.yaml` service is `media-market-api`; its configured public URL is `https://media-market-qjky.onrender.com`. Use the actual URL shown in the Render dashboard if it differs. Set `CORS_ORIGINS` to the admin/customer web origins you operate (the mobile application does not rely on browser CORS). `*` is the blueprint default for the public mobile API; narrow it when embedding web clients.
4. Open `https://YOUR-SERVICE.onrender.com/admin` and sign in with the provisioned administrator phone/password. Product uploads are stored on the configured persistent disk and served under `/uploads/`.

### Environment variables

| Variable | Required / purpose |
|---|---|
| `DATABASE_URL` | Neon/PostgreSQL URL with TLS enabled (for Neon, retain `sslmode=require`); configured in Render, never committed. SQLite is the local default. `postgres://` and `postgresql://` are normalized to Psycopg 3. |
| `SECRET_KEY` | Flask secret and OTP HMAC key. Use a unique 32+ character secret. |
| `JWT_SECRET` | Separate JWT signing secret, unique and 32+ characters. Production startup refuses missing, weak or identical secrets. |
| `FLASK_ENV` | Set to `production` on Render; use `development` locally. |
| `CORS_ORIGINS` | Comma-separated browser origins; configure for your web clients. |
| `ADMIN_PHONE`, `ADMIN_PASSWORD` | Bootstrap administrator credentials. Password must be 12+ characters; stored in the database as a Werkzeug password hash. |
| `OTP_MODE` | `telegram` is the configured default; legacy SMS OTP is disabled in this mode. `eskiz` remains an optional alternative; `console` is development-only. |
| `TELEGRAM_BOT_TOKEN` | BotFather token; server-only Render secret, never add to Flutter, Git, or Actions variables. |
| `TELEGRAM_BOT_USERNAME` | Bot username without `@`; Render Blueprint sets `MediaMarketUzBot` and `/start` links use that account. |
| `TELEGRAM_WEBHOOK_SECRET` | Random secret of 32–256 letters, digits, `_` or `-`; Telegram sends it in `X-Telegram-Bot-Api-Secret-Token`. |
| `TELEGRAM_WEBHOOK_URL` | Public HTTPS URL ending in `/api/telegram/webhook`; `telegram-set-webhook` registers and verifies it on service startup. |
| `OTP_TTL_SECONDS`, `OTP_RESEND_SECONDS`, `OTP_MAX_ATTEMPTS` | Legacy Eskiz OTP configuration. Telegram OTP uses fixed 180-second code expiry, 60-second resend cooldown and five wrong attempts followed by a 3-minute lock. |
| `ESKIZ_EMAIL`, `ESKIZ_PASSWORD`, `ESKIZ_FROM` | Retained for the optional Eskiz provider only; not needed when `OTP_MODE=telegram`. |
| `PAYME_MERCHANT_ID`, `PAYME_SECRET_KEY`, `PAYME_TEST_MODE` | Payme merchant identifier, callback Basic-auth secret and sandbox/live selector. Never ship these to Android. |
| `CLICK_MERCHANT_ID`, `CLICK_SERVICE_ID`, `CLICK_SECRET_KEY` | Click merchant/service credentials used to validate signed callbacks. |
| `CLICK_TEST_MODE`, `CLICK_CHECKOUT_URL` | In test mode, supply the sandbox checkout URL issued by Click. Live mode uses Click hosted checkout unless a URL is explicitly supplied. No guessed sandbox URL is used. |
| `UPLOAD_FOLDER` | Optional image storage location; Render defaults to `uploads` on the mounted persistent disk. |

## Telegram OTP flow and webhook

The app starts a Telegram challenge at `POST /api/auth/telegram/start` and launches a one-time `https://t.me/BOT?start=...` link. The customer must press **Start** and then Telegram's **share my phone** button. The backend accepts only a contact whose `user_id` equals the webhook sender and whose phone exactly matches the `+998` number entered in the app; only then does it send a real six-digit code through Bot API `sendMessage`. Telegram account IDs are uniquely linked to customer accounts after OTP verification. The bot cannot send messages just from a phone number, and no code is generated/delivered by SMS in `OTP_MODE=telegram`.

A Telegram contact is an explicit proof that the logged-in Telegram account shares the requested phone according to Telegram; it is not a separate carrier/SIM verification. If a stronger phone ownership proof is required beyond Telegram's own contact identity, a separate verified phone provider is necessary. The backend never assumes phone ownership from the Telegram username or user ID alone.

`POST /api/auth/telegram/resend` invalidates the old link/code after the 60-second cooldown and returns a new one-use bot link. The user must press Start and share their own contact again. `GET /api/auth/telegram/status` powers the app's waiting indicator. Codes are HMAC-digested in PostgreSQL, expire in 180 seconds and allow five attempts before a temporary lock. The webhook rejects requests unless Telegram's `X-Telegram-Bot-Api-Secret-Token` header matches the server-only `TELEGRAM_WEBHOOK_SECRET`.

Create the bot in BotFather. In Render → service → Environment, enter the real `TELEGRAM_BOT_TOKEN`; do not place the token in Flutter, Git, or GitHub Actions variables. The Blueprint configures the username as `MediaMarketUzBot` (BotFather's `@` is omitted) and uses the HTTPS callback `https://media-market-qjky.onrender.com/api/telegram/webhook`; if the actual Render service domain differs, update `TELEGRAM_WEBHOOK_URL` to that domain. Generate the webhook secret locally with `python -c "import secrets; print(secrets.token_urlsafe(32))"` and store it as `TELEGRAM_WEBHOOK_SECRET`. On startup, the service calls `getMe`, `setWebhook`, then `getWebhookInfo`; startup fails closed if the token, username, URL or webhook registration is invalid. A valid BotFather token must be entered in Render before Telegram OTP can send real messages.

## Payme and Click setup

Credentials and merchant onboarding are external prerequisites. Configure provider callbacks to the exact HTTPS URLs below and use the matching test/live secrets:

- **Payme:** `POST https://YOUR-SERVICE.onrender.com/api/payments/payme/callback`. Callback Basic authorization is checked against `Paycom:<PAYME_SECRET_KEY>`. The callback implements transaction checking, creation, perform, cancel and status responses; amount is checked in tiyin against the stored order/payment amount. Use the merchant-provided sandbox identifier/key while `PAYME_TEST_MODE=true`; switch the flag only with live credentials and callback registration verified.
- **Click:** `POST https://YOUR-SERVICE.onrender.com/api/payments/click/prepare` and `/api/payments/click/complete`. Register both with Click and use its issued service/merchant secret. `CLICK_TEST_MODE=true` requires `CLICK_CHECKOUT_URL` from Click's sandbox setup; configure the hosted checkout base URL without query parameters. The app does not invent or simulate Click's sandbox URL.
- The app creates a pending payment intent and opens the provider checkout. No client-side action or redirect marks an order paid. Provider callbacks verify signatures/credentials, amounts and transaction identity before setting `payment_status=paid`. For production, complete provider onboarding, test success/failure/cancel and duplicate callbacks in sandbox, then switch to live credentials. Payment refunds/chargebacks require merchant-side handling.

## GitHub Actions APK build

`.github/workflows/build-apk.yml` runs on pushes to `main` and on manual `workflow_dispatch`. It installs Flutter stable and Java 17, generates the Gradle wrapper JAR, gets packages, runs `flutter analyze --fatal-infos`, builds a release APK and uploads `Media-Market.apk`.

- To run manually: GitHub → **Actions** → **Android APK** → **Run workflow**.
- Optional: add repository variable `API_BASE_URL` (Settings → Secrets and variables → Actions → Variables) with the public HTTPS Render API root, without a trailing slash. If omitted, the Android client uses the default Render service URL in `Api.baseUrl`.
- Download path: open the completed workflow run → **Artifacts** → `Media-Market-apk` → download the ZIP → extract `Media-Market.apk`. It is an Actions artifact, not a tracked repository file. Artifacts are retained for 30 days.

## API reference

See [`docs/API.md`](docs/API.md) for endpoint methods, payloads, status semantics and authentication. `/api/docs` returns the API endpoint index. All admin routes require a provisioned administrator JWT; customer routes requiring sign-in use a customer/admin JWT.

## Production readiness notes

This repository implements the application and integration boundaries, but production operations still require real provider/merchant accounts, credentials, callback allowlisting and sandbox acceptance. Add monitoring/backups and a managed object-storage/CDN plan before scaling image volume. Configure Android store signing privately before Play publication. Do not commit `.env`, production secrets, APK signing files, database files or customer data.
