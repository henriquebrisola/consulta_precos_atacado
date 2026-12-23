"""Filtros de relevância e inferência de unidade de comparação."""

from __future__ import annotations

import unicodedata
from collections import Counter
from typing import Iterable, Optional

from .models import Offer

# Termos comuns de acessórios que poluem buscas por produtos consumíveis
_ACCESSORY_TERMS = (
    "dispenser",
    "dispensador",
    "porta detergente",
    "porta-detergente",
    "porta sabao",
    "porta-sabao",
    "suporte porta",
    "organizador de pia",
    "dosador",
    "kit pia",
    "escorredor",
    "tacho ",
    "lasanheira",
    "eco tupper",
    "tupperware",
    "lava e seca saladas",
    "lava & seca",
    "bucha e sabao",
    "rodinho",
)


def strip_accents(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).lower()


def is_relevant_offer(title: str, query: str, extra_excludes: Iterable[str] = ()) -> bool:
    """Verifica se o título corresponde ao produto buscado e não é acessório."""
    norm_title = strip_accents(title)
    norm_query = strip_accents(query)

    # Termos da busca (ignorando palavras curtas como "de", "da", "e")
    tokens = [t for t in norm_query.split() if len(t) >= 3]
    if tokens and not all(tok in norm_title for tok in tokens):
        return False

    # Exclui acessórios se o usuário não os pediu explicitamente
    for term in _ACCESSORY_TERMS:
        clean_term = strip_accents(term)
        if clean_term in norm_title and clean_term not in norm_query:
            return False

    for term in extra_excludes:
        clean_term = strip_accents(term.strip())
        if clean_term and clean_term in norm_title:
            return False

    return True


def infer_target_unit(offers: Iterable[Offer], requested_unit: Optional[str] = None) -> Optional[str]:
    """Escolhe a unidade base de comparação ("L", "kg" ou "un").

    Quando requested_unit é None ou "auto", prioriza unidades físicas (L ou kg)
    sobre contagem genérica ("un") se houver resultados relevantes.
    """
    if requested_unit and requested_unit.lower() != "auto":
        mapping = {
            "l": "L",
            "litro": "L",
            "litros": "L",
            "kg": "kg",
            "kilo": "kg",
            "quilo": "kg",
            "un": "un",
            "unidade": "un",
            "pc": "un",
            "peca": "un",
        }
        return mapping.get(strip_accents(requested_unit), requested_unit)

    counts = Counter(
        o.unit_info.base_unit
        for o in offers
        if o.unit_info is not None and o.unit_price is not None
    )
    if not counts:
        return None

    # Prioriza L ou kg quando existirem, pois são mais informativos que "un" genérico
    physical = {u: c for u, c in counts.items() if u in ("L", "kg")}
    if physical:
        return max(physical.items(), key=lambda kv: kv[1])[0]

    return counts.most_common(1)[0][0]
