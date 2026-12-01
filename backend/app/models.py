from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


def now_utc():
    return datetime.now(timezone.utc)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    phone = db.Column(db.String(20), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(120), nullable=False, default='')
    password_hash = db.Column(db.String(255), nullable=True)
    role = db.Column(db.String(16), nullable=False, default='customer')
    telegram_user_id = db.Column(db.String(32), unique=True, nullable=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    def set_password(self, password): self.password_hash = generate_password_hash(password)
    def check_password(self, password): return bool(self.password_hash and check_password_hash(self.password_hash, password))
    def public(self): return {'id': self.id, 'phone': self.phone, 'full_name': self.full_name, 'role': self.role}


class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc)


class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    slug = db.Column(db.String(120), unique=True, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc)
    def public(self): return {'id': self.id, 'name': self.name, 'slug': self.slug}


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=True, index=True)
    name = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False, default='')
    price = db.Column(db.Numeric(12, 2), nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)
    image_url = db.Column(db.String(600), nullable=False, default='')
    active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc)
    category = db.relationship('Category')
    def public(self):
        return {'id': self.id, 'category_id': self.category_id, 'category': self.category.name if self.category else '',
            'name': self.name, 'description': self.description, 'price': float(self.price), 'stock': self.stock,
            'image_url': self.image_url, 'active': self.active}


class ProductImage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id', ondelete='CASCADE'), nullable=False)
    url = db.Column(db.String(600), nullable=False)


class Cart(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    items = db.relationship('CartItem', cascade='all, delete-orphan', lazy=True)


class CartItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    cart_id = db.Column(db.Integer, db.ForeignKey('cart.id', ondelete='CASCADE'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    product = db.relationship('Product')
    __table_args__ = (db.UniqueConstraint('cart_id', 'product_id'),)


class Address(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    recipient = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    street = db.Column(db.String(250), nullable=False)
    instructions = db.Column(db.String(500), default='')
    def public(self): return {'id': self.id, 'recipient': self.recipient, 'phone': self.phone, 'city': self.city, 'street': self.street, 'instructions': self.instructions}


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    address_id = db.Column(db.Integer, db.ForeignKey('address.id'), nullable=True)
    status = db.Column(db.String(32), nullable=False, default='Yangi')
    payment_status = db.Column(db.String(20), nullable=False, default='pending')
    total = db.Column(db.Numeric(12, 2), nullable=False)
    recipient = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    delivery_address = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    items = db.relationship('OrderItem', cascade='all, delete-orphan', lazy=True)
    user = db.relationship('User')
    def public(self):
        return {'id': self.id, 'status': self.status, 'payment_status': self.payment_status, 'total': float(self.total),
            'recipient': self.recipient, 'phone': self.phone, 'delivery_address': self.delivery_address,
            'created_at': self.created_at.isoformat(), 'items': [i.public() for i in self.items]}


class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id', ondelete='CASCADE'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=True)
    product_name = db.Column(db.String(180), nullable=False)
    unit_price = db.Column(db.Numeric(12, 2), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    def public(self): return {'product_id': self.product_id, 'name': self.product_name, 'unit_price': float(self.unit_price), 'quantity': self.quantity}


class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False, index=True)
    provider = db.Column(db.String(16), nullable=False)
    transaction_id = db.Column(db.String(120), unique=True, nullable=True)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='created')
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc)


class Favorite(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id', ondelete='CASCADE'), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc)
    product = db.relationship('Product')
    __table_args__ = (db.UniqueConstraint('user_id', 'product_id'),)


class RevokedToken(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    jti = db.Column(db.String(36), unique=True, nullable=False, index=True)
    revoked_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)


class OTPVerification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    phone = db.Column(db.String(20), nullable=False, index=True)
    code_hash = db.Column(db.String(64), nullable=False)
    purpose = db.Column(db.String(20), nullable=False, default='login')
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    last_sent_at = db.Column(db.DateTime(timezone=True), nullable=False, default=now_utc)
    attempts = db.Column(db.Integer, nullable=False, default=0)
    consumed_at = db.Column(db.DateTime(timezone=True), nullable=True)


class TelegramAuthChallenge(db.Model):
    id = db.Column(db.String(48), primary_key=True)
    phone = db.Column(db.String(20), nullable=False, index=True)
    purpose = db.Column(db.String(20), nullable=False)
    full_name = db.Column(db.String(120), nullable=True)
    start_token_hash = db.Column(db.String(64), nullable=False, unique=True)
    telegram_user_id = db.Column(db.String(32), nullable=True, index=True)
    code_hash = db.Column(db.String(64), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=now_utc)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    code_expires_at = db.Column(db.DateTime(timezone=True), nullable=True)
    last_sent_at = db.Column(db.DateTime(timezone=True), nullable=False, default=now_utc)
    start_used_at = db.Column(db.DateTime(timezone=True), nullable=True)
    attempts = db.Column(db.Integer, nullable=False, default=0)
    locked_until = db.Column(db.DateTime(timezone=True), nullable=True)
    consumed_at = db.Column(db.DateTime(timezone=True), nullable=True)
