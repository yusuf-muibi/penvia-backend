"""store money as numeric and record income once per month

Revision ID: c8d2e3f4a5b6
Revises: b7c1d2e3f4a5
Create Date: 2026-12-21 21:30:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c8d2e3f4a5b6'
down_revision = 'b7c1d2e3f4a5'
branch_labels = None
depends_on = None

MONEY = {
    'users': ('monthly_income', 'savings_balance', 'previous_80_balance'),
    'spendings': ('amount',),
    'budgets': ('limit', 'spent'),
}


def change_money(old, new):
    for table, columns in MONEY.items():
        with op.batch_alter_table(table, schema=None) as batch_op:
            for column in columns:
                batch_op.alter_column(column, existing_type=old, type_=new)


def upgrade():
    change_money(sa.Float(), sa.Numeric(14, 2))
    op.create_table(
        'incomes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('month', sa.Date(), nullable=False),
        sa.Column('amount', sa.Numeric(14, 2), nullable=False),
        sa.Column('savings', sa.Numeric(14, 2), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.UniqueConstraint('user_id', 'month', name='uq_incomes_user_month'),
    )


def downgrade():
    op.drop_table('incomes')
    change_money(sa.Numeric(14, 2), sa.Float())
