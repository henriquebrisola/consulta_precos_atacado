"""Formatação legível (texto) e estruturada (JSON) dos resultados."""

from __future__ import annotations

import json
from typing import Iterable, Optional

from .models import CollectorResult, Offer
from .units import format_quantity

_STATUS_ICONS = {
    "ok": "OK",
    "blocked": "BLOQUEADO",
    "auth_required": "REQUER TOKEN",
    "not_configured": "NÃO CONFIGURADO",
    "error": "ERRO",
}

_UNIT_LABELS = {
    "L": "litro (R$/L)",
    "kg": "quilo (R$/kg)",
    "un": "unidade (R$/un)",
}


def _brl(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def format_report(
    query: str,
    top_offers: list[Offer],
    target_unit: Optional[str],
    results: Iterable[CollectorResult],
) -> str:
    lines: list[str] = []
    lines.append("=" * 78)
    lines.append(f"Consulta de preços (atacado e varejo): {query}")
    if target_unit:
        lines.append(f"Critério de comparação: menor preço por {_UNIT_LABELS.get(target_unit, target_unit)}")
    lines.append("=" * 78)
    lines.append("")

    if not top_offers:
        lines.append("Nenhuma oferta relevante encontrada com preço e unidade válidos.")
    else:
        lines.append(f"TOP {len(top_offers)} MELHORES OFERTAS")
        lines.append("-" * 78)
        for idx, offer in enumerate(top_offers, start=1):
            unit = offer.unit_info
            unit_str = offer.unit_info.base_unit if unit else "un"
            qty_str = format_quantity(unit.total_quantity, unit.base_unit) if unit else "1 un"
            unit_price_str = _brl(offer.unit_price) if offer.unit_price is not None else "n/d"
            source_label = (
                offer.store
                if offer.store.lower() == offer.source.lower()
                else f"{offer.store} (via {offer.source})"
            )

            price_parts = [
                f"Preço/unidade: {unit_price_str}/{unit_str}",
                f"Total: {_brl(offer.total_price)}",
                f"Qtd. total: {qty_str}",
                f"Loja: {source_label}",
            ]
            if offer.url:
                price_parts.append(f"Link: {offer.url}")

            lines.append(f"{idx}. {offer.title}")
            lines.append("   " + "  |  ".join(price_parts))
            lines.append(f"   Condição      : {offer.condition}")
            if offer.notes:
                lines.append(f"   Observações   : {offer.notes}")
            lines.append("")

    lines.append("Status das fontes consultadas:")
    lines.append("-" * 78)
    for res in results:
        status_label = _STATUS_ICONS.get(res.status, res.status.upper())
        msg = f" — {res.message}" if res.message else ""
        lines.append(f"- [{status_label}] {res.source}{msg}")
    lines.append("")
    return "\n".join(lines)


def format_json(
    query: str,
    top_offers: list[Offer],
    target_unit: Optional[str],
    results: Iterable[CollectorResult],
) -> str:
    payload = {
        "query": query,
        "target_unit": target_unit,
        "top_offers": [
            {
                "rank": idx,
                "title": o.title,
                "source": o.source,
                "store": o.store,
                "condition": o.condition,
                "min_quantity": o.min_quantity,
                "total_price": o.total_price,
                "unit_price": o.unit_price,
                "base_unit": o.unit_info.base_unit if o.unit_info else None,
                "total_quantity": o.unit_info.total_quantity if o.unit_info else None,
                "url": o.url,
                "notes": o.notes,
                "availability": o.availability,
                "barcode": o.barcode,
            }
            for idx, o in enumerate(top_offers, start=1)
        ],
        "sources": [
            {
                "source": r.source,
                "status": r.status,
                "count": len(r.offers),
                "message": r.message,
            }
            for r in results
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)
