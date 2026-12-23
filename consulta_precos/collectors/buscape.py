"""Coletor HTML para agregadores Mosaico (Buscapé e Zoom)."""

from __future__ import annotations

import re
from urllib.parse import quote_plus, urljoin

import requests
from bs4 import BeautifulSoup

from ..models import CollectorResult, Offer
from ..units import extract_unit_info
from .base import BaseCollector, parse_brl_price

_VIA_STORE_RE = re.compile(r"\bVia\s+([^|]+)", re.IGNORECASE)
_COMPARE_RE = re.compile(r"(Compare em \d+ lojas|\d+ loja[s]?)", re.IGNORECASE)


class _MosaicoAggregatorCollector(BaseCollector):
    base_url: str

    def search(self, query: str, limit: int = 40) -> CollectorResult:
        offers: list[Offer] = []
        url = f"{self.base_url}/search?q={quote_plus(query)}"
        try:
            resp = self.session.get(url, timeout=self.timeout)
            if resp.status_code in (401, 403, 429, 503):
                return CollectorResult(
                    source=self.name,
                    status="blocked",
                    message=f"HTTP {resp.status_code} ao acessar {self.name}.",
                )
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            cards = soup.select('[data-testid="product-card"]')
            for card in cards[:limit]:
                name_el = card.select_one('[data-testid="product-card::name"]')
                price_el = card.select_one('[data-testid="product-card::price"]')
                title = name_el.get_text(" ", strip=True) if name_el else ""
                price = parse_brl_price(price_el.get_text(" ", strip=True) if price_el else None)
                if not title or price is None:
                    continue

                card_text = card.get_text(" | ", strip=True)
                store = self.name
                m_via = _VIA_STORE_RE.search(card_text)
                if m_via:
                    store = m_via.group(1).strip()

                notes = ""
                m_cmp = _COMPARE_RE.search(card_text)
                if m_cmp:
                    notes = m_cmp.group(1)

                a = card.find("a", href=True)
                href = urljoin(self.base_url, a["href"]) if a else url

                unit_info = extract_unit_info(title, min_quantity=1)
                offer = Offer(
                    source=self.name,
                    store=store,
                    title=title,
                    total_price=price,
                    url=href,
                    condition="Unitário / anúncio",
                    min_quantity=1,
                    unit_info=unit_info,
                    raw_unit_price=price,
                    notes=notes,
                )
                offer.compute_unit_price()
                offers.append(offer)
        except requests.RequestException as exc:
            return CollectorResult(source=self.name, status="error", message=str(exc))

        return CollectorResult(
            source=self.name,
            status="ok",
            offers=offers,
            message=f"{len(offers)} anúncios coletados.",
        )


class BuscapeCollector(_MosaicoAggregatorCollector):
    name = "Buscapé"
    slug = "buscape"
    base_url = "https://www.buscape.com.br"


class ZoomCollector(_MosaicoAggregatorCollector):
    name = "Zoom"
    slug = "zoom"
    base_url = "https://www.zoom.com.br"
