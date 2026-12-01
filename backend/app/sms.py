import os
import requests

class SmsProviderError(RuntimeError): pass

class SmsProvider:
    def send(self, phone, message): raise NotImplementedError

class ConsoleSmsProvider(SmsProvider):
    def send(self, phone, message):
        # Explicitly development-only: never logs in production unless selected intentionally.
        print(f'[OTP DEVELOPMENT ONLY] {phone}: {message}')

class EskizSmsProvider(SmsProvider):
    def send(self, phone, message):
        email, password = os.getenv('ESKIZ_EMAIL'), os.getenv('ESKIZ_PASSWORD')
        if not email or not password: raise SmsProviderError('Eskiz credentials are not configured')
        try:
            token = requests.post('https://notify.eskiz.uz/api/auth/login', data={'email': email, 'password': password}, timeout=10).json()['data']['token']
            resp = requests.post('https://notify.eskiz.uz/api/message/sms/send', headers={'Authorization': f'Bearer {token}'},
                data={'mobile_phone': phone.lstrip('+'), 'message': message, 'from': os.getenv('ESKIZ_FROM', '4546')}, timeout=10)
            if resp.status_code >= 300: raise SmsProviderError('Eskiz rejected the SMS request')
        except (requests.RequestException, KeyError, ValueError) as exc:
            raise SmsProviderError('Could not send SMS through Eskiz') from exc

def get_sms_provider():
    mode = os.getenv('OTP_MODE', 'telegram').lower()
    if mode == 'telegram':
        raise SmsProviderError('SMS OTP is disabled. Use POST /api/auth/telegram/start for Telegram verification.')
    if mode == 'console' and os.getenv('FLASK_ENV', 'development') != 'production': return ConsoleSmsProvider()
    if mode == 'eskiz': return EskizSmsProvider()
    raise SmsProviderError('OTP provider is not configured. Use OTP_MODE=telegram or configure Eskiz explicitly.')
