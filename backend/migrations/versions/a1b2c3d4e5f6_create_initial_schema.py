"""create initial schema

Revision ID: a1b2c3d4e5f6
Revises: 67d2cafc2d7f
Create Date: 2026-12-19 22:50:00.000000

Creates the core BizOps tables for new empty databases (such as an isolated
Docker PostgreSQL instance). If a table already exists (for example, on the
existing Windows PostgreSQL database stamped at baseline 67d2cafc2d7f), it is
skipped safely so existing data is never recreated or overwritten.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = '67d2cafc2d7f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create initial BizOps schema safely if tables do not already exist."""
    bind = op.get_bind()
    existing_tables = set(sa.inspect(bind).get_table_names())

    if 'customers' not in existing_tables:
        op.create_table(
            'customers',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('full_name', sa.String(length=150), nullable=False),
            sa.Column('email', sa.String(length=255), nullable=True),
            sa.Column('phone', sa.String(length=30), nullable=True),
            sa.Column('company', sa.String(length=150), nullable=True),
            sa.Column('is_active', sa.Boolean(), nullable=False),
            sa.Column(
                'created_at',
                sa.DateTime(timezone=True),
                server_default=sa.text('now()'),
                nullable=False,
            ),
            sa.Column(
                'updated_at',
                sa.DateTime(timezone=True),
                server_default=sa.text('now()'),
                nullable=False,
            ),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(op.f('ix_customers_id'), 'customers', ['id'], unique=False)
        op.create_index(op.f('ix_customers_email'), 'customers', ['email'], unique=True)

    if 'products' not in existing_tables:
        op.create_table(
            'products',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('name', sa.String(length=150), nullable=False),
            sa.Column('sku', sa.String(length=50), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('price', sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column('stock_quantity', sa.Integer(), nullable=False),
            sa.Column('is_active', sa.Boolean(), nullable=False),
            sa.Column(
                'created_at',
                sa.DateTime(timezone=True),
                server_default=sa.text('now()'),
                nullable=False,
            ),
            sa.Column(
                'updated_at',
                sa.DateTime(timezone=True),
                server_default=sa.text('now()'),
                nullable=False,
            ),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(op.f('ix_products_id'), 'products', ['id'], unique=False)
        op.create_index(op.f('ix_products_sku'), 'products', ['sku'], unique=True)

    if 'users' not in existing_tables:
        op.create_table(
            'users',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('full_name', sa.String(length=150), nullable=False),
            sa.Column('email', sa.String(length=255), nullable=False),
            sa.Column('hashed_password', sa.String(length=255), nullable=False),
            sa.Column('role', sa.String(length=20), nullable=False),
            sa.Column('is_active', sa.Boolean(), nullable=False),
            sa.Column(
                'created_at',
                sa.DateTime(timezone=True),
                server_default=sa.text('now()'),
                nullable=False,
            ),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(op.f('ix_users_id'), 'users', ['id'], unique=False)
        op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)

    if 'orders' not in existing_tables:
        op.create_table(
            'orders',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('customer_id', sa.Integer(), nullable=False),
            sa.Column('status', sa.String(length=30), nullable=False),
            sa.Column('total_amount', sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column(
                'created_at',
                sa.DateTime(timezone=True),
                server_default=sa.text('now()'),
                nullable=False,
            ),
            sa.Column(
                'updated_at',
                sa.DateTime(timezone=True),
                server_default=sa.text('now()'),
                nullable=False,
            ),
            sa.ForeignKeyConstraint(['customer_id'], ['customers.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(op.f('ix_orders_id'), 'orders', ['id'], unique=False)
        op.create_index(
            op.f('ix_orders_customer_id'), 'orders', ['customer_id'], unique=False
        )

    if 'order_items' not in existing_tables:
        op.create_table(
            'order_items',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('order_id', sa.Integer(), nullable=False),
            sa.Column('product_id', sa.Integer(), nullable=False),
            sa.Column('quantity', sa.Integer(), nullable=False),
            sa.Column('unit_price', sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column('subtotal', sa.Numeric(precision=12, scale=2), nullable=False),
            sa.CheckConstraint(
                'quantity > 0', name='check_order_item_quantity_positive'
            ),
            sa.ForeignKeyConstraint(['order_id'], ['orders.id']),
            sa.ForeignKeyConstraint(['product_id'], ['products.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(op.f('ix_order_items_id'), 'order_items', ['id'], unique=False)
        op.create_index(
            op.f('ix_order_items_order_id'), 'order_items', ['order_id'], unique=False
        )


def downgrade() -> None:
    """Drop initial BizOps schema tables if they exist."""
    bind = op.get_bind()
    existing_tables = set(sa.inspect(bind).get_table_names())

    if 'order_items' in existing_tables:
        op.drop_index(op.f('ix_order_items_order_id'), table_name='order_items')
        op.drop_index(op.f('ix_order_items_id'), table_name='order_items')
        op.drop_table('order_items')

    if 'orders' in existing_tables:
        op.drop_index(op.f('ix_orders_customer_id'), table_name='orders')
        op.drop_index(op.f('ix_orders_id'), table_name='orders')
        op.drop_table('orders')

    if 'users' in existing_tables:
        op.drop_index(op.f('ix_users_email'), table_name='users')
        op.drop_index(op.f('ix_users_id'), table_name='users')
        op.drop_table('users')

    if 'products' in existing_tables:
        op.drop_index(op.f('ix_products_sku'), table_name='products')
        op.drop_index(op.f('ix_products_id'), table_name='products')
        op.drop_table('products')

    if 'customers' in existing_tables:
        op.drop_index(op.f('ix_customers_email'), table_name='customers')
        op.drop_index(op.f('ix_customers_id'), table_name='customers')
        op.drop_table('customers')
