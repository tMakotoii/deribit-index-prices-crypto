from collections.abc import Sequence

from app.domain import Ticker
from app.models import Price
from app.repository import PriceRepository


class MissingPrice(LookupError):
    """No price has been recorded for this index."""


class PriceService:
    """Expose history and distinguish an absent latest observation."""

    def __init__(self, repository: PriceRepository) -> None:
        self.repository = repository

    async def history(self, ticker: Ticker) -> Sequence[Price]:
        """List observations in chronological order."""
        return await self.repository.get_all_by_ticker(ticker)

    async def latest(self, ticker: Ticker) -> Price:
        """Return a single observation or signal an empty history."""
        price = await self.repository.get_latest_by_ticker(ticker)
        if price is None:
            raise MissingPrice(ticker)
        return price

    async def filtered(self, ticker: Ticker, start: int | None, end: int | None) -> Sequence[Price]:
        """Return observations within the supplied inclusive bounds."""
        return await self.repository.get_by_ticker_and_date_range(ticker, start, end)
