from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum


class Ticker(StrEnum):
    """Supported Deribit index identifiers."""

    BTC = "btc_usd"
    ETH = "eth_usd"


@dataclass(frozen=True)
class Observation:
    """One index sample attributed to its UTC polling minute."""

    ticker: Ticker
    price: Decimal
    timestamp: int
