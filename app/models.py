from decimal import Decimal

from sqlalchemy import BigInteger, Index, Numeric, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Metadata shared by the ORM and migration tooling."""


class Price(Base):
    """Persist an exact price and its UNIX timestamp in seconds."""

    __tablename__ = "prices"
    __table_args__ = (Index("uq_prices_ticker_timestamp", "ticker", "timestamp", unique=True),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    ticker: Mapped[str] = mapped_column(String(16), index=True)
    price: Mapped[Decimal] = mapped_column(Numeric(20, 8))
    timestamp: Mapped[int] = mapped_column(BigInteger, index=True)
