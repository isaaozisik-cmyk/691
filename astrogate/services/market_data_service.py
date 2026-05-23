"""Market-data adapter layer.

New code should depend on this small interface instead of directly importing the
large v6.8 quant module. The implementation still reuses the proven v6.8 public
clients, so behavior remains compatible.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence

import pandas as pd

from astrogate.legacy import astrogate_quant_v6 as qv6


@dataclass
class MarketDataService:
    exchange: str = "okx"
    timeout: int = 15

    def client(self) -> Any:
        return qv6.make_public_client(exchange=self.exchange, timeout=self.timeout)

    def universe(self, max_pairs: int = 6000, quote_assets: Optional[Sequence[str]] = None) -> List[Dict[str, Any]]:
        client = self.client()
        tickers = client.fetch_tickers()
        pairs = client.fetch_currency_pairs() if hasattr(client, "fetch_currency_pairs") else []
        return qv6.build_universe(tickers, pairs, max_pairs=max_pairs, quote_assets=quote_assets, exchange=self.exchange)

    def candles(self, pair: str, interval: str = "1h", limit: int = 240) -> pd.DataFrame:
        client = self.client()
        if not hasattr(client, "fetch_candles"):
            return pd.DataFrame()
        return client.fetch_candles(pair, interval, limit)


def normalize_pair(pair: Any, exchange: str = "okx") -> str:
    return qv6.normalize_pair_symbol(pair, exchange=exchange)
