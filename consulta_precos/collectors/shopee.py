"""Coletor Shopee Brasil (reporta bloqueios/login wall de forma transparente)."""

from __future__ import annotations

from urllib.parse import quote_plus

import requests

from ..models import CollectorResult, Offer
from ..units import extract_unit_info
from .base import BaseCollector


class ShopeeCollector(BaseCollector):
    name = "Shopee"
    slug = "shopee"
    API_URL = "https://shopee.com.br/api/v4/search/search_items"

    def search(self, query: str, limit: int = 30) -> CollectorResult:
        params = {
            "keyword": query,
            "limit": min(limit, 50),
            "newest": 0,
            "order": "relevancy",
            "page_type": "search",
            "scenario": "PAGE_GLOBAL_SEARCH",
            "version": 2,
        }
        try:
            resp = self.session.get(self.API_URL, params=params, timeout=self.timeout)
            if resp.status_code in (401, 403):
                return CollectorResult(
                    source=self.name,
                    status="blocked",
                    message=(
                        f"Shopee bloqueou consulta pública (HTTP {resp.status_code} / "
                        "exige sessão autenticada ou API oficial)."
                    ),
                )
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as exc:
            return CollectorResult(source=self.name, status="error", message=str(exc))

        if data.get("error"):
            return CollectorResult(
                source=self.name,
                status="blocked",
                message=f"Shopee retornou erro de acesso ({data.get('error')}).",
            )

        offers: list[Offer] = []
        for entry in data.get("items") or []:
            info = entry.get("item_basic") or entry
            title = (info.get("name") or "").strip()
            raw_price = info.get("price")
            if not title or not raw_price:
                continue
            price = float(raw_price) / 100000.0 if raw_price > 10000 else float(raw_price)
            shop_id = info.get("shopid")
            item_id = info.get("itemid")
            link = (
                f"https://shopee.com.br/product/{shop_id}/{item_id}"
                if shop_id and item_id
                else f"https://shopee.com.br/search?keyword={quote_plus(query)}"
            )
            unit_info = extract_unit_info(title, min_quantity=1)
            offer = Offer(
                source=self.name,
                store="Shopee",
                title=title,
                total_price=round(price, 2),
                url=link,
                condition="Unitário / anúncio",
                min_quantity=1,
                unit_info=unit_info,
                raw_unit_price=round(price, 2),
            )
            offer.compute_unit_price()
            offers.append(offer)

        return CollectorResult(
            source=self.name,
            status="ok",
            offers=offers,
            message=f"{len(offers)} anúncios coletados.",
        )
