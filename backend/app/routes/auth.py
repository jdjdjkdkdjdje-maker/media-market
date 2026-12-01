import hashlib, hmac, os, re, secrets
from datetime import datetime, timedelta, timezone
from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import create_access_token, jwt_required, get_jwt
from sqlalchemy import desc
from ..models import db, User, OTPVerification, RevokedToken
from ..security import current_user
from ..sms import get_sms_provider, SmsProviderError

bp = Blueprint('auth', __name__)
PHONE = re.compile(r'^\+[1-9]\d{7,14}$')

def normalize_phone(value):
    phone = re.sub(r'[\s()-]', '', str(value or ''))
    return phone if PHONE.fullmatch(phone) else None

def otp_digest(phone, code):
    key = current_app.config['SECRET_KEY'].encode()
    return hmac.new(key, f'{phone}:{code}'.encode(), hashlib.sha256).hexdigest()

@bp.post('/otp')
def request_otp():
    if os.getenv('OTP_MODE', '').lower() == 'telegram':
        return jsonify(error='SMS OTP is disabled. Use /api/auth/telegram/start for Telegram verification.'), 503
    data = request.get_json(silent=True) or {}
    phone = normalize_phone(data.get('phone'))
    if not phone: return jsonify(error='Phone must be in international format, for example +998901234567'), 400
    purpose = data.get('purpose', 'login')
    if purpose not in ('login', 'register'): return jsonify(error='Invalid OTP purpose'), 400
    now = datetime.now(timezone.utc)
    OTPVerification.query.filter(OTPVerification.expires_at < now-timedelta(hours=24)).delete(synchronize_session=False)
    latest = OTPVerification.query.filter_by(phone=phone, purpose=purpose).order_by(desc(OTPVerification.id)).first()
    if latest:
        sent = latest.last_sent_at
        if sent.tzinfo is None: sent = sent.replace(tzinfo=timezone.utc)
        wait = int(os.getenv('OTP_RESEND_SECONDS', '60')) - int((now-sent).total_seconds())
        if wait > 0: return jsonify(error='Please wait before requesting another code', retry_after=wait), 429
        # A newly sent code invalidates every earlier code for this phone and purpose.
        OTPVerification.query.filter_by(phone=phone, purpose=purpose, consumed_at=None).update({'consumed_at': now})
    code = f'{secrets.randbelow(1_000_000):06d}'
    record = OTPVerification(phone=phone, code_hash=otp_digest(phone, code), purpose=purpose,
        expires_at=now+timedelta(seconds=int(os.getenv('OTP_TTL_SECONDS', '300'))), last_sent_at=now)
    db.session.add(record)
    try:
        get_sms_provider().send(phone, f'MEDIA MARKET tasdiqlash kodi: {code}. Kodni hech kimga bermang.')
        db.session.commit()
    except SmsProviderError as exc:
        db.session.rollback()
        current_app.logger.error('OTP delivery error: %s', exc)
        return jsonify(error=str(exc)), 503
    # Code is never returned from API; console provider prints only in explicit dev mode.
    return jsonify(message='Verification code sent', expires_in=int(os.getenv('OTP_TTL_SECONDS', '300')), resend_after=int(os.getenv('OTP_RESEND_SECONDS', '60'))), 200

@bp.post('/verify')
def verify_otp():
    if os.getenv('OTP_MODE', '').lower() == 'telegram':
        return jsonify(error='Use /api/auth/telegram/verify for Telegram verification.'), 503
    data = request.get_json(silent=True) or {}
    phone = normalize_phone(data.get('phone'))
    code = str(data.get('code', ''))
    purpose = data.get('purpose', 'login')
    if not phone or not re.fullmatch(r'\d{6}', code): return jsonify(error='Valid phone and six-digit code are required'), 400
    otp = OTPVerification.query.filter_by(phone=phone, purpose=purpose, consumed_at=None).order_by(desc(OTPVerification.id)).first()
    if not otp: return jsonify(error='Code not found or already used'), 400
    if otp.attempts >= int(os.getenv('OTP_MAX_ATTEMPTS', '5')): return jsonify(error='Too many attempts; request a new code'), 429
    otp.attempts += 1
    expires = otp.expires_at
    if expires.tzinfo is None: expires = expires.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) > expires:
        db.session.commit(); return jsonify(error='Code expired'), 400
    if not hmac.compare_digest(otp.code_hash, otp_digest(phone, code)):
        db.session.commit(); return jsonify(error='Incorrect verification code'), 400
    user = User.query.filter_by(phone=phone).first()
    if purpose == 'register' and not user:
        name = str(data.get('full_name', '')).strip()[:120]
        if len(name) < 2: return jsonify(error='Full name is required for registration'), 400
        user = User(phone=phone, full_name=name)
        db.session.add(user); db.session.flush()
    if not user:
        db.session.commit(); return jsonify(error='Account not found; register first'), 404
    otp.consumed_at = datetime.now(timezone.utc)
    db.session.commit()
    token = create_access_token(identity=str(user.id), additional_claims={'role': user.role})
    return jsonify(access_token=token, user=user.public())

@bp.post('/admin-login')
def admin_login():
    data = request.get_json(silent=True) or {}
    phone = normalize_phone(data.get('phone'))
    password = str(data.get('password', ''))
    admin_phone, admin_password = os.getenv('ADMIN_PHONE'), os.getenv('ADMIN_PASSWORD')
    if not admin_phone or not admin_password:
        return jsonify(error='Administrator credentials are not configured'), 503
    if not phone or not hmac.compare_digest(phone, admin_phone):
        return jsonify(error='Invalid administrator credentials'), 401
    user = User.query.filter_by(phone=phone, role='admin').first()
    if not user:
        return jsonify(error='Administrator account is not provisioned. Run flask seed-admin after configuring environment.'), 503
    if not user.check_password(password):
        return jsonify(error='Invalid administrator credentials'), 401
    token = create_access_token(identity=str(user.id), additional_claims={'role': 'admin'})
    return jsonify(access_token=token, user=user.public())

@bp.get('/me')
@jwt_required()
def me():
    user = current_user()
    return jsonify(user=user.public()) if user else (jsonify(error='Account not found'), 404)

@bp.patch('/me')
@jwt_required()
def update_me():
    user = current_user(); data = request.get_json(silent=True) or {}
    if 'full_name' in data:
        name = str(data['full_name']).strip()
        if len(name) < 2 or len(name) > 120: return jsonify(error='Name must be 2 to 120 characters'), 400
        user.full_name = name
    db.session.commit()
    return jsonify(user=user.public())

@bp.post('/logout')
@jwt_required()
def logout():
    claims = get_jwt()
    RevokedToken.query.filter(RevokedToken.revoked_at < datetime.now(timezone.utc)-timedelta(hours=24)).delete(synchronize_session=False)
    if not RevokedToken.query.filter_by(jti=claims['jti']).first():
        db.session.add(RevokedToken(jti=claims['jti']))
        db.session.commit()
    return jsonify(message='Signed out')
