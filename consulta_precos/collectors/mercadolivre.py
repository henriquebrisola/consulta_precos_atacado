"""Coletor oficial para API do Mercado Livre (requer MELI_ACCESS_TOKEN)."""

from __future__ import annotations

import os
from typing import Optional
from urllib.parse import quote_plus

import requests

from ..models import CollectorResult, Offer
from ..units import extract_unit_info
from .base import BaseCollector, parse_brl_price


class MercadoLivreCollector(BaseCollector):
    name = "Mercado Livre"
    slug = "mercadolivre"
    API_URL = "https://api.mercadolibre.com/sites/MLB/search"

    def __init__(
        self,
        timeout: int = 15,
        session: Optional[requests.Session] = None,
        access_token: Optional[str] = None,
    ) -> None:
        super().__init__(timeout=timeout, session=session)
        self.access_token = (access_token or os.getenv("MELI_ACCESS_TOKEN") or "").strip()

    def search(self, query: str, limit: int = 40) -> CollectorResult:
        headers = {}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"

        url = f"{self.API_URL}?q={quote_plus(query)}&limit={min(limit, 50)}"
        try:
            resp = self.session.get(url, headers=headers, timeout=self.timeout)
            if resp.status_code in (401, 403):
                msg = (
                    "API do Mercado Livre exigiu autenticação (HTTP "
                    f"{resp.status_code}). Configure MELI_ACCESS_TOKEN no .env "
                    "usando um app oficial em developers.mercadolivre.com.br."
                )
                return CollectorResult(source=self.name, status="auth_required", message=msg)
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as exc:
            return CollectorResult(source=self.name, status="error", message=str(exc))

        offers: list[Offer] = []
        for item in data.get("results") or []:
            title = (item.get("title") or "").strip()
            price = parse_brl_price(item.get("price"))
            link = item.get("permalink") or ""
            if not title or price is None:
                continue

            seller_nick = ((item.get("seller") or {}).get("nickname") or "").strip()
            store = f"Mercado Livre ({seller_nick})" if seller_nick else "Mercado Livre"
            free_shipping = bool((item.get("shipping") or {}).get("free_shipping"))
            condition = "Unitário / anúncio"
            notes = "Frete grátis" if free_shipping else ""

            unit_info = extract_unit_info(title, min_quantity=1)
            offer = Offer(
                source=self.name,
                store=store,
                title=title,
                total_price=price,
                url=link,
                condition=condition,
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
