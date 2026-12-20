"""add budget fields, spending category and admin flag

Revision ID: b7c1d2e3f4a5
Revises: 95e61dc51540
Create Date: 2026-12-20 16:30:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b7c1d2e3f4a5'
down_revision = '95e61dc51540'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column('is_admin', sa.Boolean(), server_default=sa.false(), nullable=False))
        batch_op.add_column(sa.Column('monthly_income', sa.Float(), server_default='0', nullable=False))
        batch_op.add_column(sa.Column('savings_balance', sa.Float(), server_default='0', nullable=False))
        batch_op.add_column(sa.Column('previous_80_balance', sa.Float(), server_default='0', nullable=False))

    with op.batch_alter_table('spendings', schema=None) as batch_op:
        batch_op.add_column(sa.Column('category', sa.String(length=20), server_default='essentials', nullable=False))


def downgrade():
    with op.batch_alter_table('spendings', schema=None) as batch_op:
        batch_op.drop_column('category')

    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_column('previous_80_balance')
        batch_op.drop_column('savings_balance')
        batch_op.drop_column('monthly_income')
        batch_op.drop_column('is_admin')
