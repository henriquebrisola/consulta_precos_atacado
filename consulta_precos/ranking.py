"""Ranking e deduplicação das melhores ofertas por preço unitário."""

from __future__ import annotations

from typing import Iterable, Optional

from .models import Offer
from .query import infer_target_unit, is_relevant_offer, strip_accents


def _offer_key(offer: Offer) -> tuple[str, str, int, float]:
    return (
        strip_accents(offer.store),
        strip_accents(offer.title),
        offer.min_quantity,
        round(offer.total_price, 2),
    )


def rank_offers(
    offers: Iterable[Offer],
    query: str,
    top_n: int = 5,
    requested_unit: Optional[str] = "auto",
    extra_excludes: Iterable[str] = (),
    filter_relevance: bool = True,
) -> tuple[list[Offer], Optional[str]]:
    """Filtra, deduplica e ordena ofertas pelo menor preço por unidade.

    Retorna (top_offers, target_unit).
    """
    candidates: list[Offer] = []
    seen: set[tuple[str, str, int, float]] = set()

    for offer in offers:
        if offer.total_price <= 0:
            continue
        if filter_relevance and not is_relevant_offer(offer.title, query, extra_excludes):
            continue
        offer.compute_unit_price()
        if offer.unit_price is None or offer.unit_price <= 0:
            continue
        key = _offer_key(offer)
        if key in seen:
            continue
        seen.add(key)
        candidates.append(offer)

    target_unit = infer_target_unit(candidates, requested_unit)
    if target_unit is not None:
        unit_matched = [o for o in candidates if o.unit_info and o.unit_info.base_unit == target_unit]
        if unit_matched:
            candidates = unit_matched

    candidates.sort(key=lambda o: (o.unit_price if o.unit_price is not None else float("inf"), o.total_price))
    return candidates[:top_n], target_unit
