import asyncio

from aiohttp import ClientSession, ClientTimeout
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.client import DeribitClient
from app.config import Settings
from app.domain import Observation, Ticker
from app.repository import PriceRepository


async def fetch_and_store_prices(settings: Settings, timestamp: int) -> None:
    """Fetch both indices concurrently and commit only a complete minute."""
    async with ClientSession(timeout=ClientTimeout(total=settings.http_timeout)) as session:
        client = DeribitClient(session, str(settings.deribit_base_url))
        async with asyncio.TaskGroup() as group:
            requests = {ticker: group.create_task(client.get_index_price(ticker)) for ticker in Ticker}
    prices = [Observation(ticker, task.result(), timestamp) for ticker, task in requests.items()]
    engine = create_async_engine(settings.database_url)
    try:
        async with async_sessionmaker(engine).begin() as db:
            await PriceRepository(db).bulk_create(prices)
    finally:
        await engine.dispose()
