# MEDIA MARKET

A full-stack accessories storefront: Flutter/Android customer app, Flask REST API, PostgreSQL-backed catalog and orders, OTP authentication, and a separate protected web admin. The API and admin dashboard deploy together as a Render web service; Android releases are built by GitHub Actions.

> **Deployment status:** source, migrations, app configuration and CI are included. Real OTP delivery and online settlement require merchant credentials and provider-side callback registration. The app deliberately does not fabricate delivered SMS or successful payments. The initial public API URL defaults to `https://media-market-api.onrender.com`; set the GitHub Actions variable `API_BASE_URL` if your deployed Render URL differs.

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
- **Relational database:** User, Admin, Product, Category, ProductImage, Cart, CartItem, Favorite, Address, Order, OrderItem, Payment, OTPVerification and RevokedToken. Alembic migrations ship in `backend/migrations/`; Postgres is the deployment database and SQLite is convenient for local work. Checkout locks the cart and decrements stock conditionally to avoid overselling.
- **SMS:** `SmsProvider` abstraction, explicit local console provider, and Eskiz API provider; short-lived HMAC-digested OTPs, one-time use, expiry, resend cooldown and attempt caps. The code is never returned in an API response.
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

Set `SECRET_KEY`, `JWT_SECRET`, `ADMIN_PHONE`, and a unique `ADMIN_PASSWORD` of at least 12 characters in `backend/.env`. For local OTP testing use `OTP_MODE=console` and `FLASK_ENV=development`; the development provider prints the one-time code to the API terminal, never to the HTTP response. Do not use console mode in production. To enable real delivery use `OTP_MODE=eskiz` and valid Eskiz credentials.

```bash
cd backend
# load environment values from backend/.env (Flask/python-dotenv is installed)
set -a; . ./.env; set +a                 # bash/zsh
flask --app wsgi db upgrade
flask --app wsgi seed
flask --app wsgi seed-admin
flask --app wsgi run --host 0.0.0.0 --port 5000
```

The default development database is SQLite in Flask's instance directory. Use a PostgreSQL `DATABASE_URL` to develop against Postgres. Migration changes should be generated from `backend/` with `flask --app wsgi db migrate -m "describe change"`, reviewed, and committed; do not use `create_all()` as a production migration strategy.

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

1. Create a Render Blueprint from this repository and review `render.yaml`. It declares `media-market-api`, a managed PostgreSQL database, a persistent disk for uploaded product images, Gunicorn startup, health checks and Alembic pre-deploy migrations.
2. Before the first successful deploy, set the required unsynced service variables `ADMIN_PHONE` and `ADMIN_PASSWORD` (12+ chars) in Render. Add Eskiz and Payme/Click credentials only when those provider services are enabled. Render generates distinct `SECRET_KEY` and `JWT_SECRET` values. The deploy hook runs migrations, seeds the eight Uzbek starter categories, and provisions/updates the admin using a **hashed** password.
3. The `render.yaml` service is `media-market-api`; its default URL is usually `https://media-market-api.onrender.com`. Use the actual URL shown in the Render dashboard if it differs. Set `CORS_ORIGINS` to the admin/customer web origins you operate (the mobile application does not rely on browser CORS). `*` is the blueprint default for the public mobile API; narrow it when embedding web clients.
4. Open `https://YOUR-SERVICE.onrender.com/admin` and sign in with the provisioned administrator phone/password. Product uploads are stored on the configured persistent disk and served under `/uploads/`.

### Environment variables

| Variable | Required / purpose |
|---|---|
| `DATABASE_URL` | Render PostgreSQL connection URL; SQLite is the local default. `postgres://` and `postgresql://` are normalized to psycopg 3. |
| `SECRET_KEY` | Flask secret and OTP HMAC key. Use a unique 32+ character secret. |
| `JWT_SECRET` | Separate JWT signing secret, unique and 32+ characters. Production startup refuses missing, weak or identical secrets. |
| `FLASK_ENV` | Set to `production` on Render; use `development` locally. |
| `CORS_ORIGINS` | Comma-separated browser origins; configure for your web clients. |
| `ADMIN_PHONE`, `ADMIN_PASSWORD` | Bootstrap administrator credentials. Password must be 12+ characters; stored in the database as a Werkzeug password hash. |
| `OTP_MODE` | `console` only for local development, or `eskiz` for real SMS. |
| `OTP_TTL_SECONDS`, `OTP_RESEND_SECONDS`, `OTP_MAX_ATTEMPTS` | OTP lifetime (default 300), cooldown (60), and attempts per code (5). |
| `ESKIZ_EMAIL`, `ESKIZ_PASSWORD`, `ESKIZ_FROM` | Eskiz credentials and approved sender ID. Required for `OTP_MODE=eskiz`. |
| `PAYME_MERCHANT_ID`, `PAYME_SECRET_KEY`, `PAYME_TEST_MODE` | Payme merchant identifier, callback Basic-auth secret and sandbox/live selector. Never ship these to Android. |
| `CLICK_MERCHANT_ID`, `CLICK_SERVICE_ID`, `CLICK_SECRET_KEY` | Click merchant/service credentials used to validate signed callbacks. |
| `CLICK_TEST_MODE`, `CLICK_CHECKOUT_URL` | In test mode, supply the sandbox checkout URL issued by Click. Live mode uses Click hosted checkout unless a URL is explicitly supplied. No guessed sandbox URL is used. |
| `UPLOAD_FOLDER` | Optional image storage location; Render defaults to `uploads` on the mounted persistent disk. |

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
