import os
import re
import unittest
from datetime import timedelta
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from app import create_app
from app.models import db, TelegramAuthChallenge, User
from app.telegram import utcnow


class TelegramAuthTest(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            'TELEGRAM_BOT_TOKEN': '123456:server-test-token-never-returned-to-client',
            'TELEGRAM_BOT_USERNAME': 'MediaMarketUzBot',
            'TELEGRAM_WEBHOOK_SECRET': 'test_webhook_secret_0123456789_abcdef',
            'OTP_MODE': 'telegram',
        })
        self.env.start()
        self.app = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': 'sqlite://',
                               'SECRET_KEY': 'a-test-secret-key-long-enough-for-digests',
                               'JWT_SECRET_KEY': 'a-separate-test-jwt-key-long-enough'})
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        self.client = self.app.test_client()
        self.phone = '+998901234567'
        self.telegram_id = 417001234
        self.webhook_headers = {'X-Telegram-Bot-Api-Secret-Token': os.environ['TELEGRAM_WEBHOOK_SECRET']}
        self.bot_api = patch('app.telegram.telegram_api')
        self.telegram_api = self.bot_api.start()
        self.telegram_api.return_value = {'message_id': 1}

    def tearDown(self):
        self.bot_api.stop()
        db.session.remove()
        db.drop_all()
        self.ctx.pop()
        self.env.stop()

    def start_flow(self, purpose='register'):
        payload = {'phone': self.phone, 'purpose': purpose}
        if purpose == 'register':
            payload['full_name'] = 'Test Shopper'
        response = self.client.post('/api/auth/telegram/start', json=payload)
        self.assertEqual(response.status_code, 200, response.json)
        self.assertNotIn(os.environ['TELEGRAM_BOT_TOKEN'], str(response.json))
        url = urlparse(response.json['telegram_url'])
        token = parse_qs(url.query)['start'][0]
        self.assertEqual(url.netloc, 't.me')
        self.assertEqual(url.path, '/MediaMarketUzBot')
        return response.json['challenge_id'], token

    def webhook(self, message):
        return self.client.post('/api/telegram/webhook', headers=self.webhook_headers,
                                json={'update_id': 1, 'message': message})

    def press_start_and_share_own_phone(self, start_token):
        response = self.webhook({'message_id': 9, 'from': {'id': self.telegram_id},
                                 'chat': {'id': self.telegram_id, 'type': 'private'},
                                 'text': f'/start {start_token}'})
        self.assertEqual(response.status_code, 200, response.json)
        keyboard = self.telegram_api.call_args.args[1]['reply_markup']
        self.assertTrue(keyboard['keyboard'][0][0]['request_contact'])
        response = self.webhook({'message_id': 10, 'from': {'id': self.telegram_id},
                                 'chat': {'id': self.telegram_id, 'type': 'private'},
                                 'contact': {'user_id': self.telegram_id, 'phone_number': '998901234567'}})
        self.assertEqual(response.status_code, 200, response.json)
        sent_text = self.telegram_api.call_args.args[1]['text']
        match = re.search(r'(?<!\d)(\d{6})(?!\d)', sent_text)
        self.assertIsNotNone(match)
        return match.group(1)

    def test_registration_requires_bot_start_own_contact_then_issues_jwt(self):
        challenge_id, start_token = self.start_flow()
        challenge = db.session.get(TelegramAuthChallenge, challenge_id)
        self.assertNotIn(start_token, challenge.start_token_hash)
        code = self.press_start_and_share_own_phone(start_token)
        challenge = db.session.get(TelegramAuthChallenge, challenge_id)
        self.assertNotEqual(challenge.code_hash, code)
        self.assertEqual(challenge.attempts, 0)
        result = self.client.post('/api/auth/telegram/verify', json={
            'challenge_id': challenge_id, 'phone': self.phone, 'code': code,
        })
        self.assertEqual(result.status_code, 200, result.json)
        self.assertEqual(result.json['user']['phone'], self.phone)
        self.assertTrue(result.json['access_token'])
        user = User.query.filter_by(phone=self.phone).one()
        self.assertEqual(user.telegram_user_id, str(self.telegram_id))
        self.assertIsNotNone(challenge.consumed_at)
        self.assertEqual(self.client.get('/health').json['database'], 'ok')

    def test_contact_must_be_shared_by_sender_and_match_requested_number(self):
        _challenge_id, token = self.start_flow()
        self.webhook({'from': {'id': self.telegram_id}, 'chat': {'id': self.telegram_id, 'type': 'private'},
                      'text': f'/start {token}'})
        self.webhook({'from': {'id': self.telegram_id}, 'chat': {'id': self.telegram_id, 'type': 'private'},
                      'contact': {'user_id': 777, 'phone_number': '998901234567'}})
        self.assertFalse(any('tasdiqlash kodi:' in str(call.args[1].get('text', '')).lower()
                             for call in self.telegram_api.call_args_list))
        self.webhook({'from': {'id': self.telegram_id}, 'chat': {'id': self.telegram_id, 'type': 'private'},
                      'contact': {'user_id': self.telegram_id, 'phone_number': '998911234567'}})
        self.assertIsNone(TelegramAuthChallenge.query.first().code_hash)

    def test_webhook_secret_is_required_and_telegram_mode_disables_sms(self):
        self.assertEqual(self.client.post('/api/telegram/webhook', json={}).status_code, 401)
        wrong_secret = self.client.post('/api/telegram/webhook', headers={
            'X-Telegram-Bot-Api-Secret-Token': 'wrong',
        }, json={})
        self.assertEqual(wrong_secret.status_code, 401)
        sms = self.client.post('/api/auth/otp', json={'phone': self.phone, 'purpose': 'register'})
        self.assertEqual(sms.status_code, 503)
        self.assertIn('SMS OTP is disabled', sms.json['error'])
        legacy_verify = self.client.post('/api/auth/verify', json={
            'phone': self.phone, 'code': '000000', 'purpose': 'register', 'full_name': 'Test Shopper',
        })
        self.assertEqual(legacy_verify.status_code, 503)

    def test_official_webhook_registration_checks_bot_and_exact_https_url(self):
        from app.telegram import configure_webhook
        with patch.dict(os.environ, {
            'TELEGRAM_WEBHOOK_URL': 'https://media-market-qjky.onrender.com/api/telegram/webhook',
        }):
            self.telegram_api.side_effect = [
                {'username': 'MediaMarketUzBot'},
                True,
                {'url': 'https://media-market-qjky.onrender.com/api/telegram/webhook'},
            ]
            info = configure_webhook()
        self.assertEqual(info['url'], 'https://media-market-qjky.onrender.com/api/telegram/webhook')
        set_webhook = self.telegram_api.call_args_list[1]
        self.assertEqual(set_webhook.args[0], 'setWebhook')
        self.assertEqual(set_webhook.args[1]['secret_token'], os.environ['TELEGRAM_WEBHOOK_SECRET'])
        self.assertEqual(set_webhook.args[1]['allowed_updates'], ['message'])

    def test_wrong_code_locks_after_five_attempts_and_expires(self):
        challenge_id, token = self.start_flow()
        self.press_start_and_share_own_phone(token)
        for attempt in range(4):
            response = self.client.post('/api/auth/telegram/verify', json={
                'challenge_id': challenge_id, 'phone': self.phone, 'code': '999999',
            })
            self.assertEqual(response.status_code, 400, attempt)
        response = self.client.post('/api/auth/telegram/verify', json={
            'challenge_id': challenge_id, 'phone': self.phone, 'code': '999999',
        })
        self.assertEqual(response.status_code, 429)
        self.assertEqual(db.session.get(TelegramAuthChallenge, challenge_id).attempts, 5)

        challenge = db.session.get(TelegramAuthChallenge, challenge_id)
        challenge.locked_until = utcnow() - timedelta(seconds=1)
        challenge.code_expires_at = utcnow() - timedelta(seconds=1)
        db.session.commit()
        locked_code = self.client.post('/api/auth/telegram/verify', json={
            'challenge_id': challenge_id, 'phone': self.phone, 'code': '123456',
        })
        self.assertEqual(locked_code.status_code, 429)

        expiry_phone = '+998931234567'
        expiry = self.client.post('/api/auth/telegram/start', json={
            'phone': expiry_phone, 'purpose': 'register', 'full_name': 'Expiry Shopper',
        })
        expiry_token = parse_qs(urlparse(expiry.json['telegram_url']).query)['start'][0]
        self.webhook({'from': {'id': self.telegram_id + 1}, 'chat': {'id': self.telegram_id + 1, 'type': 'private'},
                      'text': f'/start {expiry_token}'})
        self.webhook({'from': {'id': self.telegram_id + 1}, 'chat': {'id': self.telegram_id + 1, 'type': 'private'},
                      'contact': {'user_id': self.telegram_id + 1, 'phone_number': '998931234567'}})
        expiry_code = re.search(r'(?<!\d)(\d{6})(?!\d)', self.telegram_api.call_args.args[1]['text']).group(1)
        expiry_challenge = db.session.get(TelegramAuthChallenge, expiry.json['challenge_id'])
        expiry_challenge.code_expires_at = utcnow() - timedelta(seconds=1)
        db.session.commit()
        expired = self.client.post('/api/auth/telegram/verify', json={
            'challenge_id': expiry.json['challenge_id'], 'phone': expiry_phone, 'code': expiry_code,
        })
        self.assertEqual(expired.status_code, 410)

    def test_one_time_start_link_and_resend_cooldown(self):
        challenge_id, token = self.start_flow()
        self.press_start_and_share_own_phone(token)
        # Replaying /start cannot issue another code or make a second link valid.
        replay = self.webhook({'from': {'id': self.telegram_id}, 'chat': {'id': self.telegram_id, 'type': 'private'},
                               'text': f'/start {token}'})
        self.assertEqual(replay.status_code, 200)
        self.assertNotIn('tasdiqlash kodi:', self.telegram_api.call_args.args[1]['text'].lower())
        blocked = self.client.post('/api/auth/telegram/resend', json={
            'challenge_id': challenge_id, 'phone': self.phone,
        })
        self.assertEqual(blocked.status_code, 429)
        challenge = db.session.get(TelegramAuthChallenge, challenge_id)
        challenge.last_sent_at = utcnow() - timedelta(seconds=61)
        db.session.commit()
        resent = self.client.post('/api/auth/telegram/resend', json={
            'challenge_id': challenge_id, 'phone': self.phone,
        })
        self.assertEqual(resent.status_code, 200, resent.json)
        self.assertIsNone(db.session.get(TelegramAuthChallenge, challenge_id).code_hash)

    def test_telegram_account_cannot_be_linked_to_two_customer_accounts(self):
        first_id, first_token = self.start_flow()
        first_code = self.press_start_and_share_own_phone(first_token)
        first = self.client.post('/api/auth/telegram/verify', json={
            'challenge_id': first_id, 'phone': self.phone, 'code': first_code,
        })
        self.assertEqual(first.status_code, 200)
        second_phone = '+998931234567'
        second = self.client.post('/api/auth/telegram/start', json={
            'phone': second_phone, 'purpose': 'register', 'full_name': 'Another Shopper',
        })
        self.assertEqual(second.status_code, 200)
        second_token = parse_qs(urlparse(second.json['telegram_url']).query)['start'][0]
        # The same Telegram account can prove the new phone, but cannot attach itself to another user.
        self.webhook({'from': {'id': self.telegram_id}, 'chat': {'id': self.telegram_id, 'type': 'private'},
                      'text': f'/start {second_token}'})
        self.webhook({'from': {'id': self.telegram_id}, 'chat': {'id': self.telegram_id, 'type': 'private'},
                      'contact': {'user_id': self.telegram_id, 'phone_number': '998931234567'}})
        code = re.search(r'(?<!\d)(\d{6})(?!\d)', self.telegram_api.call_args.args[1]['text']).group(1)
        result = self.client.post('/api/auth/telegram/verify', json={
            'challenge_id': second.json['challenge_id'], 'phone': second_phone, 'code': code,
        })
        self.assertEqual(result.status_code, 409)
        self.assertIsNone(User.query.filter_by(phone=second_phone).first())


if __name__ == '__main__':
    unittest.main()
