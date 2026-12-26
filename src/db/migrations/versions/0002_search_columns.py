"""Add the columns that search needs.

Revision ID: 0002
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('package', sa.Column('keywords', postgresql.ARRAY(sa.String()), nullable=True))
    op.add_column('package', sa.Column('embedded_from', sa.String(), nullable=True))


def downgrade():
    op.drop_column('package', 'embedded_from')
    op.drop_column('package', 'keywords')
