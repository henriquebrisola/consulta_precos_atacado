"""Agregador opcional via SerpAPI (Google Shopping Brasil — inclui ML, Shopee, Amazon)."""

from __future__ import annotations

import os
from typing import Optional

import requests

from ..models import CollectorResult, Offer
from ..units import extract_unit_info
from .base import BaseCollector, parse_brl_price


class SerpApiShoppingCollector(BaseCollector):
    name = "Google Shopping (SerpAPI)"
    slug = "serpapi"
    API_URL = "https://serpapi.com/search.json"

    def __init__(
        self,
        timeout: int = 15,
        session: Optional[requests.Session] = None,
        api_key: Optional[str] = None,
    ) -> None:
        super().__init__(timeout=timeout, session=session)
        self.api_key = (api_key or os.getenv("SERPAPI_KEY") or "").strip()

    def search(self, query: str, limit: int = 40) -> CollectorResult:
        if not self.api_key:
            return CollectorResult(
                source=self.name,
                status="not_configured",
                message="Opcional: defina SERPAPI_KEY no .env para incluir Google Shopping (Amazon, ML, Shopee, etc.).",
            )

        params = {
            "engine": "google_shopping",
            "q": query,
            "gl": "br",
            "hl": "pt-br",
            "num": min(limit, 100),
            "api_key": self.api_key,
        }
        try:
            resp = self.session.get(self.API_URL, params=params, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as exc:
            return CollectorResult(source=self.name, status="error", message=str(exc))

        offers: list[Offer] = []
        for item in data.get("shopping_results") or []:
            title = (item.get("title") or "").strip()
            price = parse_brl_price(item.get("extracted_price") or item.get("price"))
            if not title or price is None:
                continue
            store = (item.get("source") or "Google Shopping").strip()
            link = item.get("product_link") or item.get("link") or ""
            notes = (item.get("delivery") or "").strip()
            unit_info = extract_unit_info(title, min_quantity=1)
            offer = Offer(
                source=self.name,
                store=store,
                title=title,
                total_price=price,
                url=link,
                condition="Unitário / anúncio",
                min_quantity=1,
                unit_info=unit_info,
                raw_unit_price=price,
                notes=notes,
            )
            offer.compute_unit_price()
            offers.append(offer)

        return CollectorResult(
            source=self.name,
            status="ok",
            offers=offers,
            message=f"{len(offers)} anúncios coletados.",
        )
