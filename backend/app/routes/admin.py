import os, re, uuid
from decimal import Decimal, InvalidOperation
from pathlib import Path
from flask import Blueprint, current_app, jsonify, request, url_for
from flask_jwt_extended import jwt_required
from sqlalchemy import or_, func
from werkzeug.utils import secure_filename
from ..models import db, User, Product, Category, Order, Payment, Admin, CartItem
from ..security import admin_required
from .store import ORDER_STATUSES

bp=Blueprint('admin', __name__)

@bp.get('/stats')
@jwt_required()
@admin_required
def stats():
    paid= db.session.query(func.coalesce(func.sum(Order.total),0)).filter_by(payment_status='paid').scalar()
    return jsonify(customers=User.query.filter_by(role='customer').count(), products=Product.query.count(), orders=Order.query.count(), revenue=float(paid))

@bp.get('/products')
@jwt_required()
@admin_required
def list_products():
    query=Product.query
    q=request.args.get('q','').strip()
    if q: query=query.filter(or_(Product.name.ilike(f'%{q}%'), Product.description.ilike(f'%{q}%')))
    product_id=request.args.get('id')
    if product_id:
        try: query=query.filter(Product.id==int(product_id))
        except (TypeError,ValueError): return jsonify(error='Invalid product id'),400
    try:
        page=max(1,int(request.args.get('page',1)))
        per_page=min(100,max(1,int(request.args.get('per_page',50))))
    except (TypeError,ValueError):
        return jsonify(error='Invalid pagination parameters'),400
    total=query.count()
    items=query.order_by(Product.id.desc()).offset((page-1)*per_page).limit(per_page).all()
    return jsonify(items=[p.public() for p in items], page=page, per_page=per_page, total=total, pages=(total+per_page-1)//per_page)

@bp.post('/products')
@jwt_required()
@admin_required
def create_product():
    data=request.get_json(silent=True) or {}; return save_product(None, data)

@bp.put('/products/<int:pid>')
@jwt_required()
@admin_required
def update_product(pid):
    product=Product.query.get_or_404(pid); data=request.get_json(silent=True) or {}; return save_product(product,data)

def save_product(product,data):
    name=str(data.get('name', getattr(product,'name',''))).strip()
    if not name or len(name)>180: return jsonify(error='Product name is required (max 180 characters)'),400
    try: price=Decimal(str(data.get('price', getattr(product,'price',''))))
    except (InvalidOperation, ValueError, TypeError): return jsonify(error='Price must be a valid number'),400
    try: stock=int(data.get('stock', getattr(product,'stock',0)))
    except (ValueError,TypeError): return jsonify(error='Stock must be an integer'),400
    if not price.is_finite() or price<0 or price>Decimal('9999999999.99') or stock<0: return jsonify(error='Price must be finite (0 to 9,999,999,999.99) and stock cannot be negative'),400
    category_id=data.get('category_id') or None
    if category_id:
        try: category_id=int(category_id)
        except (ValueError,TypeError): return jsonify(error='Category id must be an integer'),400
        if not Category.query.get(category_id): return jsonify(error='Category not found'),404
    if product is None: product=Product(name=name,price=price,stock=stock)
    product.name=name; product.description=str(data.get('description', product.description if product.id else ''))[:10000]
    product.price=price; product.stock=stock; product.category_id=category_id
    product.image_url=str(data.get('image_url', product.image_url if product.id else ''))[:600]
    product.active=bool(data.get('active', product.active if product.id else True))
    db.session.add(product); db.session.commit(); return jsonify(product=product.public()),201

@bp.patch('/products/<int:pid>/visibility')
@jwt_required()
@admin_required
def set_product_visibility(pid):
    product=Product.query.get_or_404(pid)
    data=request.get_json(silent=True) or {}
    if not isinstance(data.get('active'),bool): return jsonify(error='Active must be true or false'),400
    product.active=data['active']
    db.session.commit()
    return jsonify(product=product.public())

@bp.delete('/products/<int:pid>')
@jwt_required()
@admin_required
def delete_product(pid):
    product=Product.query.get_or_404(pid)
    # Preserve order history, but remove product from any shopping carts.
    CartItem.query.filter_by(product_id=pid).delete(); product.active=False; db.session.commit()
    return jsonify(message='Product archived and hidden from catalog')

@bp.get('/categories')
@jwt_required()
@admin_required
def list_categories(): return jsonify(items=[c.public() for c in Category.query.order_by(Category.name).all()])

@bp.post('/categories')
@jwt_required()
@admin_required
def create_category(): return save_category(None,request.get_json(silent=True) or {})

@bp.put('/categories/<int:cid>')
@jwt_required()
@admin_required
def update_category(cid): return save_category(Category.query.get_or_404(cid),request.get_json(silent=True) or {})

def save_category(category,data):
    name=str(data.get('name', getattr(category,'name',''))).strip()
    if not name or len(name)>100: return jsonify(error='Category name is required (max 100 characters)'),400
    slug=re.sub(r'[^a-z0-9]+','-',name.lower()).strip('-') or str(uuid.uuid4())
    duplicate=Category.query.filter(func.lower(Category.name)==name.lower())
    if category: duplicate=duplicate.filter(Category.id != category.id)
    if duplicate.first(): return jsonify(error='Category already exists'),409
    if category is None: category=Category(name=name,slug=slug)
    category.name=name; category.slug=slug; db.session.add(category); db.session.commit()
    return jsonify(category=category.public()),201

@bp.delete('/categories/<int:cid>')
@jwt_required()
@admin_required
def delete_category(cid):
    category=Category.query.get_or_404(cid)
    if Product.query.filter_by(category_id=cid).first(): return jsonify(error='Move or remove category products before deleting'),409
    db.session.delete(category); db.session.commit(); return jsonify(message='Category deleted')

@bp.get('/orders')
@jwt_required()
@admin_required
def list_orders():
    query=Order.query.join(User)
    q=request.args.get('q','').strip()
    if q: query=query.filter(or_(Order.phone.ilike(f'%{q}%'),Order.recipient.ilike(f'%{q}%'),User.phone.ilike(f'%{q}%'),User.full_name.ilike(f'%{q}%')))
    status=request.args.get('status')
    if status in ORDER_STATUSES: query=query.filter(Order.status==status)
    return jsonify(items=[dict(o.public(), customer=o.user.public() if o.user else {}) for o in query.order_by(Order.created_at.desc()).limit(500).all()])

@bp.patch('/orders/<int:oid>')
@jwt_required()
@admin_required
def update_order(oid):
    order=Order.query.filter_by(id=oid).with_for_update().first_or_404(); data=request.get_json(silent=True) or {}
    status=data.get('status')
    if status is not None:
        if status not in ORDER_STATUSES: return jsonify(error='Invalid order status',allowed=ORDER_STATUSES),400
        if order.status=='Bekor qilindi' and status!='Bekor qilindi': return jsonify(error='Cancelled orders cannot be reopened'),409
        if status=='Bekor qilindi' and order.payment_status=='paid': return jsonify(error='Refund must be processed before cancelling a paid order'),409
        if status=='Bekor qilindi' and order.status!='Bekor qilindi':
            for item in order.items:
                if item.product_id:
                    Product.query.filter_by(id=item.product_id).update({Product.stock: Product.stock+item.quantity}, synchronize_session=False)
        order.status=status
    payment_status=data.get('payment_status')
    if payment_status is not None and payment_status not in ('pending','paid','failed','cancelled','refunded'):
        return jsonify(error='Invalid payment status'),400
    # Admin may record an out-of-band verified settlement, but cannot use this API to claim an online callback succeeded.
    if payment_status is not None:
        if payment_status=='paid' and order.payment_status!='paid':
            return jsonify(error='Payment status can only transition to paid through a verified provider callback'),409
        order.payment_status=payment_status
    db.session.commit(); return jsonify(order=order.public())

@bp.post('/uploads')
@jwt_required()
@admin_required
def upload_image():
    file=request.files.get('file')
    if not file or not file.filename: return jsonify(error='Select an image file'),400
    ext=Path(secure_filename(file.filename)).suffix.lower()
    if ext not in ('.png','.jpg','.jpeg','.webp'): return jsonify(error='Only PNG, JPG and WebP images are supported'),400
    header=file.stream.read(12); file.stream.seek(0)
    valid=(ext=='.png' and header.startswith(b'\x89PNG\r\n\x1a\n')) or (ext in ('.jpg','.jpeg') and header.startswith(b'\xff\xd8\xff')) or (ext=='.webp' and header.startswith(b'RIFF') and header[8:12]==b'WEBP')
    if not valid: return jsonify(error='File contents do not match an accepted image format'),400
    folder=Path(os.getenv('UPLOAD_FOLDER','uploads')); folder.mkdir(parents=True,exist_ok=True)
    filename=f'{uuid.uuid4().hex}{ext}'; file.save(folder/filename)
    # Configure a Render persistent disk mounted at /opt/render/project/src/backend/uploads for durability.
    return jsonify(image_url=f'/uploads/{filename}'),201
