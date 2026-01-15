"""Initial schema

Revision ID: 001
Revises: 
Create Date: 2026-01-15 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, ARRAY

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create searches table
    op.create_table(
        'searches',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('keywords', ARRAY(sa.Text), nullable=False),
        sa.Column('price_min', sa.Float, nullable=False),
        sa.Column('price_max', sa.Float, nullable=False),
        sa.Column('currency', sa.String(10), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('completed_at', sa.DateTime, nullable=True),
    )
    
    # Create results table
    op.create_table(
        'results',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('search_id', UUID(as_uuid=True), nullable=False),
        sa.Column('site', sa.String(100), nullable=False),
        sa.Column('title', sa.Text, nullable=False),
        sa.Column('price', sa.Float, nullable=False),
        sa.Column('currency', sa.String(10), nullable=False),
        sa.Column('url', sa.Text, nullable=False),
        sa.Column('image_url', sa.Text, nullable=True),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('is_validated', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('validation_reason', sa.Text, nullable=True),
        sa.Column('is_favorite', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('is_deleted', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('scraped_at', sa.DateTime, nullable=False),
        sa.ForeignKeyConstraint(['search_id'], ['searches.id'], ondelete='CASCADE'),
    )
    
    # Create indexes
    op.create_index('idx_results_search_id', 'results', ['search_id'])
    op.create_index('idx_results_is_favorite', 'results', ['is_favorite'])
    op.create_index('idx_searches_status', 'searches', ['status'])


def downgrade() -> None:
    op.drop_index('idx_searches_status')
    op.drop_index('idx_results_is_favorite')
    op.drop_index('idx_results_search_id')
    op.drop_table('results')
    op.drop_table('searches')
