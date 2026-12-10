"""Add csat_ratings table for post-chat satisfaction surveys.

Revision ID: 0004_add_csat_ratings
Revises: 0003_add_cart_items
Create Date: 2026-12-07
"""
import sqlalchemy as sa
from alembic import op
from backend.models import CsatRating

revision = '0004_add_csat_ratings'
down_revision = '0003_add_cart_items'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    CsatRating.__table__.create(bind=bind, checkfirst=True)


def downgrade() -> None:
    op.drop_table('csat_ratings')
