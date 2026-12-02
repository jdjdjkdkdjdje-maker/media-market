import os
import click
from werkzeug.security import generate_password_hash
from .models import db, User, Admin, Category

DEFAULT_CATEGORIES=['Telefon aksessuarlari','Quloqchinlar','Zaryadlovchilar',"Telefon g'iloflari",'Smart soatlar','Bluetooth qurilmalar','Kompyuter aksessuarlari','Boshqa mahsulotlar']

def register_commands(app):
    @app.cli.command('telegram-set-webhook')
    def telegram_set_webhook():
        """Register and verify the public Telegram Bot API webhook."""
        from .telegram import configure_webhook
        try:
            info = configure_webhook()
        except RuntimeError as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(f"Telegram webhook verified: {info.get('url')}")

    @app.cli.command('seed')
    def seed():
        """Create the starter category catalog idempotently."""
        import re
        for name in DEFAULT_CATEGORIES:
            slug=re.sub(r'[^a-z0-9]+','-',name.lower()).strip('-')
            if not Category.query.filter_by(name=name).first(): db.session.add(Category(name=name,slug=slug))
        db.session.commit(); click.echo('Starter categories are ready.')
    @app.cli.command('seed-catalog')
    def seed_catalog_command():
        """Insert the repeat-safe 2,000-item Uzbek starter assortment."""
        from .catalog_seed import seed_catalog
        result = seed_catalog()
        click.echo(
            f"Catalog seed complete: {result['products_added']} new products, "
            f"{result['categories_added']} new categories; "
            f"{result['seeded_target']} catalog items are defined. Existing rows were kept."
        )

    @app.cli.command('seed-admin')
    def seed_admin():
        phone=os.getenv('ADMIN_PHONE'); password=os.getenv('ADMIN_PASSWORD')
        if not phone or not password or len(password)<12: raise click.ClickException('Set ADMIN_PHONE and ADMIN_PASSWORD (at least 12 characters) first.')
        user=User.query.filter_by(phone=phone).first()
        if not user: user=User(phone=phone,full_name='MEDIA MARKET Administrator')
        user.role='admin'; user.set_password(password); db.session.add(user); db.session.flush()
        if not Admin.query.filter_by(user_id=user.id).first(): db.session.add(Admin(user_id=user.id))
        db.session.commit(); click.echo('Administrator provisioned securely.')
