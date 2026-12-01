from collections.abc import Sequence
from dataclasses import asdict

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain import Observation, Ticker
from app.models import Price


class PriceRepository:
    """Execute price queries within the transaction owned by the caller."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_all_by_ticker(self, ticker: Ticker) -> Sequence[Price]:
        """Return chronological history for one index."""
        return await self.get_by_ticker_and_date_range(ticker, None, None)

    async def get_latest_by_ticker(self, ticker: Ticker) -> Price | None:
        """Read the newest sample using the ordered composite index."""
        query = select(Price).where(Price.ticker == ticker).order_by(Price.timestamp.desc())
        return await self.session.scalar(query.limit(1))

    async def get_by_ticker_and_date_range(
        self, ticker: Ticker, from_ts: int | None, to_ts: int | None
    ) -> Sequence[Price]:
        """Apply inclusive lower and upper bounds independently."""
        query = select(Price).where(Price.ticker == ticker)
        if from_ts is not None:
            query = query.where(Price.timestamp >= from_ts)
        if to_ts is not None:
            query = query.where(Price.timestamp <= to_ts)
        return (await self.session.scalars(query.order_by(Price.timestamp))).all()

    async def bulk_create(self, prices: Sequence[Observation]) -> None:
        """Insert a batch atomically, preserving previously committed samples."""
        if prices:
            statement = insert(Price).values([asdict(price) for price in prices])
            await self.session.execute(statement.on_conflict_do_nothing(
                index_elements=[Price.ticker, Price.timestamp]))
