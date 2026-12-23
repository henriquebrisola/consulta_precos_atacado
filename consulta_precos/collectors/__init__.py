"""Registro de coletores disponíveis."""

from __future__ import annotations

from .amazon import AmazonCollector
from .base import BaseCollector
from .buscape import BuscapeCollector, ZoomCollector
from .mercadolivre import MercadoLivreCollector
from .serpapi import SerpApiShoppingCollector
from .shopee import ShopeeCollector
from .tenda import TendaAtacadoCollector

ALL_COLLECTORS: dict[str, type[BaseCollector]] = {
    "tenda": TendaAtacadoCollector,
    "buscape": BuscapeCollector,
    "zoom": ZoomCollector,
    "mercadolivre": MercadoLivreCollector,
    "amazon": AmazonCollector,
    "shopee": ShopeeCollector,
    "serpapi": SerpApiShoppingCollector,
}


def build_collectors(selected: list[str] | None = None, timeout: int = 15) -> list[BaseCollector]:
    if not selected:
        return [cls(timeout=timeout) for cls in ALL_COLLECTORS.values()]
    result: list[BaseCollector] = []
    for key in selected:
        slug = key.strip().lower()
        if slug not in ALL_COLLECTORS:
            valid = ", ".join(ALL_COLLECTORS.keys())
            raise ValueError(f"Fonte desconhecida '{key}'. Opções válidas: {valid}")
        result.append(ALL_COLLECTORS[slug](timeout=timeout))
    return result


__all__ = [
    "ALL_COLLECTORS",
    "AmazonCollector",
    "BaseCollector",
    "BuscapeCollector",
    "MercadoLivreCollector",
    "SerpApiShoppingCollector",
    "ShopeeCollector",
    "TendaAtacadoCollector",
    "ZoomCollector",
    "build_collectors",
]
