from functools import wraps
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity, get_jwt
from .models import db, User, Admin


def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        verify_jwt_in_request()
        user = current_user()
        if get_jwt().get('role') != 'admin' or not user or user.role != 'admin' or not Admin.query.filter_by(user_id=user.id).first():
            return jsonify(error='Administrator access required'), 403
        return fn(*args, **kwargs)
    return wrapped


def current_user():
    identity = get_jwt_identity()
    return db.session.get(User, int(identity)) if identity else None
