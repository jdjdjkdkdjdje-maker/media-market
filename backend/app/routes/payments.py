import base64, hashlib, hmac, os
from datetime import datetime, timezone
from decimal import Decimal
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from ..models import db, Order, Payment
from ..security import current_user

bp=Blueprint('payments',__name__)

@bp.post('/initialize')
@jwt_required()
def initialize():
    data=request.get_json(silent=True) or {}; provider=str(data.get('provider','')).lower()
    if provider not in ('payme','click'): return jsonify(error='Provider must be payme or click'),400
    order=Order.query.filter_by(id=data.get('order_id'),user_id=current_user().id).first()
    if not order: return jsonify(error='Order not found'),404
    if order.payment_status=='paid': return jsonify(error='Order is already paid'),409
    if order.status=='Bekor qilindi': return jsonify(error='Cancelled orders cannot be paid'),409
    # Create/reuse an idempotent pending intent. Never change order payment status here.
    payment=Payment.query.filter_by(order_id=order.id,provider=provider).filter(Payment.status.in_(['created','pending'])).first()
    if not payment:
        payment=Payment(order_id=order.id,provider=provider,amount=order.total,status='created'); db.session.add(payment); db.session.commit()
    if provider=='payme':
        merchant=os.getenv('PAYME_MERCHANT_ID')
        if not merchant: return jsonify(error='Payme merchant integration is not configured'),503
        # Payme Checkout deep-link. The merchant callback must be configured to this API before accepting real payments.
        params=base64.b64encode(f'm={merchant};ac.order_id={order.id};a={int(Decimal(order.total)*100)};c={payment.id}'.encode()).decode()
        url=('https://checkout.paycom.uz/' if os.getenv('PAYME_TEST_MODE','true').lower()!='true' else 'https://test.paycom.uz/')+params
    else:
        merchant=os.getenv('CLICK_MERCHANT_ID'); service=os.getenv('CLICK_SERVICE_ID')
        if not merchant or not service: return jsonify(error='Click merchant integration is not configured'),503
        # Click requires hosted checkout /prepare callback wiring; redirect fields are passed as query params.
        checkout_url=os.getenv('CLICK_CHECKOUT_URL','').strip()
        if os.getenv('CLICK_TEST_MODE','true').lower()=='true' and not checkout_url:
            return jsonify(error='Configure the Click-issued sandbox checkout URL before testing Click payments'),503
        if not checkout_url: checkout_url='https://my.click.uz/services/pay'
        url=checkout_url+f'?service_id={service}&merchant_id={merchant}&amount={Decimal(order.total):.2f}&transaction_param={payment.id}'
    return jsonify(payment_id=payment.id,provider=provider,amount=float(payment.amount),payment_url=url,status=payment.status),201

def payme_authorized():
    expected=os.getenv('PAYME_SECRET_KEY','')
    auth=request.headers.get('Authorization','')
    if not expected or not auth.startswith('Basic '): return False
    try: decoded=base64.b64decode(auth[6:]).decode('utf8')
    except Exception: return False
    return hmac.compare_digest(decoded, f'Paycom:{expected}')

def payme_transaction(payment):
    state={'paid':2,'cancelled':-1,'failed':-1,'refunded':-2}.get(payment.status,1)
    stamp=int(payment.created_at.timestamp()*1000)
    return {'id':payment.transaction_id,'time':stamp,'amount':int(Decimal(payment.amount)*100),
        'account':{'order_id':str(payment.order_id)},'create_time':stamp,
        'perform_time':stamp if state in (2,-2) else 0,'cancel_time':stamp if state in (-1,-2) else 0,
        'transaction':str(payment.id),'state':state,'reason':None}

@bp.post('/payme/callback')
def payme_callback():
    if not payme_authorized(): return jsonify(error={'code':-32504,'message':'Unauthorized'}),401
    data=request.get_json(silent=True) or {}; method=data.get('method'); params=data.get('params') or {}; account=params.get('account') or {}
    payment_id=params.get('id'); order_id=account.get('order_id')
    if method not in ('CheckPerformTransaction','CreateTransaction','PerformTransaction','CancelTransaction','CheckTransaction','GetStatement'):
        return jsonify(error={'code':-32601,'message':'Method not found'},id=data.get('id'))
    if method=='GetStatement':
        try:
            start=datetime.fromtimestamp(int(params['from'])/1000,tz=timezone.utc)
            end=datetime.fromtimestamp(int(params['to'])/1000,tz=timezone.utc)
        except (KeyError,ValueError,TypeError,OverflowError):
            return jsonify(error={'code':-32602,'message':'Invalid statement period'},id=data.get('id'))
        rows=Payment.query.filter(Payment.provider=='payme',Payment.transaction_id.isnot(None),Payment.created_at>=start,Payment.created_at<=end).order_by(Payment.created_at).limit(500).all()
        return jsonify(result={'transactions':[payme_transaction(row) for row in rows]},id=data.get('id'))
    # Callback params.id is the provider transaction ID after CreateTransaction;
    # before that, resolve the pending payment through its trusted order account.
    payment=Payment.query.filter_by(transaction_id=str(payment_id),provider='payme').first() if payment_id else None
    if not payment and order_id:
        payment=Payment.query.filter_by(order_id=order_id,provider='payme').order_by(Payment.id.desc()).first()
    if not payment:
        return jsonify(error={'code':-31050,'message':'Order/payment not found'},id=data.get('id'))
    order=db.session.get(Order,payment.order_id)
    if order_id is not None and str(order_id)!=str(payment.order_id):
        return jsonify(error={'code':-31050,'message':'Account order does not match transaction'},id=data.get('id'))
    expected_amount=int(Decimal(payment.amount)*100)
    try: callback_amount=int(params['amount']) if params.get('amount') is not None else expected_amount
    except (ValueError,TypeError): return jsonify(error={'code':-32602,'message':'Invalid amount'},id=data.get('id'))
    if callback_amount!=expected_amount:
        return jsonify(error={'code':-31001,'message':'Incorrect amount'},id=data.get('id'))
    if method=='CheckPerformTransaction': return jsonify(result={'allow':order.payment_status!='paid' and order.status!='Bekor qilindi'},id=data.get('id'))
    if method=='CreateTransaction':
        if order.payment_status=='paid' or order.status=='Bekor qilindi':
            return jsonify(error={'code':-31008,'message':'Order cannot accept payment'},id=data.get('id'))
        tx=str(params.get('id',''))
        if not tx: return jsonify(error={'code':-32602,'message':'Transaction ID is required'},id=data.get('id'))
        existing=Payment.query.filter_by(transaction_id=tx).first()
        if existing and existing.id!=payment.id: return jsonify(error={'code':-31099,'message':'Duplicate transaction'},id=data.get('id'))
        if payment.transaction_id and payment.transaction_id!=tx: return jsonify(error={'code':-31099,'message':'Payment already has another transaction'},id=data.get('id'))
        payment.transaction_id=tx; payment.status='pending'; db.session.commit()
        return jsonify(result={'create_time':int(payment.created_at.timestamp()*1000),'transaction':str(payment.id),'state':1},id=data.get('id'))
    if method=='PerformTransaction':
        if not payment.transaction_id: return jsonify(error={'code':-31008,'message':'Transaction not created'},id=data.get('id'))
        if payment.status in ('cancelled','failed','refunded') or order.status=='Bekor qilindi':
            return jsonify(error={'code':-31008,'message':'Transaction cannot be performed'},id=data.get('id'))
        if order.payment_status!='paid':
            payment.status='paid'; order.payment_status='paid'; db.session.commit()
        return jsonify(result={'transaction':str(payment.id),'perform_time':int(datetime.now(timezone.utc).timestamp()*1000),'state':2},id=data.get('id'))
    if method=='CancelTransaction':
        was_paid=payment.status=='paid' or order.payment_status=='paid'
        payment.status='refunded' if was_paid else 'cancelled'
        order.payment_status='refunded' if was_paid else 'cancelled'
        db.session.commit()
        return jsonify(result={'transaction':str(payment.id),'cancel_time':int(payment.created_at.timestamp()*1000),'state':-2 if was_paid else -1},id=data.get('id'))
    return jsonify(result=payme_transaction(payment),id=data.get('id'))

@bp.post('/click/prepare')
def click_prepare():
    data=request.form or request.get_json(silent=True) or {}
    secret=os.getenv('CLICK_SECRET_KEY','')
    if not secret: return jsonify(error=-1,error_note='Click integration is not configured'),503
    try:
        click_trans_id=str(data['click_trans_id']); service_id=str(data['service_id']); merchant_trans_id=str(data['merchant_trans_id']); amount=str(data['amount']); action=str(data['action']); sign_time=str(data['sign_time']); sign=str(data['sign_string'])
        if not os.getenv('CLICK_SERVICE_ID') or service_id!=os.getenv('CLICK_SERVICE_ID'): return jsonify(error=-1,error_note='Unknown service'),200
        expected=hashlib.md5(f'{click_trans_id}{service_id}{secret}{merchant_trans_id}{amount}{action}{sign_time}'.encode()).hexdigest()
        if not hmac.compare_digest(sign,expected): return jsonify(error=-1,error_note='Sign check failed'),200
        payment=Payment.query.filter_by(id=int(merchant_trans_id),provider='click').first()
        if not payment or Decimal(amount)!=Decimal(payment.amount): return jsonify(error=-5,error_note='Payment not found or amount mismatch'),200
        order=db.session.get(Order,payment.order_id)
        if order.payment_status=='paid' or order.status=='Bekor qilindi': return jsonify(error=-9,error_note='Order cannot accept payment'),200
        existing=Payment.query.filter_by(transaction_id=click_trans_id).first()
        if existing and existing.id!=payment.id: return jsonify(error=-4,error_note='Duplicate transaction'),200
        if payment.transaction_id and payment.transaction_id!=click_trans_id: return jsonify(error=-4,error_note='Payment already linked to another transaction'),200
        if int(action)!=0: return jsonify(error=-3,error_note='Invalid action'),200
        if payment.transaction_id==click_trans_id and payment.status=='pending':
            return jsonify(click_trans_id=click_trans_id,merchant_trans_id=merchant_trans_id,merchant_prepare_id=payment.id,error=0,error_note='Success'),200
        payment.transaction_id=click_trans_id; payment.status='pending'; db.session.commit()
        return jsonify(click_trans_id=click_trans_id,merchant_trans_id=merchant_trans_id,merchant_prepare_id=payment.id,error=0,error_note='Success'),200
    except (KeyError,ValueError,ArithmeticError): return jsonify(error=-8,error_note='Invalid request'),200

@bp.post('/click/complete')
def click_complete():
    data=request.form or request.get_json(silent=True) or {}; secret=os.getenv('CLICK_SECRET_KEY','')
    if not secret: return jsonify(error=-1,error_note='Click integration is not configured'),503
    try:
        click_trans_id=str(data['click_trans_id']); service_id=str(data['service_id']); merchant_trans_id=str(data['merchant_trans_id']); merchant_prepare_id=str(data.get('merchant_prepare_id','')); amount=str(data['amount']); action=str(data['action']); sign_time=str(data['sign_time']); sign=str(data['sign_string']); error_code=int(data.get('error',0))
        if not os.getenv('CLICK_SERVICE_ID') or service_id!=os.getenv('CLICK_SERVICE_ID'): return jsonify(error=-1,error_note='Unknown service'),200
        expected=hashlib.md5(f'{click_trans_id}{service_id}{secret}{merchant_trans_id}{merchant_prepare_id}{amount}{action}{error_code}{sign_time}'.encode()).hexdigest()
        if not hmac.compare_digest(sign,expected): return jsonify(error=-1,error_note='Sign check failed'),200
        payment=Payment.query.filter_by(id=int(merchant_trans_id),provider='click').first()
        if not payment or payment.transaction_id!=click_trans_id: return jsonify(error=-6,error_note='Transaction not found'),200
        if Decimal(amount)!=Decimal(payment.amount): return jsonify(error=-5,error_note='Amount mismatch'),200
        order=db.session.get(Order,payment.order_id)
        if error_code<0 and order.payment_status!='paid':
            payment.status='failed'; order.payment_status='failed'
        elif error_code>=0 and order.payment_status!='paid':
            payment.status='paid'; order.payment_status='paid'
        db.session.commit()
        return jsonify(click_trans_id=click_trans_id,merchant_trans_id=merchant_trans_id,merchant_confirm_id=payment.id,error=0,error_note='Success'),200
    except (KeyError,ValueError,ArithmeticError): return jsonify(error=-8,error_note='Invalid request'),200
