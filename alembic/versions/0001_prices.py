"""Create the index price history."""
from alembic import op
import sqlalchemy as sa

revision = "0001_prices"
down_revision = None


def upgrade() -> None:
    """Install history and lookup indexes."""
    op.create_table("prices",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("ticker", sa.String(16), nullable=False),
        sa.Column("price", sa.Numeric(20, 8), nullable=False),
        sa.Column("timestamp", sa.BigInteger(), nullable=False))
    op.create_index("ix_prices_timestamp", "prices", ["timestamp"])
    op.create_index("ix_prices_ticker", "prices", ["ticker"])
    op.create_index("uq_prices_ticker_timestamp", "prices", ["ticker", "timestamp"], unique=True)


def downgrade() -> None:
    """Remove the price history and its indexes."""
    op.drop_table("prices")
