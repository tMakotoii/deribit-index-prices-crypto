from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import aiohttp
import pytest

from app.client import DeribitClient, DeribitError


@pytest.mark.asyncio
async def test_index_price() -> None:
    session = MagicMock(spec=aiohttp.ClientSession)
    response = MagicMock()
    response.text = AsyncMock(return_value='{"result":{"index_price":12345678901.12345678}}')
    session.get.return_value.__aenter__.return_value = response
    client = DeribitClient(session, "https://example.test/api/v2/")
    assert await client.get_index_price("btc_usd") == Decimal("12345678901.12345678")
    session.get.assert_called_once_with("https://example.test/api/v2/public/get_index_price",
                                        params={"index_name": "btc_usd"})


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [TimeoutError(), aiohttp.ClientConnectionError()])
async def test_transport_error(error: Exception) -> None:
    session = MagicMock()
    session.get.return_value.__aenter__.side_effect = error
    with pytest.raises(DeribitError):
        await DeribitClient(session, "https://example.test").get_index_price("eth_usd")


@pytest.mark.asyncio
@pytest.mark.parametrize("body", ["{}", "bad json", '{"error":{"code":123}}', '{"result":{"index_price":false}}'])
async def test_invalid_response(body: str) -> None:
    session = MagicMock()
    response = MagicMock()
    response.text = AsyncMock(return_value=body)
    session.get.return_value.__aenter__.return_value = response
    with pytest.raises(DeribitError):
        await DeribitClient(session, "https://example.test").get_index_price("eth_usd")


@pytest.mark.asyncio
async def test_unsupported_index() -> None:
    session = MagicMock()
    with pytest.raises(ValueError):
        await DeribitClient(session, "https://example.test").get_index_price("doge_usd")
    session.get.assert_not_called()
