"""Coletor Amazon Brasil (reporta bloqueios anti-bot de forma transparente)."""

from __future__ import annotations

from urllib.parse import quote_plus, urljoin

import requests
from bs4 import BeautifulSoup

from ..models import CollectorResult, Offer
from ..units import extract_unit_info
from .base import BaseCollector, parse_brl_price


class AmazonCollector(BaseCollector):
    name = "Amazon BR"
    slug = "amazon"
    BASE_URL = "https://www.amazon.com.br"

    def search(self, query: str, limit: int = 30) -> CollectorResult:
        url = f"{self.BASE_URL}/s?k={quote_plus(query)}"
        try:
            resp = self.session.get(url, timeout=self.timeout)
            text_lower = resp.text.lower()
            if (
                resp.status_code in (403, 503)
                or "validatecaptcha" in text_lower
                or "bmak" in text_lower
                or 'http-equiv="refresh"' in text_lower
                and len(resp.text) < 5000
            ):
                return CollectorResult(
                    source=self.name,
                    status="blocked",
                    message=(
                        "Amazon BR retornou verificação anti-bot/bloqueio HTTP "
                        f"({resp.status_code}). Use Buscapé/Zoom ou SERPAPI_KEY para "
                        "coletar ofertas indexadas da Amazon."
                    ),
                )
            resp.raise_for_status()
        except requests.RequestException as exc:
            return CollectorResult(source=self.name, status="error", message=str(exc))

        soup = BeautifulSoup(resp.text, "html.parser")
        offers: list[Offer] = []
        for card in soup.select('div[data-component-type="s-search-result"]')[:limit]:
            title_el = card.select_one("h2 a span") or card.select_one("h2 span")
            link_el = card.select_one("h2 a[href]")
            price_el = card.select_one("span.a-price span.a-offscreen")
            title = title_el.get_text(" ", strip=True) if title_el else ""
            price = parse_brl_price(price_el.get_text(" ", strip=True) if price_el else None)
            if not title or price is None:
                continue
            href = urljoin(self.BASE_URL, link_el["href"]) if link_el else url
            unit_info = extract_unit_info(title, min_quantity=1)
            offer = Offer(
                source=self.name,
                store="Amazon",
                title=title,
                total_price=price,
                url=href,
                condition="Unitário / anúncio",
                min_quantity=1,
                unit_info=unit_info,
                raw_unit_price=price,
            )
            offer.compute_unit_price()
            offers.append(offer)

        return CollectorResult(
            source=self.name,
            status="ok",
            offers=offers,
            message=f"{len(offers)} anúncios coletados.",
        )
