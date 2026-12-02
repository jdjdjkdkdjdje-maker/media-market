from decimal import Decimal, InvalidOperation
import re
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy import or_
from ..models import db, Product, Category, Cart, CartItem, Address, Order, OrderItem, Favorite
from ..security import current_user

bp = Blueprint('store', __name__)
ORDER_STATUSES = ['Yangi', 'Tasdiqlangan', 'Tayyorlanmoqda', 'Yetkazilmoqda', 'Yetkazildi', 'Bekor qilindi']
PHONE_RE = re.compile(r'^\+[1-9]\d{7,14}$')

def cart_for(user):
    cart = Cart.query.filter_by(user_id=user.id).first()
    if not cart:
        cart = Cart(user_id=user.id); db.session.add(cart); db.session.flush()
    return cart

def cart_json(cart):
    items=[]; total=Decimal('0.00')
    for item in cart.items:
        if not item.product or not item.product.active: continue
        sub = item.product.price * item.quantity; total += sub
        items.append({'product': item.product.public(), 'quantity': item.quantity, 'subtotal': float(sub)})
    return {'items': items, 'total': float(total)}

@bp.get('/products')
def products():
    query = Product.query.filter_by(active=True)
    search = request.args.get('q', '').strip()
    if search: query = query.filter(or_(Product.name.ilike(f'%{search}%'), Product.description.ilike(f'%{search}%')))
    if request.args.get('category_id', '').isdigit(): query = query.filter_by(category_id=int(request.args['category_id']))
    if request.args.get('in_stock') == 'true': query = query.filter(Product.stock > 0)
    try:
        if request.args.get('min_price'):
            minimum=Decimal(request.args['min_price'])
            if not minimum.is_finite() or minimum<0: return jsonify(error='Narx filtri manfiy yoki cheksiz bo‘lishi mumkin emas'),400
            query=query.filter(Product.price >= minimum)
        if request.args.get('max_price'):
            maximum=Decimal(request.args['max_price'])
            if not maximum.is_finite() or maximum<0: return jsonify(error='Narx filtri manfiy yoki cheksiz bo‘lishi mumkin emas'),400
            query=query.filter(Product.price <= maximum)
    except (InvalidOperation, ValueError, TypeError): return jsonify(error='Narx filtri son bo‘lishi kerak'), 400
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 24))
    except (TypeError, ValueError):
        return jsonify(error='Sahifa raqami va hajmi butun son bo‘lishi kerak'), 400
    if page < 1 or per_page < 1 or per_page > 60:
        return jsonify(error='Sahifa 1 dan, sahifa hajmi esa 1 dan 60 tagacha bo‘lishi kerak'), 400
    sort = request.args.get('sort', 'newest')
    if sort == 'price_asc':
        ordering = (Product.price.asc(), Product.id.asc())
    elif sort == 'price_desc':
        ordering = (Product.price.desc(), Product.id.desc())
    elif sort == 'name_asc':
        ordering = (Product.name.asc(), Product.id.asc())
    else:
        ordering = (Product.created_at.desc(), Product.id.desc())
    total = query.count()
    rows = query.order_by(*ordering).offset((page - 1) * per_page).limit(per_page).all()
    pages = (total + per_page - 1) // per_page
    return jsonify(
        items=[product.public() for product in rows],
        pagination={'page': page, 'per_page': per_page, 'total': total, 'pages': pages, 'has_more': page < pages},
    )

@bp.get('/products/<int:product_id>')
def product_detail(product_id):
    product=Product.query.filter_by(id=product_id, active=True).first_or_404()
    return jsonify(product=product.public())

@bp.get('/categories')
def categories(): return jsonify(items=[c.public() for c in Category.query.order_by(Category.name).all()])

@bp.get('/cart')
@jwt_required()
def get_cart(): return jsonify(cart=cart_json(cart_for(current_user())))

@bp.post('/cart/items')
@jwt_required()
def add_cart_item():
    data=request.get_json(silent=True) or {}
    try: product_id=int(data.get('product_id')); qty=int(data.get('quantity', 1))
    except (ValueError, TypeError): return jsonify(error='Product and quantity must be integers'), 400
    product=Product.query.filter_by(id=product_id, active=True).first()
    if not product: return jsonify(error='Product not found'), 404
    if qty < 1 or qty > 99: return jsonify(error='Quantity must be between 1 and 99'), 400
    cart=cart_for(current_user()); item=CartItem.query.filter_by(cart_id=cart.id, product_id=product.id).first()
    new_qty=qty+(item.quantity if item else 0)
    if new_qty > product.stock: return jsonify(error='Not enough stock', available=product.stock), 409
    if item: item.quantity=new_qty
    else: db.session.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=qty))
    db.session.commit(); return jsonify(cart=cart_json(cart)), 201

@bp.patch('/cart/items/<int:product_id>')
@jwt_required()
def update_cart_item(product_id):
    data=request.get_json(silent=True) or {}
    try: qty=int(data.get('quantity'))
    except (ValueError, TypeError): return jsonify(error='Quantity must be an integer'), 400
    cart=cart_for(current_user()); item=CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).first()
    if not item: return jsonify(error='Cart item not found'), 404
    if qty <= 0: db.session.delete(item)
    elif qty > item.product.stock: return jsonify(error='Not enough stock', available=item.product.stock), 409
    else: item.quantity=qty
    db.session.commit(); return jsonify(cart=cart_json(cart))

@bp.delete('/cart/items/<int:product_id>')
@jwt_required()
def remove_cart_item(product_id):
    cart=cart_for(current_user()); CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).delete(); db.session.commit()
    return jsonify(cart=cart_json(cart))

@bp.get('/favorites')
@jwt_required()
def favorites():
    rows=Favorite.query.filter_by(user_id=current_user().id).all()
    return jsonify(items=[row.product.public() for row in rows if row.product and row.product.active])

@bp.post('/favorites/<int:product_id>')
@jwt_required()
def add_favorite(product_id):
    user=current_user(); product=Product.query.filter_by(id=product_id,active=True).first_or_404()
    if not Favorite.query.filter_by(user_id=user.id,product_id=product.id).first():
        db.session.add(Favorite(user_id=user.id,product_id=product.id)); db.session.commit()
    return jsonify(product=product.public()),201

@bp.delete('/favorites/<int:product_id>')
@jwt_required()
def remove_favorite(product_id):
    Favorite.query.filter_by(user_id=current_user().id,product_id=product_id).delete(); db.session.commit()
    return jsonify(message='Removed from favorites')

@bp.get('/addresses')
@jwt_required()
def addresses(): return jsonify(items=[a.public() for a in Address.query.filter_by(user_id=current_user().id).all()])

@bp.post('/addresses')
@jwt_required()
def add_address():
    data=request.get_json(silent=True) or {}; required=('recipient','phone','city','street')
    values={k:str(data.get(k,'')).strip() for k in required}
    if any(not values[k] for k in required): return jsonify(error='Recipient, phone, city and street are required'), 400
    if not PHONE_RE.fullmatch(values['phone']): return jsonify(error='Address phone must use international format'), 400
    if len(values['recipient'])>120 or len(values['city'])>100 or len(values['street'])>250 or len(str(data.get('instructions','')))>500:
        return jsonify(error='Address fields exceed their maximum lengths'), 400
    address=Address(user_id=current_user().id, **values, instructions=str(data.get('instructions','')).strip())
    db.session.add(address); db.session.commit(); return jsonify(address=address.public()), 201

@bp.post('/orders')
@jwt_required()
def create_order():
    user=current_user(); data=request.get_json(silent=True) or {}
    # Serialize checkout against concurrent submissions for the same account.
    cart=Cart.query.filter_by(user_id=user.id).with_for_update().first() or cart_for(user)
    if not cart.items: return jsonify(error='Your cart is empty'), 400
    if data.get('address_id'):
        address=Address.query.filter_by(id=data.get('address_id'), user_id=user.id).first()
        if not address: return jsonify(error='Delivery address not found'), 404
        recipient, phone, delivery=address.recipient, address.phone, f'{address.city}, {address.street}'
        if address.instructions: delivery += f' ({address.instructions})'
        address_id=address.id
    else:
        recipient=str(data.get('recipient','')).strip(); phone=str(data.get('phone','')).strip(); delivery=str(data.get('delivery_address','')).strip()
        address_id=None
        if not recipient or not phone or not delivery: return jsonify(error='Delivery details are required'), 400
    if not PHONE_RE.fullmatch(phone): return jsonify(error='Delivery phone must use international format'), 400
    if len(recipient)>120 or len(delivery)>500: return jsonify(error='Delivery details exceed their maximum lengths'), 400
    total=Decimal('0.00')
    for item in cart.items:
        if not item.product or not item.product.active or item.quantity > item.product.stock:
            return jsonify(error=f'Insufficient stock for {item.product.name if item.product else "product"}'), 409
        total += item.product.price * item.quantity
    order=Order(user_id=user.id, address_id=address_id, total=total, recipient=recipient, phone=phone, delivery_address=delivery)
    db.session.add(order); db.session.flush()
    for item in list(cart.items):
        product=item.product
        changed=Product.query.filter(Product.id==product.id, Product.active.is_(True), Product.stock>=item.quantity).update({Product.stock: Product.stock-item.quantity}, synchronize_session=False)
        if changed != 1:
            db.session.rollback()
            return jsonify(error=f'Insufficient stock for {product.name}'), 409
        db.session.add(OrderItem(order_id=order.id, product_id=product.id, product_name=product.name, unit_price=product.price, quantity=item.quantity))
        db.session.delete(item)
    db.session.commit(); return jsonify(order=order.public()), 201

@bp.get('/orders')
@jwt_required()
def my_orders(): return jsonify(items=[o.public() for o in Order.query.filter_by(user_id=current_user().id).order_by(Order.created_at.desc()).all()])

@bp.get('/orders/<int:order_id>')
@jwt_required()
def order_detail(order_id):
    order=Order.query.filter_by(id=order_id,user_id=current_user().id).first_or_404()
    return jsonify(order=order.public())
