"""Telegram deep-link/contact verification for customer authentication.

The bot never initiates chats by phone. A user must open the bot, press Start,
and explicitly share their own Telegram contact before a hashed OTP is sent.
"""
import hashlib
import hmac
import os
import re
import secrets
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

import requests
from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import create_access_token
from sqlalchemy import desc

from .models import db, TelegramAuthChallenge, User
from .routes.auth import normalize_phone

bp = Blueprint('telegram', __name__)
FLOW_TTL_SECONDS = 600
CODE_TTL_SECONDS = 180
RESEND_SECONDS = 60
MAX_ATTEMPTS = 5
LOCK_SECONDS = 180


def utcnow():
    return datetime.now(timezone.utc)


def as_utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def _secret_hash(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def _otp_hash(phone, code):
    secret = current_app.config['SECRET_KEY'].encode('utf-8')
    return hmac.new(secret, f'telegram:{phone}:{code}'.encode('utf-8'), hashlib.sha256).hexdigest()


def telegram_configured():
    token = os.getenv('TELEGRAM_BOT_TOKEN', '').strip()
    username = os.getenv('TELEGRAM_BOT_USERNAME', '').strip().lstrip('@')
    return bool(token and re.fullmatch(r'[A-Za-z0-9_]{5,32}', username))


def bot_url(start_token):
    username = os.getenv('TELEGRAM_BOT_USERNAME', '').strip().lstrip('@')
    return f'https://t.me/{username}?start={start_token}'


def telegram_api(method, payload):
    token = os.getenv('TELEGRAM_BOT_TOKEN', '').strip()
    if not token:
        raise RuntimeError('Telegram bot is not configured')
    try:
        response = requests.post(
            f'https://api.telegram.org/bot{token}/{method}',
            json=payload,
            timeout=12,
        )
        response.raise_for_status()
        body = response.json()
        if not isinstance(body, dict) or body.get('ok') is not True:
            raise RuntimeError('Telegram API rejected the request')
        return body.get('result')
    except (requests.RequestException, ValueError):
        # Never log or surface the request URL: it contains the bot token.
        current_app.logger.warning('Telegram API request failed (%s)', method)
        raise RuntimeError('Telegram service is temporarily unavailable') from None


def send_message(chat_id, text, reply_markup=None):
    payload = {'chat_id': chat_id, 'text': text}
    if reply_markup is not None:
        payload['reply_markup'] = reply_markup
    return telegram_api('sendMessage', payload)


def contact_keyboard():
    return {
        'keyboard': [[{'text': '📱 Telefon raqamimni ulashish', 'request_contact': True}]],
        'resize_keyboard': True,
        'one_time_keyboard': True,
        'input_field_placeholder': 'Telefon raqamingizni tasdiqlang',
    }


def normalize_telegram_phone(value):
    raw = str(value or '').strip()
    digits = re.sub(r'\D', '', raw)
    candidate = raw if raw.startswith('+') else f'+{digits}'
    return normalize_phone(candidate)


def _new_challenge(phone, purpose, full_name):
    now = utcnow()
    TelegramAuthChallenge.query.filter(TelegramAuthChallenge.expires_at < now - timedelta(days=1)).delete(synchronize_session=False)
    last = TelegramAuthChallenge.query.filter_by(phone=phone, purpose=purpose).order_by(desc(TelegramAuthChallenge.created_at)).first()
    if last:
        wait = RESEND_SECONDS - int((now - as_utc(last.last_sent_at)).total_seconds())
        if wait > 0:
            return None, wait
        # There can be only one live link per phone and purpose.
        TelegramAuthChallenge.query.filter_by(phone=phone, purpose=purpose, consumed_at=None).update(
            {'consumed_at': now}, synchronize_session=False)
    raw_start_token = secrets.token_urlsafe(32)
    challenge = TelegramAuthChallenge(
        id=secrets.token_urlsafe(24),
        phone=phone,
        purpose=purpose,
        full_name=full_name,
        start_token_hash=_secret_hash(raw_start_token),
        created_at=now,
        expires_at=now + timedelta(seconds=FLOW_TTL_SECONDS),
        last_sent_at=now,
    )
    db.session.add(challenge)
    db.session.commit()
    return (challenge, raw_start_token), 0


@bp.post('/api/auth/telegram/start')
def telegram_start():
    if not telegram_configured():
        return jsonify(error='Telegram bot sozlanmagan. Render sozlamalarini tekshiring.'), 503
    data = request.get_json(silent=True) or {}
    phone = normalize_phone(data.get('phone'))
    purpose = data.get('purpose', 'login')
    full_name = str(data.get('full_name', '')).strip()
    if not phone or not re.fullmatch(r'\+998\d{9}', phone):
        return jsonify(error='Telefon raqamini +998901234567 formatida kiriting.'), 400
    if purpose not in ('login', 'register'):
        return jsonify(error='Tasdiqlash turi noto‘g‘ri.'), 400
    if purpose == 'register' and not 2 <= len(full_name) <= 120:
        return jsonify(error='Ro‘yxatdan o‘tish uchun ism-sharifni kiriting.'), 400
    if purpose == 'login' and User.query.filter_by(phone=phone).first() is None:
        return jsonify(error='Bu raqamda akkaunt topilmadi. Avval ro‘yxatdan o‘ting.'), 404
    result, wait = _new_challenge(phone, purpose, full_name if purpose == 'register' else None)
    if wait:
        return jsonify(error='Yangi havola uchun biroz kuting.', retry_after=wait), 429
    challenge, raw_start_token = result
    return jsonify(
        challenge_id=challenge.id,
        telegram_url=bot_url(raw_start_token),
        expires_in=FLOW_TTL_SECONDS,
        resend_after=RESEND_SECONDS,
        message='Telegram botda Start tugmasini bosing va o‘z telefon raqamingizni ulashing.',
    ), 200


def _get_challenge(challenge_id, phone=None, lock=False):
    query = TelegramAuthChallenge.query.filter_by(id=str(challenge_id or ''))
    if lock:
        query = query.with_for_update()
    challenge = query.first()
    if challenge is None or (phone is not None and challenge.phone != phone):
        return None
    if challenge.consumed_at is not None or utcnow() > as_utc(challenge.expires_at):
        return None
    return challenge


@bp.get('/api/auth/telegram/status')
def telegram_status():
    challenge = _get_challenge(request.args.get('challenge_id'))
    if challenge is None:
        return jsonify(error='Tasdiqlash jarayoni tugagan. Qaytadan boshlang.'), 410
    now = utcnow()
    locked_until = as_utc(challenge.locked_until) if challenge.locked_until else None
    if locked_until and now < locked_until:
        state = 'locked'
    elif challenge.code_hash:
        code_expires = as_utc(challenge.code_expires_at) if challenge.code_expires_at else now
        state = 'code_sent' if now <= code_expires else 'code_expired'
    elif challenge.telegram_user_id:
        state = 'waiting_contact'
    else:
        state = 'waiting_start'
    response = jsonify(state=state, expires_in=max(0, int((as_utc(challenge.expires_at) - now).total_seconds())))
    response.headers['Cache-Control'] = 'no-store'
    return response


@bp.post('/api/auth/telegram/resend')
def telegram_resend():
    if not telegram_configured():
        return jsonify(error='Telegram bot sozlanmagan.'), 503
    data = request.get_json(silent=True) or {}
    phone = normalize_phone(data.get('phone'))
    challenge = _get_challenge(data.get('challenge_id'), phone, lock=True)
    if not phone or challenge is None:
        return jsonify(error='Tasdiqlash jarayoni tugagan. Qaytadan boshlang.'), 410
    now = utcnow()
    if challenge.locked_until and now < as_utc(challenge.locked_until):
        wait = max(1, int((as_utc(challenge.locked_until) - now).total_seconds()))
        return jsonify(error='Ko‘p xato urinish bo‘ldi. Birozdan keyin urinib ko‘ring.', retry_after=wait), 429
    wait = RESEND_SECONDS - int((now - as_utc(challenge.last_sent_at)).total_seconds())
    if wait > 0:
        return jsonify(error='Qayta yuborishdan oldin kuting.', retry_after=wait), 429
    raw_start_token = secrets.token_urlsafe(32)
    challenge.start_token_hash = _secret_hash(raw_start_token)
    challenge.expires_at = now + timedelta(seconds=FLOW_TTL_SECONDS)
    challenge.telegram_user_id = None
    challenge.start_used_at = None
    challenge.code_hash = None
    challenge.code_expires_at = None
    challenge.attempts = 0
    challenge.locked_until = None
    challenge.last_sent_at = now
    db.session.commit()
    return jsonify(
        challenge_id=challenge.id,
        telegram_url=bot_url(raw_start_token),
        resend_after=RESEND_SECONDS,
        expires_in=max(0, int((as_utc(challenge.expires_at) - now).total_seconds())),
        message='Yangi Telegram havolasini ochib, botga telefon raqamingizni yana ulashing.',
    )


@bp.post('/api/auth/telegram/verify')
def telegram_verify():
    data = request.get_json(silent=True) or {}
    phone = normalize_phone(data.get('phone'))
    code = str(data.get('code', '')).strip()
    challenge = _get_challenge(data.get('challenge_id'), phone, lock=True)
    if not phone or not re.fullmatch(r'\d{6}', code):
        return jsonify(error='Telefon va 6 xonali kodni to‘g‘ri kiriting.'), 400
    if challenge is None:
        return jsonify(error='Tasdiqlash havolasi muddati tugagan. Qaytadan boshlang.'), 410
    now = utcnow()
    if challenge.locked_until and now < as_utc(challenge.locked_until):
        wait = max(1, int((as_utc(challenge.locked_until) - now).total_seconds()))
        return jsonify(error='5 marta xato urinish. Vaqtincha bloklandi.', retry_after=wait), 429
    if challenge.attempts >= MAX_ATTEMPTS:
        return jsonify(error='Yangi kod so‘rang. Eski kod bloklangan.', retry_after=0), 429
    if not challenge.telegram_user_id or not challenge.code_hash:
        return jsonify(error='Avval Telegram botda telefon raqamingizni ulashing.'), 409
    if not challenge.code_expires_at or now > as_utc(challenge.code_expires_at):
        return jsonify(error='Kod muddati tugagan. Qayta kod so‘rang.'), 410
    if not hmac.compare_digest(challenge.code_hash, _otp_hash(phone, code)):
        challenge.attempts += 1
        if challenge.attempts >= MAX_ATTEMPTS:
            challenge.locked_until = now + timedelta(seconds=LOCK_SECONDS)
        db.session.commit()
        if challenge.attempts >= MAX_ATTEMPTS:
            return jsonify(error='5 marta xato urinish. 3 daqiqaga vaqtincha bloklandi.', retry_after=LOCK_SECONDS), 429
        return jsonify(error=f'Kod noto‘g‘ri. Qolgan urinishlar: {MAX_ATTEMPTS - challenge.attempts}.'), 400

    telegram_id = str(challenge.telegram_user_id)
    user = User.query.filter_by(phone=phone).first()
    linked_user = User.query.filter_by(telegram_user_id=telegram_id).first()
    if linked_user is not None and (user is None or linked_user.id != user.id):
        return jsonify(error='Bu Telegram akkaunti boshqa MEDIA MARKET akkauntiga bog‘langan.'), 409
    if challenge.purpose == 'register':
        if user is not None:
            return jsonify(error='Bu telefon bilan akkaunt mavjud. Kirish bo‘limini tanlang.'), 409
        user = User(phone=phone, full_name=challenge.full_name or '', role='customer')
        db.session.add(user)
        db.session.flush()
    elif user is None:
        return jsonify(error='Akkaunt topilmadi. Avval ro‘yxatdan o‘ting.'), 404
    if user.telegram_user_id and user.telegram_user_id != telegram_id:
        return jsonify(error='Akkaunt boshqa Telegram akkauntiga bog‘langan.'), 409

    user.telegram_user_id = telegram_id
    challenge.consumed_at = now
    db.session.commit()
    access_token = create_access_token(identity=str(user.id), additional_claims={'role': user.role})
    return jsonify(access_token=access_token, user=user.public(), message='Telegram orqali tasdiqlandi.')


def _handle_start(message, raw_token):
    sender = message.get('from') or {}
    chat = message.get('chat') or {}
    sender_id = sender.get('id')
    if not sender_id or chat.get('type') != 'private' or chat.get('id') != sender_id:
        return
    if not raw_token or len(raw_token) > 128:
        send_message(sender_id, 'MEDIA MARKET tasdiqlashini boshlash uchun ilovadagi Telegram tugmasidan foydalaning.')
        return
    challenge = TelegramAuthChallenge.query.filter_by(start_token_hash=_secret_hash(raw_token)).with_for_update().first()
    now = utcnow()
    if challenge is None or challenge.consumed_at is not None or now > as_utc(challenge.expires_at):
        send_message(sender_id, 'Bu tasdiqlash havolasi eskirgan yoki ishlatilgan. Ilovadan yangi havola oling.')
        return
    if challenge.start_used_at is not None:
        send_message(sender_id, 'Bu bir martalik havola ishlatilgan. Ilovadan yangi Telegram tasdiqlash havolasini oling.')
        return
    if challenge.telegram_user_id and challenge.telegram_user_id != str(sender_id):
        send_message(sender_id, 'Bu havola boshqa Telegram sessiyasida ishlatilmoqda. Ilovadan yangi havola oling.')
        return
    challenge.telegram_user_id = str(sender_id)
    challenge.start_used_at = now
    db.session.commit()
    send_message(
        sender_id,
        'Telefon raqamini tasdiqlash uchun pastdagi tugmani bosing. Faqat o‘zingizning Telegram raqamingizni ulashing.',
        contact_keyboard(),
    )


def _handle_contact(message):
    sender = message.get('from') or {}
    chat = message.get('chat') or {}
    contact = message.get('contact') or {}
    sender_id = sender.get('id')
    if not sender_id or chat.get('type') != 'private' or chat.get('id') != sender_id:
        return
    challenge = TelegramAuthChallenge.query.filter_by(telegram_user_id=str(sender_id), consumed_at=None).order_by(desc(TelegramAuthChallenge.created_at)).with_for_update().first()
    if challenge is None or utcnow() > as_utc(challenge.expires_at):
        send_message(sender_id, 'Faol tasdiqlash topilmadi. Ilovadan Telegram orqali qaytadan boshlang.')
        return
    # Telegram must identify the shared contact as the sender's own account.
    if str(contact.get('user_id') or '') != str(sender_id):
        send_message(sender_id, 'Boshqa kishining kontaktini qabul qila olmaymiz. O‘z raqamingizni ulashish tugmasidan foydalaning.', contact_keyboard())
        return
    shared_phone = normalize_telegram_phone(contact.get('phone_number'))
    if not shared_phone or shared_phone != challenge.phone:
        send_message(sender_id, 'Telegramda ulashilgan raqam ilovadagi raqamga mos emas. Ilovadan +998 raqamingiz bilan qaytadan boshlang.')
        return
    if challenge.code_hash:
        if challenge.code_expires_at and utcnow() <= as_utc(challenge.code_expires_at):
            send_message(sender_id, 'Tasdiqlash kodi avval yuborilgan. Telegram chatidagi kodni ilovaga kiriting.')
        else:
            send_message(sender_id, 'Kod muddati tugagan. 60 soniyalik kutishdan so‘ng ilovadan yangi kod so‘rang.')
        return
    if challenge.locked_until and utcnow() < as_utc(challenge.locked_until):
        send_message(sender_id, 'Ko‘p xato urinish bo‘ldi. Blok muddati tugagach ilovadan qayta kod so‘rang.')
        return

    code = f'{secrets.randbelow(1_000_000):06d}'
    now = utcnow()
    challenge.code_hash = _otp_hash(challenge.phone, code)
    challenge.code_expires_at = now + timedelta(seconds=CODE_TTL_SECONDS)
    challenge.last_sent_at = now
    challenge.attempts = 0
    challenge.locked_until = None
    db.session.commit()
    try:
        send_message(sender_id, f'MEDIA MARKET tasdiqlash kodi: {code}\nKod 3 daqiqada tugaydi. Uni hech kimga bermang.')
    except RuntimeError:
        challenge.code_hash = None
        challenge.code_expires_at = None
        db.session.commit()
        raise


@bp.post('/api/telegram/webhook')
def telegram_webhook():
    expected = os.getenv('TELEGRAM_WEBHOOK_SECRET', '').strip()
    supplied = request.headers.get('X-Telegram-Bot-Api-Secret-Token', '')
    if not expected:
        return jsonify(error='Telegram webhook sozlanmagan.'), 503
    if not supplied or not hmac.compare_digest(expected, supplied):
        return jsonify(error='Unauthorized webhook request.'), 401
    update = request.get_json(silent=True)
    if not isinstance(update, dict):
        return jsonify(error='JSON update kutilmoqda.'), 400
    message = update.get('message')
    if not isinstance(message, dict):
        return jsonify(ok=True), 200
    text = str(message.get('text') or '').strip()
    try:
        if text.startswith('/start'):
            parts = text.split(maxsplit=1)
            _handle_start(message, parts[1] if len(parts) == 2 else None)
        elif isinstance(message.get('contact'), dict):
            _handle_contact(message)
    except RuntimeError:
        db.session.rollback()
        # Non-2xx asks Telegram to retry transient Bot API/database failures.
        current_app.logger.exception('Telegram update could not be processed')
        return jsonify(error='Telegram update could not be processed.'), 503
    except Exception:
        db.session.rollback()
        current_app.logger.exception('Unexpected Telegram webhook error')
        return jsonify(error='Telegram update could not be processed.'), 500
    return jsonify(ok=True), 200


def configure_webhook():
    if not telegram_configured():
        raise RuntimeError('Set TELEGRAM_BOT_TOKEN and TELEGRAM_BOT_USERNAME before configuring the Telegram webhook.')
    secret = os.getenv('TELEGRAM_WEBHOOK_SECRET', '').strip()
    webhook_url = os.getenv('TELEGRAM_WEBHOOK_URL', '').strip()
    parsed = urlparse(webhook_url)
    if len(secret) < 32 or not re.fullmatch(r'[A-Za-z0-9_-]{32,256}', secret):
        raise RuntimeError('TELEGRAM_WEBHOOK_SECRET must be 32-256 characters using letters, digits, underscore or hyphen.')
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.path != '/api/telegram/webhook' or parsed.query or parsed.fragment:
        raise RuntimeError('TELEGRAM_WEBHOOK_URL must be the HTTPS URL ending in /api/telegram/webhook.')
    bot = telegram_api('getMe', {})
    expected_name = os.getenv('TELEGRAM_BOT_USERNAME', '').strip().lstrip('@')
    if not bot or bot.get('username', '').lower() != expected_name.lower():
        raise RuntimeError('TELEGRAM_BOT_USERNAME does not match the bot returned by Telegram getMe.')
    registration_started = int(time.time())
    telegram_api('setWebhook', {
        'url': webhook_url,
        'secret_token': secret,
        'allowed_updates': ['message'],
        'drop_pending_updates': False,
    })
    info = telegram_api('getWebhookInfo', {})
    recent_error = info.get('last_error_message') and int(info.get('last_error_date') or 0) >= registration_started
    if info.get('url') != webhook_url or recent_error:
        raise RuntimeError('Telegram webhook verification failed. Check the public Render URL, TLS and route availability.')
    return info
