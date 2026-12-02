import os
import secrets
from pathlib import Path
from datetime import timedelta
from flask import Flask, jsonify, redirect, send_from_directory
from sqlalchemy import inspect, text
from werkzeug.exceptions import HTTPException
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from .models import db

jwt = JWTManager()
migrate = Migrate()


def normalize_database_url(database_url):
    """Use Psycopg 3 for PostgreSQL URLs, including Neon connection strings."""
    if database_url.startswith('postgres://'):
        return database_url.replace('postgres://', 'postgresql+psycopg://', 1)
    if database_url.startswith('postgresql://'):
        return database_url.replace('postgresql://', 'postgresql+psycopg://', 1)
    return database_url


def create_app(test_config=None):
    app = Flask(__name__)
    database_url = os.getenv('DATABASE_URL') or 'sqlite:///media_market.db'
    production = (
        os.getenv('FLASK_ENV', '').lower() == 'production'
        or os.getenv('RENDER', '').lower() == 'true'
    )
    database_url = normalize_database_url(database_url)
    if production:
        secret = os.getenv('SECRET_KEY', '')
        jwt_secret = os.getenv('JWT_SECRET', '')
        if len(secret) < 32 or len(jwt_secret) < 32 or secret == jwt_secret:
            raise RuntimeError('Production requires distinct SECRET_KEY and JWT_SECRET values of at least 32 characters.')
    app.config.update(
        SECRET_KEY=os.getenv('SECRET_KEY') or secrets.token_hex(32),
        JWT_SECRET_KEY=os.getenv('JWT_SECRET') or secrets.token_hex(32),
        JWT_ACCESS_TOKEN_EXPIRES=timedelta(hours=12),
        SQLALCHEMY_DATABASE_URI=database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        JSON_SORT_KEYS=False,
        MAX_CONTENT_LENGTH=8 * 1024 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    configured_database_url = str(app.config['SQLALCHEMY_DATABASE_URI'])
    if production and not app.testing and not configured_database_url.startswith('postgresql+psycopg://'):
        raise RuntimeError(
            'Render production requires its PostgreSQL DATABASE_URL (Psycopg 3); '
            'refusing to start against ephemeral SQLite. Check the Render Blueprint database binding.'
        )
    if configured_database_url.startswith('sqlite:') and ':memory:' not in configured_database_url:
        # Flask-SQLAlchemy resolves relative SQLite URLs under instance_path.
        # Ensure local development and CLI migration commands can create that file.
        Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    @jwt.token_in_blocklist_loader
    def is_token_revoked(_jwt_header, jwt_payload):
        from .models import RevokedToken
        return db.session.query(RevokedToken.id).filter_by(jti=jwt_payload['jti']).first() is not None

    origins = os.getenv('CORS_ORIGINS', '*').split(',')
    CORS(app, resources={r'/api/*': {'origins': origins}})

    from .commands import register_commands
    register_commands(app)
    from .routes.auth import bp as auth_bp
    from .routes.store import bp as store_bp
    from .routes.admin import bp as admin_bp
    from .routes.payments import bp as payments_bp
    from .telegram import bp as telegram_bp
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(store_bp, url_prefix='/api')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    app.register_blueprint(payments_bp, url_prefix='/api/payments')
    app.register_blueprint(telegram_bp)

    admin_dir = Path(__file__).resolve().parents[2] / 'admin'

    @app.get('/')
    def home():
        return redirect('/admin')

    @app.get('/admin')
    @app.get('/admin/')
    def admin_dashboard():
        return send_from_directory(admin_dir, 'index.html')

    @app.get('/admin/<path:asset>')
    def admin_assets(asset):
        return send_from_directory(admin_dir, asset)

    @app.get('/uploads/<path:filename>')
    def uploaded_file(filename):
        return send_from_directory(os.getenv('UPLOAD_FOLDER', 'uploads'), filename)

    @app.get('/health')
    @app.get('/api/health')
    def health():
        try:
            db.session.execute(text('SELECT 1'))
            expected_tables = set(db.metadata.tables)
            present_tables = set(inspect(db.engine).get_table_names())
            missing_tables = sorted(expected_tables - present_tables)
            if missing_tables:
                app.logger.error('Database schema is incomplete; missing tables: %s', ', '.join(missing_tables))
                return jsonify(
                    status='error', service='MEDIA MARKET API', database='schema_incomplete',
                    missing_tables=missing_tables,
                ), 503
            return jsonify(status='ok', service='MEDIA MARKET API', database='ok'), 200
        except Exception:
            db.session.rollback()
            app.logger.exception('Health check database/schema query failed')
            return jsonify(status='error', service='MEDIA MARKET API', database='unavailable'), 503

    @app.get('/api/docs')
    def docs():
        return jsonify({
            'api_version': '1.0.0',
            'info': {'title': 'MEDIA MARKET API', 'description': 'REST API for the MEDIA MARKET mobile store and admin dashboard.'},
            'documentation': '/README.md (repository) or docs/API.md',
            'authentication': 'Bearer JWT; admin routes also require a provisioned Admin record.',
            'endpoints': [
                'POST /api/auth/otp', 'POST /api/auth/verify', 'POST /api/auth/telegram/start', 'GET /api/auth/telegram/status', 'POST /api/auth/telegram/verify', 'POST /api/auth/telegram/resend', 'POST /api/auth/admin-login', 'GET/PATCH /api/auth/me', 'POST /api/auth/logout', 'POST /api/telegram/webhook', 'GET /health',
                'GET /api/products', 'GET /api/products/{id}', 'GET /api/categories',
                'GET/POST /api/favorites', 'DELETE /api/favorites/{product_id}',
                'GET/POST /api/cart', 'POST /api/cart/items', 'PATCH/DELETE /api/cart/items/{product_id}',
                'GET/POST /api/addresses', 'GET/POST /api/orders', 'GET /api/orders/{id}',
                'POST /api/payments/initialize', 'POST /api/payments/payme/callback', 'POST /api/payments/click/prepare', 'POST /api/payments/click/complete',
                'GET /api/admin/stats', 'GET/POST /api/admin/products', 'PUT/DELETE /api/admin/products/{id}',
                'GET/POST /api/admin/categories', 'PUT/DELETE /api/admin/categories/{id}', 'GET/PATCH /api/admin/orders', 'POST /api/admin/uploads',
                'GET /api/health'
            ]
        }), 200

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.description or 'HTTP request failed'), error.code

    @app.errorhandler(404)
    def not_found(_):
        return jsonify(error='Not found'), 404

    @app.errorhandler(413)
    def too_large(_):
        return jsonify(error='Upload exceeds 8 MB limit'), 413

    @app.errorhandler(500)
    def server_error(_):
        db.session.rollback()
        app.logger.exception('Unhandled server error')
        return jsonify(error='Internal server error'), 500

    return app
