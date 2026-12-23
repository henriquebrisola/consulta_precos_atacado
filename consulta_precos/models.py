"""Modelos de dados compartilhados entre coletores, normalização e ranking."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class UnitInfo:
    """Quantidade normalizada extraída do título/descrição de um anúncio."""

    total_quantity: float
    base_unit: str  # "L", "kg" ou "un"
    display_unit: str  # "litro", "quilo" ou "unidade"
    pack_count: int = 1
    each_quantity: Optional[float] = None
    each_unit_label: Optional[str] = None
    raw_match: str = ""


@dataclass
class Offer:
    """Uma opção de compra (varejo, kit ou condição de atacado)."""

    source: str  # Ex.: "Tenda Atacado", "Buscapé", "Zoom", "Mercado Livre"
    store: str  # Loja vendedora final (ex.: "Amazon", "Tenda Atacado")
    title: str
    total_price: float
    url: str
    condition: str = "Unitário"
    min_quantity: int = 1
    unit_info: Optional[UnitInfo] = None
    unit_price: Optional[float] = None
    raw_unit_price: Optional[float] = None
    availability: Optional[str] = None
    barcode: Optional[str] = None
    notes: str = ""

    def compute_unit_price(self) -> Optional[float]:
        """Calcula e armazena o preço por unidade base (R$/L, R$/kg ou R$/un)."""
        if self.unit_info and self.unit_info.total_quantity > 0:
            self.unit_price = round(self.total_price / self.unit_info.total_quantity, 4)
        else:
            self.unit_price = None
        return self.unit_price


@dataclass
class CollectorResult:
    """Resultado de uma execução de coleta em uma fonte."""

    source: str
    status: str  # "ok", "blocked", "auth_required", "not_configured", "error"
    offers: list[Offer] = field(default_factory=list)
    message: str = ""
