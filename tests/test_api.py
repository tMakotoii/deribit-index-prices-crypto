from collections.abc import AsyncIterator
from decimal import Decimal
from unittest.mock import create_autospec

import httpx
import pytest
import pytest_asyncio

from app.main import create_app, service_dependency
from app.models import Price
from app.repository import PriceRepository
from app.service import PriceService


@pytest_asyncio.fixture
async def api() -> AsyncIterator[tuple[httpx.AsyncClient, PriceRepository]]:
    """Exercise routing, service logic and serialization with a repository double."""
    app = create_app()
    repo = create_autospec(PriceRepository, instance=True)
    app.dependency_overrides[service_dependency] = lambda: PriceService(repo)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        yield client, repo


@pytest.mark.asyncio
async def test_history_and_latest(api: tuple) -> None:
    client, repo = api
    price = Price(id=1, ticker="btc_usd", price=Decimal("42.12345678"), timestamp=120)
    repo.get_all_by_ticker.return_value = [price]
    repo.get_latest_by_ticker.return_value = price
    root = "/api/v1/prices"
    latest = await client.get(root + "/latest?ticker=btc_usd")
    assert latest.status_code == 200
    assert latest.json()["price"] == "42.12345678"
    assert (await client.get(root + "?ticker=btc_usd")).json() == [latest.json()]


@pytest.mark.asyncio
async def test_empty(api: tuple) -> None:
    client, repo = api
    repo.get_latest_by_ticker.return_value = None
    repo.get_all_by_ticker.return_value = []
    assert (await client.get("/api/v1/prices/latest?ticker=eth_usd")).status_code == 404
    assert (await client.get("/api/v1/prices?ticker=eth_usd")).json() == []


@pytest.mark.asyncio
@pytest.mark.parametrize("query", ["", "ticker=bad", "ticker=eth_usd&from=-1",
                                   "ticker=eth_usd&from=3&to=2", "ticker=eth_usd&to=text"])
async def test_invalid_filter(api: tuple, query: str) -> None:
    assert (await api[0].get("/api/v1/prices/filter?" + query)).status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize(("query", "start", "end"), [
    ("", None, None), ("&from=0", 0, None), ("&to=60", None, 60), ("&from=1&to=1", 1, 1)])
async def test_filter(api: tuple, query: str, start: int | None, end: int | None) -> None:
    client, repo = api
    repo.get_by_ticker_and_date_range.return_value = []
    response = await client.get("/api/v1/prices/filter?ticker=eth_usd" + query)
    assert response.json() == []
    repo.get_by_ticker_and_date_range.assert_awaited_once_with("eth_usd", start, end)
