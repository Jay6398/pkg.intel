"""Add the columns that the risk score needs.

Revision ID: 0003
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('package', sa.Column('vulns_version', sa.String(), nullable=True))
    op.add_column('package', sa.Column('tree_version', sa.String(), nullable=True))
    op.add_column('package', sa.Column('tree_package_count', sa.Integer(), nullable=True))
    op.add_column('package', sa.Column('tree_depth', sa.Integer(), nullable=True))
    op.add_column('package', sa.Column('risk_reasons', postgresql.JSONB(), nullable=True))


def downgrade():
    for name in ('risk_reasons', 'tree_depth', 'tree_package_count', 'tree_version',
                 'vulns_version'):
        op.drop_column('package', name)
