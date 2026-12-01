# MEDIA MARKET REST API

Base path: `/api`. JSON is used for request/response bodies except the admin image upload. Errors are `{ "error": "…" }` unless a provider callback protocol specifies another response. Authenticated requests use `Authorization: Bearer <access_token>`. JWT lifetime is 12 hours; `/auth/logout` revokes the current token in the database.

## Authentication and profile

| Method | Path | Auth | Request / response |
|---|---|---|---|
| POST | `/auth/otp` | No | `{phone: "+998901234567", purpose: "login"}` or `register`; returns send confirmation, TTL and resend cooldown. No OTP is returned. |
| POST | `/auth/verify` | No | `{phone, code: "123456", purpose, full_name?}`; `full_name` is required for a new registration. Returns `{access_token, user}`. |
| POST | `/auth/admin-login` | No | `{phone, password}`; requires an existing, provisioned Admin record and the hash-verified password. Returns `{access_token, user}`. |
| GET | `/auth/me` | Yes | Current account. |
| PATCH | `/auth/me` | Yes | `{full_name}`. |
| POST | `/auth/logout` | Yes | Revokes the JWT JTI; remove the token from the client as well. |

Phone numbers use E.164 format (`+` and 8–15 digits). OTP has a configurable expiry, resend cooldown, attempt ceiling, HMAC digest at rest and one-time consumption. Local console SMS mode is only available outside production.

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

- `GET /health` reports process health (actual path `/api/health`).
- `GET /docs` (actual path `/api/docs`) returns a lightweight endpoint index. This Markdown file is the complete payload/behavior reference.
- `flask --app wsgi db upgrade` applies migrations; `flask --app wsgi seed` idempotently inserts the eight starter categories; `flask --app wsgi seed-admin` provisions or updates the configured administrator.
- Common HTTP errors: 400 invalid input, 401 absent/invalid/expired/revoked JWT, 403 role denied, 404 missing resource, 409 stock/duplicate/state conflict, 429 OTP cooldown/attempt cap, 503 missing/unavailable SMS/payment integration.
