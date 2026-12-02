import base64
import os
import re
import unittest
from unittest.mock import patch
from sqlalchemy import create_engine
from app import create_app, normalize_database_url
from app.models import db, Category, Product, User, Admin, Order, Payment

class FakeSms:
    code = None
    def send(self, phone, message): self.code = re.search(r'(\d{6})', message).group(1)

class ApiTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': 'sqlite://', 'SECRET_KEY': 'test-secret-that-is-long-enough-for-jwt', 'JWT_SECRET_KEY': 'another-test-secret-long-enough-for-jwt'})
        self.ctx = self.app.app_context(); self.ctx.push(); db.create_all()
        self.client = self.app.test_client()
        self.category = Category(name='Quloqchinlar', slug='quloqchinlar'); db.session.add(self.category); db.session.commit()
        self.product = Product(name='Studio Buds', description='Wireless audio', price=250000, stock=4, category_id=self.category.id, image_url='https://example.test/buds.jpg')
        db.session.add(self.product); db.session.commit()
        self.phone = '+998901234567'
        self.sms = FakeSms()
        self.patcher = patch('app.routes.auth.get_sms_provider', return_value=self.sms); self.patcher.start()

    def tearDown(self):
        self.patcher.stop(); db.session.remove(); db.drop_all(); self.ctx.pop()

    def register(self):
        r = self.client.post('/api/auth/otp', json={'phone': self.phone, 'purpose':'register'})
        self.assertEqual(r.status_code, 200)
        result = self.client.post('/api/auth/verify', json={'phone': self.phone, 'purpose':'register', 'code':self.sms.code, 'full_name':'Test Shopper'})
        self.assertEqual(result.status_code, 200)
        return result.json['access_token']

    def test_catalog_filtering_and_categories(self):
        self.assertEqual(self.client.get('/api/health').status_code, 200)
        self.assertEqual(len(self.client.get('/api/categories').json['items']), 1)
        self.assertEqual(len(self.client.get('/api/products?q=studio').json['items']), 1)
        self.assertEqual(len(self.client.get('/api/products?in_stock=true').json['items']), 1)
        first_page = self.client.get('/api/products?page=1&per_page=1').json
        self.assertEqual(len(first_page['items']), 1)
        self.assertEqual(first_page['pagination']['total'], 1)
        self.assertFalse(first_page['pagination']['has_more'])

    def test_repeat_safe_catalog_seed_creates_two_thousand_searchable_products(self):
        before = Product.query.count()
        runner = self.app.test_cli_runner()
        first = runner.invoke(args=['seed-catalog'])
        self.assertEqual(first.exit_code, 0, first.output)
        self.assertEqual(Product.query.count(), before + 2000)

        first_page = self.client.get('/api/products?page=1&per_page=24').json
        self.assertEqual(len(first_page['items']), 24)
        self.assertEqual(first_page['pagination']['total'], before + 2000)
        self.assertTrue(first_page['pagination']['has_more'])
        results = self.client.get('/api/products?q=Apple%20iPhone%2015&per_page=60').json
        self.assertEqual(results['pagination']['total'], 10)
        self.assertTrue(all('Apple iPhone 15' in row['name'] for row in results['items']))

        second = runner.invoke(args=['seed-catalog'])
        self.assertEqual(second.exit_code, 0, second.output)
        self.assertEqual(Product.query.count(), before + 2000)

    def test_health_rejects_a_database_missing_model_tables(self):
        uninitialized_app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'SECRET_KEY': 'test-secret-that-is-long-enough-for-jwt',
            'JWT_SECRET_KEY': 'another-test-secret-long-enough-for-jwt',
        })
        response = uninitialized_app.test_client().get('/health')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json['database'], 'schema_incomplete')
        self.assertIn('user', response.json['missing_tables'])

    def test_production_refuses_ephemeral_sqlite_database(self):
        with patch.dict(os.environ, {
            'FLASK_ENV': 'production',
            'RENDER': 'true',
            'DATABASE_URL': 'sqlite:///media_market.db',
            'SECRET_KEY': 'production-secret-key-that-is-at-least-32-characters',
            'JWT_SECRET': 'production-jwt-secret-that-is-at-least-32-characters',
        }):
            with self.assertRaisesRegex(RuntimeError, 'ephemeral SQLite'):
                create_app()

    def test_neon_database_url_uses_psycopg3_and_keeps_ssl_options(self):
        neon_url = 'postgresql://neon_user:fake-test-password@ep-example.neon.tech/media_market?sslmode=require'
        normalized = normalize_database_url(neon_url)
        self.assertEqual(
            normalized,
            'postgresql+psycopg://neon_user:fake-test-password@ep-example.neon.tech/media_market?sslmode=require',
        )
        self.assertEqual(normalize_database_url(normalized), normalized)
        engine = create_engine(normalized)
        self.assertEqual(engine.dialect.driver, 'psycopg')
        self.assertEqual(engine.url.query['sslmode'], 'require')
        engine.dispose()

    def test_otp_cart_checkout_history_and_logout_revocation(self):
        token=self.register(); headers={'Authorization':f'Bearer {token}'}
        added=self.client.post('/api/cart/items',headers=headers,json={'product_id':self.product.id,'quantity':2})
        self.assertEqual(added.status_code,201); self.assertEqual(added.json['cart']['total'],500000)
        address=self.client.post('/api/addresses',headers=headers,json={'recipient':'Test Shopper','phone':self.phone,'city':'Tashkent','street':'Amir Temur 1'})
        self.assertEqual(address.status_code,201)
        order=self.client.post('/api/orders',headers=headers,json={'address_id':address.json['address']['id']})
        self.assertEqual(order.status_code,201); self.assertEqual(order.json['order']['payment_status'],'pending')
        self.assertEqual(order.json['order']['status'],'Yangi')
        self.assertEqual(db.session.get(Product,self.product.id).stock,2)
        self.assertEqual(len(self.client.get('/api/orders',headers=headers).json['items']),1)
        logged_out=self.client.post('/api/auth/logout',headers=headers)
        self.assertEqual(logged_out.status_code,200)
        self.assertEqual(self.client.get('/api/auth/me',headers=headers).status_code,401)

    def test_admin_routes_require_role_and_verified_payment(self):
        token=self.register(); headers={'Authorization':f'Bearer {token}'}
        self.assertEqual(self.client.get('/api/admin/stats',headers=headers).status_code,403)
        self.client.post('/api/cart/items',headers=headers,json={'product_id':self.product.id,'quantity':1})
        order=self.client.post('/api/orders',headers=headers,json={'recipient':'Test','phone':self.phone,'delivery_address':'Tashkent'}).json['order']
        pay=self.client.patch(f"/api/admin/orders/{order['id']}",headers=headers,json={'payment_status':'paid'})
        self.assertEqual(pay.status_code,403)
        initialize=self.client.post('/api/payments/initialize',headers=headers,json={'provider':'payme','order_id':order['id']})
        # No merchant configuration: an intent can be recorded, but the order remains unpaid.
        self.assertNotEqual(initialize.status_code,200)
        self.assertEqual(db.session.get(Order,order['id']).payment_status,'pending')

    def test_payme_signed_callbacks_are_the_only_paid_transition(self):
        token=self.register(); headers={'Authorization':f'Bearer {token}'}
        self.client.post('/api/cart/items',headers=headers,json={'product_id':self.product.id,'quantity':1})
        order=self.client.post('/api/orders',headers=headers,json={'recipient':'Test','phone':self.phone,'delivery_address':'Tashkent'}).json['order']
        with patch.dict(os.environ,{'PAYME_MERCHANT_ID':'merchant-test','PAYME_SECRET_KEY':'merchant-secret','PAYME_TEST_MODE':'true'}):
            initialized=self.client.post('/api/payments/initialize',headers=headers,json={'provider':'payme','order_id':order['id']})
            self.assertEqual(initialized.status_code,201)
            self.assertEqual(db.session.get(Order,order['id']).payment_status,'pending')
            authorization='Basic '+base64.b64encode(b'Paycom:merchant-secret').decode()
            callback_headers={'Authorization':authorization,'Content-Type':'application/json'}
            create=self.client.post('/api/payments/payme/callback',headers=callback_headers,json={'id':1,'method':'CreateTransaction','params':{'id':'payme-tx-1','time':1,'amount':25000000,'account':{'order_id':str(order['id'])}}})
            self.assertEqual(create.status_code,200)
            self.assertEqual(db.session.get(Order,order['id']).payment_status,'pending')
            perform=self.client.post('/api/payments/payme/callback',headers=callback_headers,json={'id':2,'method':'PerformTransaction','params':{'id':'payme-tx-1','amount':25000000}})
            self.assertEqual(perform.json['result']['state'],2)
            self.assertEqual(db.session.get(Order,order['id']).payment_status,'paid')
            retry=self.client.post('/api/payments/payme/callback',headers=callback_headers,json={'id':3,'method':'PerformTransaction','params':{'id':'payme-tx-1','amount':25000000}})
            self.assertEqual(retry.json['result']['state'],2)
            self.assertEqual(self.client.post('/api/payments/payme/callback',json={'method':'PerformTransaction','params':{'id':'payme-tx-1'}}).status_code,401)

    def test_admin_cancellation_is_idempotent_for_inventory(self):
        customer_token=self.register(); customer_headers={'Authorization':f'Bearer {customer_token}'}
        self.client.post('/api/cart/items',headers=customer_headers,json={'product_id':self.product.id,'quantity':1})
        order=self.client.post('/api/orders',headers=customer_headers,json={'recipient':'Test','phone':self.phone,'delivery_address':'Tashkent'}).json['order']
        admin=User(phone='+998901111111',full_name='Admin',role='admin'); admin.set_password('A-long-secure-password!'); db.session.add(admin); db.session.flush(); db.session.add(Admin(user_id=admin.id)); db.session.commit()
        from flask_jwt_extended import create_access_token
        admin_token=create_access_token(identity=str(admin.id),additional_claims={'role':'admin'})
        headers={'Authorization':f'Bearer {admin_token}'}
        for _ in range(2):
            response=self.client.patch(f"/api/admin/orders/{order['id']}",headers=headers,json={'status':'Bekor qilindi'})
            self.assertEqual(response.status_code,200)
        self.assertEqual(db.session.get(Product,self.product.id).stock,4)

    def test_admin_can_access_statistics_after_provisioning(self):
        user=User(phone='+998901111111',full_name='Admin',role='admin'); user.set_password('A-long-secure-password!'); db.session.add(user); db.session.flush(); db.session.add(Admin(user_id=user.id)); db.session.commit()
        with patch.dict(os.environ,{'ADMIN_PHONE':user.phone,'ADMIN_PASSWORD':'A-long-secure-password!'}):
            login=self.client.post('/api/auth/admin-login',json={'phone':user.phone,'password':'A-long-secure-password!'})
            self.assertEqual(login.status_code,200)
            admin_token=login.json['access_token']
        headers={'Authorization':f'Bearer {admin_token}'}
        response=self.client.get('/api/admin/stats',headers=headers)
        self.assertEqual(response.status_code,200); self.assertEqual(response.json['products'],1)
        listing=self.client.get('/api/admin/products?page=1&per_page=1&q=Studio',headers=headers)
        self.assertEqual(listing.status_code,200)
        self.assertEqual(listing.json['total'],1)
        self.assertEqual(listing.json['items'][0]['name'],'Studio Buds')
        hidden=self.client.patch(f'/api/admin/products/{self.product.id}/visibility',headers=headers,json={'active':False})
        self.assertEqual(hidden.status_code,200)
        self.assertFalse(hidden.json['product']['active'])
        visible=self.client.patch(f'/api/admin/products/{self.product.id}/visibility',headers=headers,json={'active':True})
        self.assertEqual(visible.status_code,200)
        self.assertTrue(visible.json['product']['active'])

    def test_customer_registration_and_admin_search_use_user_table(self):
        customer_token=self.register()
        customer_headers={'Authorization':f'Bearer {customer_token}'}
        self.client.post('/api/cart/items',headers=customer_headers,json={'product_id':self.product.id,'quantity':1})
        order=self.client.post('/api/orders',headers=customer_headers,json={
            'recipient':'Test Shopper','phone':self.phone,'delivery_address':'Tashkent',
        })
        self.assertEqual(order.status_code,201)

        admin=User(phone='+998901111111',full_name='Admin',role='admin')
        admin.set_password('A-long-secure-password!')
        db.session.add(admin); db.session.flush(); db.session.add(Admin(user_id=admin.id)); db.session.commit()
        with patch.dict(os.environ,{'ADMIN_PHONE':admin.phone,'ADMIN_PASSWORD':'A-long-secure-password!'}):
            login=self.client.post('/api/auth/admin-login',json={
                'phone':admin.phone,'password':'A-long-secure-password!',
            })
        self.assertEqual(login.status_code,200)
        result=self.client.get('/api/admin/orders?q=Test%20Shopper',headers={
            'Authorization':f"Bearer {login.json['access_token']}",
        })
        self.assertEqual(result.status_code,200)
        self.assertEqual(len(result.json['items']),1)
        self.assertEqual(result.json['items'][0]['customer']['phone'],self.phone)

if __name__ == '__main__': unittest.main()
