"""Extração e normalização de unidades de medida (volume, peso e peças/unidades)."""

from __future__ import annotations

import re
from typing import Optional

from .models import UnitInfo

# Mapeamento de unidades para (unidade_base, nome_exibicao, fator_para_base)
_VOLUME_UNITS = {
    "ml": ("L", "litro", 0.001),
    "mililitro": ("L", "litro", 0.001),
    "mililitros": ("L", "litro", 0.001),
    "l": ("L", "litro", 1.0),
    "lt": ("L", "litro", 1.0),
    "lts": ("L", "litro", 1.0),
    "litro": ("L", "litro", 1.0),
    "litros": ("L", "litro", 1.0),
}

_WEIGHT_UNITS = {
    "mg": ("kg", "quilo", 0.000001),
    "g": ("kg", "quilo", 0.001),
    "gr": ("kg", "quilo", 0.001),
    "grs": ("kg", "quilo", 0.001),
    "grama": ("kg", "quilo", 0.001),
    "gramas": ("kg", "quilo", 0.001),
    "kg": ("kg", "quilo", 1.0),
    "kgs": ("kg", "quilo", 1.0),
    "kilo": ("kg", "quilo", 1.0),
    "kilos": ("kg", "quilo", 1.0),
    "quilo": ("kg", "quilo", 1.0),
    "quilos": ("kg", "quilo", 1.0),
}

_MEASURE_MAP = {**_VOLUME_UNITS, **_WEIGHT_UNITS}
_MEASURE_PATTERN = r"(?:ml|mililitros?|lts?|litros?|lt|mg|grs?|gramas?|g|kgs?|kilos?|quilos?|l)"

# Padrão "leve 12 pague 10" -> quantidade levada é 12
_LEVE_PAGUE_RE = re.compile(r"\bleve\s+(\d{1,4})\s+pague\s+\d{1,4}\b", re.IGNORECASE)

# Padrão composto "6x500ml", "12 x 1,5 L", "24x 500ml"
_MULTI_MEASURE_RE = re.compile(
    rf"(?<!\w)(\d{{1,4}})\s*[x×]\s*(\d+(?:[.,]\d+)?)\s*({_MEASURE_PATTERN})(?!\w)",
    re.IGNORECASE,
)

# Padrão invertido "500ml x 6", "1L x 12"
_MEASURE_MULTI_RE = re.compile(
    rf"(?<!\w)(\d+(?:[.,]\d+)?)\s*({_MEASURE_PATTERN})\s*[x×]\s*(\d{{1,4}})(?!\w)",
    re.IGNORECASE,
)

# Padrão de quantidade + medida isolada: "500ml", "5 L", "1,5kg"
_SINGLE_MEASURE_RE = re.compile(
    rf"(?<!\w)(\d+(?:[.,]\d+)?)\s*({_MEASURE_PATTERN})(?!\w)",
    re.IGNORECASE,
)

# Padrões de contagem de kit/pacote/caixa
_PACK_COUNT_PATTERNS = [
    re.compile(
        r"\b(?:kit|pack|caixa|cx|fardo|fd|pacote|pct|combo|lote|display|dp|estojo)\s*(?:com|c/|c|de)?\s*(\d{1,4})\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:c/|com)\s*(\d{1,4})\s*(?:un|unid|unidades?|frascos?|latas?|garrafas?|saches?|sachês?|potes?|caixas?|rolos?|pacotes?|peças?|pecas?|pçs?|pcs?|folhas?|cápsulas?|capsulas?|comprimidos?|tabletes?|unidades?)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(\d{1,4})\s*(?:un|unid|unidades?|frascos?|latas?|garrafas?|saches?|sachês?|potes?|rolos?|peças?|pecas?|pçs?|pcs?|folhas?|cápsulas?|capsulas?|comprimidos?|tabletes?)\b",
        re.IGNORECASE,
    ),
]


def _parse_number(raw: str) -> float:
    return float(raw.replace(",", "."))


def _format_each(value: float, unit: str) -> str:
    if value.is_integer():
        return f"{int(value)}{unit.lower()}"
    return f"{value:g}{unit.lower()}".replace(".", ",")


def _extract_pack_count(text: str) -> int:
    m_lp = _LEVE_PAGUE_RE.search(text)
    if m_lp:
        val = int(m_lp.group(1))
        if val > 1:
            return val

    for pattern in _PACK_COUNT_PATTERNS:
        m = pattern.search(text)
        if m:
            val = int(m.group(1))
            if 1 <= val <= 1000:
                return val
    return 1


def extract_unit_info(title: str, min_quantity: int = 1) -> Optional[UnitInfo]:
    """Extrai quantidade total e unidade base (L, kg ou un) do título do anúncio.

    Args:
        title: Título completo do anúncio.
        min_quantity: Quantidade mínima de compra (ex.: condição de atacado).
            Usada como multiplicador sobre o anúncio.
    """
    if not title:
        return None

    multiplier = max(1, int(min_quantity))
    normalized = title.strip()

    # 1) "6x500ml", "12 x 1L"
    m = _MULTI_MEASURE_RE.search(normalized)
    if m:
        pack = int(m.group(1))
        each_val = _parse_number(m.group(2))
        unit_key = m.group(3).lower()
        if unit_key in _MEASURE_MAP and pack > 0 and each_val > 0:
            base_unit, display_unit, factor = _MEASURE_MAP[unit_key]
            total = pack * each_val * factor * multiplier
            return UnitInfo(
                total_quantity=round(total, 6),
                base_unit=base_unit,
                display_unit=display_unit,
                pack_count=pack * multiplier,
                each_quantity=each_val,
                each_unit_label=_format_each(each_val, unit_key),
                raw_match=m.group(0),
            )

    # 2) "500ml x 6"
    m = _MEASURE_MULTI_RE.search(normalized)
    if m:
        each_val = _parse_number(m.group(1))
        unit_key = m.group(2).lower()
        pack = int(m.group(3))
        if unit_key in _MEASURE_MAP and pack > 0 and each_val > 0:
            base_unit, display_unit, factor = _MEASURE_MAP[unit_key]
            total = pack * each_val * factor * multiplier
            return UnitInfo(
                total_quantity=round(total, 6),
                base_unit=base_unit,
                display_unit=display_unit,
                pack_count=pack * multiplier,
                each_quantity=each_val,
                each_unit_label=_format_each(each_val, unit_key),
                raw_match=m.group(0),
            )

    # 3) Medida única ("500ml", "5L", "416g") + possível contagem de kit ("kit 12")
    m = _SINGLE_MEASURE_RE.search(normalized)
    if m:
        each_val = _parse_number(m.group(1))
        unit_key = m.group(2).lower()
        if unit_key in _MEASURE_MAP and each_val > 0:
            base_unit, display_unit, factor = _MEASURE_MAP[unit_key]
            pack = _extract_pack_count(normalized)
            total = pack * each_val * factor * multiplier
            return UnitInfo(
                total_quantity=round(total, 6),
                base_unit=base_unit,
                display_unit=display_unit,
                pack_count=pack * multiplier,
                each_quantity=each_val,
                each_unit_label=_format_each(each_val, unit_key),
                raw_match=m.group(0),
            )

    # 4) Fallback: apenas contagem de peças/unidades/rolos
    pack = _extract_pack_count(normalized)
    if pack > 1 or multiplier > 1:
        total = float(pack * multiplier)
        return UnitInfo(
            total_quantity=total,
            base_unit="un",
            display_unit="unidade",
            pack_count=pack * multiplier,
            each_quantity=1.0,
            each_unit_label="1un",
            raw_match=f"{pack}un",
        )

    # Se nada foi encontrado, trata como 1 unidade simples
    return UnitInfo(
        total_quantity=float(multiplier),
        base_unit="un",
        display_unit="unidade",
        pack_count=multiplier,
        each_quantity=1.0,
        each_unit_label="1un",
        raw_match="",
    )


def format_quantity(value: float, base_unit: str) -> str:
    """Formata uma quantidade em estilo brasileiro (vírgula decimal)."""
    if value.is_integer():
        num = f"{int(value)}"
    else:
        num = f"{value:.3f}".rstrip("0").rstrip(".").replace(".", ",")
    return f"{num} {base_unit}"
