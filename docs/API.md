# MEDIA MARKET REST API

Base path: `/api`. JSON is used for request/response bodies except the admin image upload. Errors are `{ "error": "…" }` unless a provider callback protocol specifies another response. Authenticated requests use `Authorization: Bearer <access_token>`. JWT lifetime is 12 hours; `/auth/logout` revokes the current token in the database.

## Authentication and profile

| Method | Path | Auth | Request / response |
|---|---|---|---|
| POST | `/auth/telegram/start` | No | `{phone: "+998901234567", purpose: "login"|"register", full_name?}`. Creates a short-lived one-time bot deep link and returns `{challenge_id, telegram_url, expires_in, resend_after}`. |
| GET | `/auth/telegram/status?challenge_id=…` | No | Returns `waiting_start`, `waiting_contact`, `code_sent`, `code_expired` or `locked`; challenge ID is an opaque bearer secret. |
| POST | `/auth/telegram/verify` | No | `{challenge_id, phone, code}`. Checks the hashed six-digit code and returns `{access_token, user}`; links the Telegram account uniquely to the verified phone account. |
| POST | `/auth/telegram/resend` | No | `{challenge_id, phone}`. After the 60-second cooldown, invalidates the old deep link/code and returns a new `telegram_url`. The user must press Start and share their own matching contact again. |
| POST | `/auth/otp` | No | Legacy Eskiz-only endpoint. Returns 503 while `OTP_MODE=telegram`; it does not issue a code or fake SMS in Telegram mode. |
| POST | `/auth/verify` | No | Legacy Eskiz verification endpoint; returns 503 when `OTP_MODE=telegram`. |
| POST | `/auth/admin-login` | No | `{phone, password}`; requires an existing, provisioned Admin record and the hash-verified password. Returns `{access_token, user}`. |
| GET | `/auth/me` | Yes | Current account. |
| PATCH | `/auth/me` | Yes | `{full_name}`. |
| POST | `/auth/logout` | Yes | Revokes the JWT JTI; remove the token from the client as well. |

Phone numbers for Telegram login must be `+998` plus nine digits. Telegram bots cannot initiate a chat by phone: the customer must open the one-time `t.me` deep link, press **Start**, then tap Telegram's `request_contact` button. The webhook accepts only `X-Telegram-Bot-Api-Secret-Token` matching `TELEGRAM_WEBHOOK_SECRET`. The contact must carry the sender's own Telegram user ID and exactly match the requested phone before the bot sends an OTP. The Telegram flow uses a random 6-digit code, HMAC-SHA256 digest at rest, 180-second expiry, 60-second resend cooldown, five attempts and a 3-minute lock. Each deep link is one-use and expires in ten minutes. Telegram identity is attached to at most one customer account. A Telegram account is not treated as proof of a phone until the user explicitly shares Telegram's own contact and the backend checks both contact owner ID and phone.

## Catalog, wishlist and cart

| Method | Path | Auth | Details |
|---|---|---|---|
| GET | `/products` | No | `q`, `category_id`, `in_stock=true`, `min_price`, `max_price` query filters. Returns `{items:[product]}`. |
| GET | `/products/{product_id}` | No | One active product. |
| GET | `/categories` | No | Active catalog taxonomy. |
| GET | `/favorites` | Yes | Current user's favorite products. |
| POST | `/favorites/{product_id}` | Yes | Add (idempotent). |
| DELETE | `/favorites/{product_id}` | Yes | Remove. |
| GET | `/cart` | Yes | `{cart:{items:[{product, quantity, subtotal}], total}}`. |
| POST | `/cart/items` | Yes | `{product_id, quantity?}`; checks active product and stock. |
| PATCH | `/cart/items/{product_id}` | Yes | `{quantity}`; zero/negative removes. |
| DELETE | `/cart/items/{product_id}` | Yes | Remove item. |

Product fields: `id`, `category_id`, `category`, `name`, `description`, `price` (UZS), `stock`, `image_url`, `active`.

## Delivery and orders

| Method | Path | Auth | Details |
|---|---|---|---|
| GET | `/addresses` | Yes | Current user's saved addresses. |
| POST | `/addresses` | Yes | `{recipient, phone, city, street, instructions?}`. |
| POST | `/orders` | Yes | `{address_id}` or `{recipient, phone, delivery_address}`. Atomically checks/decrements stock, snapshots line prices and empties the cart. New order/payment state is `Yangi` / `pending`. |
| GET | `/orders` | Yes | Current user's order history. |
| GET | `/orders/{order_id}` | Yes | One owned order with item, delivery and payment state. |

Order states: `Yangi`, `Tasdiqlangan`, `Tayyorlanmoqda`, `Yetkazilmoqda`, `Yetkazildi`, `Bekor qilindi`. Cancellation after a verified payment is blocked until a refund is handled. Cancelling an unpaid order returns its reserved stock.

## Payment integrations

| Method | Path | Auth | Details |
|---|---|---|---|
| POST | `/payments/initialize` | Yes | `{provider: "payme"|"click", order_id}`. Creates/reuses an intent and returns `{payment_id, provider, amount, payment_url, status}`. An unconfigured provider returns 503; initializing never marks an order paid. |
| POST | `/payments/payme/callback` | Provider Basic auth | Payme JSON-RPC callback. Authenticates `Paycom:<PAYME_SECRET_KEY>`, matches order/payment, checks tiyin amount and transaction identity before state transitions. |
| POST | `/payments/click/prepare` | Click signature | Click prepare form/callback. Checks MD5 signature, amount and duplicate transaction IDs. |
| POST | `/payments/click/complete` | Click signature | Click complete callback. Checks signature and existing prepared transaction before setting paid/failed. |

Use provider sandbox credentials and callback URLs before live enablement. See the README's **Payme and Click setup** section. Callback signature validation is intentionally strict: malformed or unauthenticated callbacks must not alter order state.

## Administrator routes

All require an administrator JWT **and** an active `Admin` database record.

| Method | Path | Details |
|---|---|---|
| GET | `/admin/stats` | Customer, product, order counts and verified paid revenue. |
| GET | `/admin/products` | All products, including hidden/archived. |
| POST | `/admin/products` | Create `{name, description?, price, stock, category_id?, image_url?, active?}`. |
| PUT | `/admin/products/{id}` | Edit product. |
| DELETE | `/admin/products/{id}` | Archive/hide product; preserves order history. |
| GET | `/admin/categories` | All categories. |
| POST | `/admin/categories` | Create `{name}`. |
| PUT | `/admin/categories/{id}` | Rename category. |
| DELETE | `/admin/categories/{id}` | Delete only if no products reference it. |
| GET | `/admin/orders` | Search `q` across customer/recipient/phone, filter `status`; max 500 newest. |
| PATCH | `/admin/orders/{id}` | `{status? , payment_status?}`. Allowed order/payment states are validated. The endpoint refuses `payment_status=paid` unless a verified provider `Payment` exists. |
| POST | `/admin/uploads` | Multipart `file` image upload (PNG/JPG/WebP, request max 8 MB); returns a `/uploads/...` URL. Use durable object storage/CDN for high-volume deployments. |

## Operations

- `GET /health` and `GET /api/health` return JSON process/database readiness.
- `POST /api/telegram/webhook` is Telegram's webhook endpoint. Configure it with the Render command `flask --app wsgi telegram-set-webhook`; never call it from the Android app.
- `GET /docs` (actual path `/api/docs`) returns a lightweight endpoint index. This Markdown file is the complete payload/behavior reference.
- `flask --app wsgi db upgrade` applies migrations; `flask --app wsgi seed` idempotently inserts the eight starter categories; `flask --app wsgi seed-admin` provisions or updates the configured administrator.
- Common HTTP errors: 400 invalid input, 401 invalid webhook secret or JWT, 403 role denied, 404 missing resource, 409 stock/account-link/state conflict, 410 expired/consumed Telegram flow or code, 429 cooldown/attempt lock, 503 missing Telegram credentials or unavailable Bot API/payment integration.
