"""Interface base e helpers HTTP compartilhados pelos coletores."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from typing import Optional

import requests

from ..models import CollectorResult

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
}

_BRL_PRICE_RE = re.compile(r"R\$\s*([\d.]+,\d{2})")


def parse_brl_price(raw: str | float | int | None) -> Optional[float]:
    """Converte 'R$ 1.234,56' ou número em float."""
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        val = float(raw)
        return val if val > 0 else None
    text = str(raw).strip()
    m = _BRL_PRICE_RE.search(text)
    if m:
        num = m.group(1).replace(".", "").replace(",", ".")
        return float(num)
    cleaned = re.sub(r"[^\d.,]", "", text)
    if not cleaned:
        return None
    if "," in cleaned and "." in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")
    try:
        val = float(cleaned)
        return val if val > 0 else None
    except ValueError:
        return None


class BaseCollector(ABC):
    """Classe base para coletores de preços em marketplaces e agregadores."""

    name: str
    slug: str

    def __init__(self, timeout: int = 15, session: Optional[requests.Session] = None) -> None:
        self.timeout = timeout
        self.session = session or requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)

    @abstractmethod
    def search(self, query: str, limit: int = 40) -> CollectorResult:
        """Executa a busca e retorna um CollectorResult com ofertas encontradas."""
