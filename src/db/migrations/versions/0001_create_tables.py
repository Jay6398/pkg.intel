"""Create the extension and every table of the data model.

Revision ID: 0001
"""
from alembic import op
import pgvector.sqlalchemy
import sqlalchemy as sa


revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")  # needed for the embedding column
    op.create_table('cleanup_run',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('dry_run', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('packages_deleted', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('db_size_before_mb', sa.Double(), nullable=True),
    sa.Column('db_size_after_mb', sa.Double(), nullable=True),
    sa.Column('status', sa.String(), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_cleanup_run'))
    )
    op.create_table('ingest_run',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('job_name', sa.String(), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('packages_updated', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('new_vulnerabilities', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('status', sa.String(), nullable=False),
    sa.CheckConstraint("status IN ('running', 'success', 'partial', 'failed')", name=op.f('ck_ingest_run_status')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_ingest_run'))
    )
    op.create_table('maintainer',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('username', sa.String(), nullable=False),
    sa.Column('source', sa.String(), nullable=False),
    sa.Column('is_organisation', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_maintainer')),
    sa.UniqueConstraint('source', 'username', 'is_organisation', name=op.f('uq_maintainer_source_username_is_organisation'))
    )
    op.create_table('package',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('ecosystem', sa.String(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('latest_version', sa.String(), nullable=True),
    sa.Column('summary', sa.String(), nullable=True),
    sa.Column('size_mb', sa.Double(), nullable=True),
    sa.Column('direct_dependency_count', sa.Integer(), nullable=True),
    sa.Column('embedding', pgvector.sqlalchemy.vector.VECTOR(dim=384), nullable=True),
    sa.Column('dependents_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('weekly_downloads', sa.Integer(), nullable=True),
    sa.Column('last_release', sa.Date(), nullable=True),
    sa.Column('is_deprecated', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('is_stub', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('source', sa.String(), nullable=True),
    sa.Column('is_pinned', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('added_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('risk_score', sa.Double(), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("ecosystem IN ('pypi', 'npm')", name=op.f('ck_package_ecosystem')),
    sa.CheckConstraint("source IN ('curated', 'on_demand')", name=op.f('ck_package_source')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_package')),
    sa.UniqueConstraint('ecosystem', 'name', name=op.f('uq_package_ecosystem_name'))
    )
    op.create_table('fetch_job',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('ecosystem', sa.String(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('package_id', sa.Integer(), nullable=True),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('error_message', sa.String(), nullable=True),
    sa.Column('requested_by', sa.String(), nullable=True),
    sa.Column('requested_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("status IN ('pending', 'done', 'failed')", name=op.f('ck_fetch_job_status')),
    sa.ForeignKeyConstraint(['package_id'], ['package.id'], name=op.f('fk_fetch_job_package_id'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_fetch_job'))
    )
    op.create_table('package_dependency',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('package_id', sa.Integer(), nullable=False),
    sa.Column('depends_on_id', sa.Integer(), nullable=False),
    sa.Column('version_range', sa.String(), nullable=True),
    sa.Column('is_dev_only', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.ForeignKeyConstraint(['depends_on_id'], ['package.id'], name=op.f('fk_package_dependency_depends_on_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['package_id'], ['package.id'], name=op.f('fk_package_dependency_package_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_package_dependency')),
    sa.UniqueConstraint('package_id', 'depends_on_id', name=op.f('uq_package_dependency_package_id_depends_on_id'))
    )
    op.create_index(op.f('ix_package_dependency_depends_on_id'), 'package_dependency', ['depends_on_id'], unique=False)
    op.create_table('package_maintainer',
    sa.Column('package_id', sa.Integer(), nullable=False),
    sa.Column('maintainer_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['maintainer_id'], ['maintainer.id'], name=op.f('fk_package_maintainer_maintainer_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['package_id'], ['package.id'], name=op.f('fk_package_maintainer_package_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('package_id', 'maintainer_id', name=op.f('pk_package_maintainer'))
    )
    op.create_index(op.f('ix_package_maintainer_maintainer_id'), 'package_maintainer', ['maintainer_id'], unique=False)
    op.create_table('package_usage',
    sa.Column('package_id', sa.Integer(), nullable=False),
    sa.Column('view_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('search_hit_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('last_accessed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('first_added_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['package_id'], ['package.id'], name=op.f('fk_package_usage_package_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('package_id', name=op.f('pk_package_usage'))
    )
    op.create_table('vulnerability',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('package_id', sa.Integer(), nullable=False),
    sa.Column('osv_id', sa.String(), nullable=False),
    sa.Column('severity', sa.String(), nullable=True),
    sa.Column('affected_versions', sa.String(), nullable=True),
    sa.Column('fixed_version', sa.String(), nullable=True),
    sa.Column('published', sa.Date(), nullable=True),
    sa.ForeignKeyConstraint(['package_id'], ['package.id'], name=op.f('fk_vulnerability_package_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_vulnerability')),
    sa.UniqueConstraint('package_id', 'osv_id', name=op.f('uq_vulnerability_package_id_osv_id'))
    )


def downgrade():
    op.drop_table('vulnerability')
    op.drop_table('package_usage')
    op.drop_index(op.f('ix_package_maintainer_maintainer_id'), table_name='package_maintainer')
    op.drop_table('package_maintainer')
    op.drop_index(op.f('ix_package_dependency_depends_on_id'), table_name='package_dependency')
    op.drop_table('package_dependency')
    op.drop_table('fetch_job')
    op.drop_table('package')
    op.drop_table('maintainer')
    op.drop_table('ingest_run')
    op.drop_table('cleanup_run')
