"""add Telegram identity and short-lived Telegram OTP challenges

Revision ID: 9d3a6f4c1b20
Revises: 0c62995382cc
Create Date: 2026-12-01
"""
from alembic import op
import sqlalchemy as sa

revision = '9d3a6f4c1b20'
down_revision = '0c62995382cc'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('user', sa.Column('telegram_user_id', sa.String(length=32), nullable=True))
    op.create_index('ix_user_telegram_user_id', 'user', ['telegram_user_id'], unique=True)
    op.create_table(
        'telegram_auth_challenge',
        sa.Column('id', sa.String(length=48), nullable=False),
        sa.Column('phone', sa.String(length=20), nullable=False),
        sa.Column('purpose', sa.String(length=20), nullable=False),
        sa.Column('full_name', sa.String(length=120), nullable=True),
        sa.Column('start_token_hash', sa.String(length=64), nullable=False),
        sa.Column('telegram_user_id', sa.String(length=32), nullable=True),
        sa.Column('code_hash', sa.String(length=64), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('code_expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_sent_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('start_used_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('attempts', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('locked_until', sa.DateTime(timezone=True), nullable=True),
        sa.Column('consumed_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('start_token_hash'),
    )
    op.create_index('ix_telegram_auth_challenge_phone', 'telegram_auth_challenge', ['phone'], unique=False)
    op.create_index('ix_telegram_auth_challenge_telegram_user_id', 'telegram_auth_challenge', ['telegram_user_id'], unique=False)


def downgrade():
    op.drop_index('ix_telegram_auth_challenge_telegram_user_id', table_name='telegram_auth_challenge')
    op.drop_index('ix_telegram_auth_challenge_phone', table_name='telegram_auth_challenge')
    op.drop_table('telegram_auth_challenge')
    op.drop_index('ix_user_telegram_user_id', table_name='user')
    op.drop_column('user', 'telegram_user_id')
