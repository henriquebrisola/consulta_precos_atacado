"""Coletor do Tenda Atacado via API pública de catálogo (inclui faixas de atacado)."""

from __future__ import annotations

from urllib.parse import quote_plus

import requests

from ..models import CollectorResult, Offer
from ..units import extract_unit_info
from .base import BaseCollector, parse_brl_price


class TendaAtacadoCollector(BaseCollector):
    name = "Tenda Atacado"
    slug = "tenda"
    BASE_URL = "https://api.tendaatacado.com.br/api/public/store/search"

    def search(self, query: str, limit: int = 40) -> CollectorResult:
        offers: list[Offer] = []
        max_pages = max(1, (limit + 19) // 20)

        try:
            for page in range(1, max_pages + 1):
                url = f"{self.BASE_URL}?query={quote_plus(query)}&page={page}"
                resp = self.session.get(url, timeout=self.timeout)
                if resp.status_code in (401, 403):
                    return CollectorResult(
                        source=self.name,
                        status="blocked",
                        message=f"HTTP {resp.status_code} ao consultar API do Tenda Atacado.",
                    )
                resp.raise_for_status()
                payload = resp.json()
                products = payload.get("products") or []
                if not products:
                    break

                for product in products:
                    title = (product.get("name") or "").strip()
                    link = product.get("url") or ""
                    availability = product.get("availability")
                    if availability and availability != "in_stock":
                        continue

                    retail_price = parse_brl_price(product.get("price"))
                    barcode = str(product.get("barcode") or "") or None
                    if not title or retail_price is None:
                        continue

                    # Oferta de varejo (1 unidade do anúncio)
                    unit_info = extract_unit_info(title, min_quantity=1)
                    retail_offer = Offer(
                        source=self.name,
                        store=self.name,
                        title=title,
                        total_price=retail_price,
                        url=link,
                        condition="Varejo (1x anúncio)",
                        min_quantity=1,
                        unit_info=unit_info,
                        raw_unit_price=retail_price,
                        availability="Em estoque",
                        barcode=barcode,
                    )
                    retail_offer.compute_unit_price()
                    offers.append(retail_offer)

                    # Faixas de atacado (ex.: leve 6+, pague R$ 2,59/cada)
                    for tier in product.get("wholesalePrices") or []:
                        min_qty = int(tier.get("minQuantity") or 0)
                        tier_unit_price = parse_brl_price(tier.get("price"))
                        if min_qty <= 1 or tier_unit_price is None:
                            continue
                        total_tier_price = round(tier_unit_price * min_qty, 2)
                        tier_unit_info = extract_unit_info(title, min_quantity=min_qty)
                        tier_price_fmt = f"{tier_unit_price:.2f}".replace(".", ",")
                        tier_offer = Offer(
                            source=self.name,
                            store=self.name,
                            title=title,
                            total_price=total_tier_price,
                            url=link,
                            condition=f"Atacado (mín. {min_qty}x R$ {tier_price_fmt})",
                            min_quantity=min_qty,
                            unit_info=tier_unit_info,
                            raw_unit_price=tier_unit_price,
                            availability="Em estoque",
                            barcode=barcode,
                        )
                        tier_offer.compute_unit_price()
                        offers.append(tier_offer)

                total_pages = int(payload.get("total_pages") or 1)
                if page >= total_pages:
                    break
        except requests.RequestException as exc:
            return CollectorResult(source=self.name, status="error", message=str(exc))

        return CollectorResult(
            source=self.name,
            status="ok",
            offers=offers,
            message=f"{len(offers)} opções (varejo + atacado) coletadas.",
        )
