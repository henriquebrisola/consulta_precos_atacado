"""CLI para busca e comparação de preços por unidade de medida."""

from __future__ import annotations

import argparse
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Optional

from .collectors import ALL_COLLECTORS, build_collectors
from .formatter import format_json, format_report
from .models import CollectorResult
from .ranking import rank_offers


def _load_dotenv(path: Path) -> None:
    """Carregador simples de .env sem dependência externa."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="consulta_precos",
        description="Coleta e compara preços (varejo e atacado) encontrando o Top N por litro, quilo ou unidade.",
    )
    parser.add_argument("produto", nargs="+", help="Nome do produto a pesquisar (ex.: detergente)")
    parser.add_argument(
        "--top",
        type=int,
        default=5,
        help="Quantidade de melhores ofertas exibidas (padrão: 5).",
    )
    parser.add_argument(
        "--unit",
        choices=["auto", "L", "kg", "un"],
        default="auto",
        help="Unidade de comparação: auto (detecta automaticamente), L, kg ou un.",
    )
    parser.add_argument(
        "--sources",
        type=str,
        default="",
        help=(
            "Lista separada por vírgula das fontes a consultar. "
            f"Disponíveis: {', '.join(ALL_COLLECTORS.keys())}."
        ),
    )
    parser.add_argument(
        "--exclude",
        type=str,
        default="",
        help="Palavras extras separadas por vírgula para excluir dos títulos.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=40,
        help="Máximo aproximado de itens por fonte (padrão: 40).",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=15,
        help="Timeout HTTP por fonte em segundos (padrão: 15).",
    )
    parser.add_argument(
        "--no-filter",
        action="store_true",
        help="Desativa o filtro automático de relevância/acessórios.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Exibe o resultado em JSON.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    # Garante saída UTF-8 no terminal Windows
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    _load_dotenv(Path.cwd() / ".env")
    _load_dotenv(Path(__file__).resolve().parent.parent / ".env")

    args = parse_args(argv)
    query = " ".join(args.produto).strip()
    selected_sources = [s for s in args.sources.split(",") if s.strip()] if args.sources else None
    extra_excludes = [e for e in args.exclude.split(",") if e.strip()] if args.exclude else []

    try:
        collectors = build_collectors(selected_sources, timeout=args.timeout)
    except ValueError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2

    results: list[CollectorResult] = []
    with ThreadPoolExecutor(max_workers=max(1, len(collectors))) as pool:
        future_map = {
            pool.submit(collector.search, query, args.limit): collector.name
            for collector in collectors
        }
        for future in as_completed(future_map):
            name = future_map[future]
            try:
                results.append(future.result())
            except Exception as exc:  # pragma: no cover - proteção de execução
                results.append(CollectorResult(source=name, status="error", message=str(exc)))

    # Mantém ordem previsível pelo nome da fonte
    order = {c.name: i for i, c in enumerate(collectors)}
    results.sort(key=lambda r: order.get(r.source, 999))

    all_offers = [offer for res in results for offer in res.offers]
    top_offers, target_unit = rank_offers(
        all_offers,
        query=query,
        top_n=max(1, args.top),
        requested_unit=args.unit,
        extra_excludes=extra_excludes,
        filter_relevance=not args.no_filter,
    )

    if args.json:
        print(format_json(query, top_offers, target_unit, results))
    else:
        print(format_report(query, top_offers, target_unit, results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
