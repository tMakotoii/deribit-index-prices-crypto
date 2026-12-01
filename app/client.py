import asyncio
import json
import logging
from decimal import Decimal

import aiohttp

from app.domain import Ticker


class DeribitError(RuntimeError):
    """The exchange could not supply a usable index price."""


class DeribitClient:
    """Read the public index endpoint using a caller-owned HTTP session."""

    def __init__(self, session: aiohttp.ClientSession, base_url: str) -> None:
        self.session = session
        self.url = base_url.rstrip("/") + "/public/get_index_price"

    async def get_index_price(self, ticker: str) -> Decimal:
        """Validate the ticker and decode JSON numbers directly into decimals."""
        index = Ticker(ticker)
        try:
            async with self.session.get(self.url, params={"index_name": index.value}) as response:
                response.raise_for_status()
                payload = json.loads(await response.text(), parse_float=Decimal)
                if "error" in payload:
                    raise ValueError("JSON-RPC error")
                value = payload["result"]["index_price"]
                if type(value) not in (Decimal, int):
                    raise ValueError("Expected a JSON number")
                price = Decimal(value)
                if not price.is_finite() or not 0 < price < 10**12:
                    raise ValueError("Index price outside supported range")
                return price
        except (aiohttp.ClientError, asyncio.TimeoutError, KeyError, ValueError, TypeError) as exc:
            logging.getLogger(__name__).warning("Index request failed for %s: %s", index, exc)
            raise DeribitError(f"Index request failed for {index}") from exc
