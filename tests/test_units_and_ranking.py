"""Testes unitários de extração de unidades, relevância e ranking."""

import unittest

from consulta_precos.models import Offer
from consulta_precos.query import infer_target_unit, is_relevant_offer
from consulta_precos.ranking import rank_offers
from consulta_precos.units import extract_unit_info


class TestUnitExtraction(unittest.TestCase):
    def test_single_ml(self):
        info = extract_unit_info("Detergente Ypê Neutro 500ml")
        self.assertIsNotNone(info)
        self.assertEqual(info.base_unit, "L")
        self.assertAlmostEqual(info.total_quantity, 0.5)
        self.assertEqual(info.pack_count, 1)

    def test_single_liter_with_wholesale_multiplier(self):
        info = extract_unit_info("Detergente Ypê Maçã 500ml", min_quantity=6)
        self.assertIsNotNone(info)
        self.assertEqual(info.base_unit, "L")
        self.assertAlmostEqual(info.total_quantity, 3.0)
        self.assertEqual(info.pack_count, 6)

    def test_multi_pack_notation(self):
        info = extract_unit_info("Kit Detergente 12x500ml Neutro")
        self.assertIsNotNone(info)
        self.assertEqual(info.base_unit, "L")
        self.assertAlmostEqual(info.total_quantity, 6.0)
        self.assertEqual(info.pack_count, 12)

    def test_inverted_multi_pack_notation(self):
        info = extract_unit_info("Água Sanitária 1L x 6 unidades")
        self.assertIsNotNone(info)
        self.assertEqual(info.base_unit, "L")
        self.assertAlmostEqual(info.total_quantity, 6.0)

    def test_kit_plus_single_measure(self):
        info = extract_unit_info("Detergente Líquido 500ml Kit com 24 Frascos")
        self.assertIsNotNone(info)
        self.assertEqual(info.base_unit, "L")
        self.assertAlmostEqual(info.total_quantity, 12.0)

    def test_weight_conversion(self):
        info = extract_unit_info("Sabão em Pó 1,6kg")
        self.assertIsNotNone(info)
        self.assertEqual(info.base_unit, "kg")
        self.assertAlmostEqual(info.total_quantity, 1.6)

        info_g = extract_unit_info("Detergente Concentrado 416g")
        self.assertIsNotNone(info_g)
        self.assertEqual(info_g.base_unit, "kg")
        self.assertAlmostEqual(info_g.total_quantity, 0.416)

    def test_count_only(self):
        info = extract_unit_info("Papel Higiênico Folha Dupla 16 rolos")
        self.assertIsNotNone(info)
        self.assertEqual(info.base_unit, "un")
        self.assertAlmostEqual(info.total_quantity, 16.0)


class TestRelevanceAndRanking(unittest.TestCase):
    def test_filters_accessories(self):
        self.assertFalse(is_relevant_offer("Dispenser Porta Detergente 500ml", "detergente"))
        self.assertTrue(is_relevant_offer("Detergente Ypê Neutro 500ml", "detergente"))

    def test_ranks_by_price_per_liter_and_prefers_L_over_kg(self):
        offers = [
            Offer(
                source="A",
                store="Loja A",
                title="Detergente Neutro 500ml",
                total_price=2.99,
                url="https://a",
                condition="Varejo",
                min_quantity=1,
                unit_info=extract_unit_info("Detergente Neutro 500ml", 1),
            ),
            Offer(
                source="A",
                store="Loja A",
                title="Detergente Neutro 500ml",
                total_price=15.00,
                url="https://a",
                condition="Atacado 6x",
                min_quantity=6,
                unit_info=extract_unit_info("Detergente Neutro 500ml", 6),
            ),
            Offer(
                source="B",
                store="Loja B",
                title="Detergente Galão 5L",
                total_price=19.90,
                url="https://b",
                condition="Galão 5L",
                min_quantity=1,
                unit_info=extract_unit_info("Detergente Galão 5L", 1),
            ),
            Offer(
                source="C",
                store="Loja C",
                title="Detergente Concentrado 416g",
                total_price=8.99,
                url="https://c",
                unit_info=extract_unit_info("Detergente Concentrado 416g", 1),
            ),
            Offer(
                source="D",
                store="Loja D",
                title="Dispenser Porta Detergente 500ml",
                total_price=1.00,
                url="https://d",
                unit_info=extract_unit_info("Dispenser Porta Detergente 500ml", 1),
            ),
        ]

        top, target_unit = rank_offers(offers, query="detergente", top_n=5)
        self.assertEqual(target_unit, "L")
        self.assertEqual(len(top), 3)
        self.assertEqual(top[0].title, "Detergente Galão 5L")
        self.assertAlmostEqual(top[0].unit_price, 3.98, places=2)
        self.assertEqual(top[1].condition, "Atacado 6x")
        self.assertAlmostEqual(top[1].unit_price, 5.00, places=2)
        self.assertEqual(top[2].condition, "Varejo")

    def test_infer_target_unit_explicit(self):
        self.assertEqual(infer_target_unit([], "litro"), "L")
        self.assertEqual(infer_target_unit([], "quilo"), "kg")
        self.assertEqual(infer_target_unit([], "un"), "un")


if __name__ == "__main__":
    unittest.main()
