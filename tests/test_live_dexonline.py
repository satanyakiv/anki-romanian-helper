#!/usr/bin/env python3
"""Live-тест: перевіряє, що dexonline.ro не змінив розмітку.

Запускається тільки явно:
    python3 -m unittest tests.test_live_dexonline -v
    або через: ./scripts/run_tests.sh --live

Якщо падає — DEX, ймовірно, змінив клас/структуру; треба:
  1. curl сторінки: ./tests/fixtures/refresh.sh <слово>
  2. Відкрити `*.html`, порівняти з припущеннями парсера.
  3. Оновити scripts/dex_lookup.py, освіжити unit-тести.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.dex_lookup import lookup  # noqa: E402


class TestLiveDexonline(unittest.TestCase):
    """Канарки для моніторингу, що DEX ще сумісний з парсером."""

    def test_foarfeca_live(self):
        l = lookup("foarfecă")
        self.assertIsNone(l.error, f"live foarfecă: {l.error}")
        self.assertEqual(l.pos, "substantiv")
        self.assertEqual(l.gender, "f")
        self.assertEqual(l.stressed_singular, "fo<u>a</u>rfecă")
        self.assertEqual(l.stressed_plural, "fo<u>a</u>rfeci")
        self.assertEqual(
            l.candidate_fronts[0],
            "o fo<u>a</u>rfecă (două fo<u>a</u>rfeci)",
        )

    def test_alerga_live(self):
        l = lookup("alerga")
        self.assertIsNone(l.error, f"live alerga: {l.error}")
        self.assertEqual(l.pos, "verb")
        self.assertEqual(l.stressed_singular, "alerg<u>a</u>")
        self.assertEqual(l.candidate_fronts[0], "a alerg<u>a</u>")

    def test_timp_live_plural_extraction(self):
        """timp — складний кейс з <b>WORD</b> (<b>II, V</b>) <i>plural</i>;
        перевіряємо, що plural усе одно знаходиться."""
        l = lookup("timp")
        self.assertIsNone(l.error, f"live timp: {l.error}")
        self.assertEqual(l.pos, "substantiv")
        self.assertEqual(l.gender, "n")
        self.assertEqual(l.stressed_plural, "t<u>i</u>mpuri")


if __name__ == "__main__":
    unittest.main(verbosity=2)
