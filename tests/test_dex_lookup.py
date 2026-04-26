#!/usr/bin/env python3
"""Unit + regression тести для scripts/dex_lookup.py.

Запуск:
    python3 -m unittest discover -s tests -p 'test_dex_lookup.py' -v

Тести працюють повністю офлайн — читають HTML з tests/fixtures/*.html
і прогонять через parse_html (без мережевих викликів).
"""

from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
import unittest
from pathlib import Path

# Додаємо кореневу директорію проєкту до sys.path, щоб імпортувати scripts.dex_lookup
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.dex_lookup import (  # noqa: E402
    ARTICLE_BY_GENDER,
    PLURAL_NUM_BY_GENDER,
    build_fronts,
    detect_pos,
    extract_stressed_tokens,
    parse_html,
    pick_plural_from_headword,
    Lookup,
)

FIXTURES = ROOT / "tests" / "fixtures"


def _slugify(s: str) -> str:
    """`a găti` → `a_gati`. Безпечне ім'я методу для unittest."""
    nf = unicodedata.normalize("NFKD", s)
    ascii_only = "".join(c for c in nf if not unicodedata.combining(c))
    ascii_only = ascii_only.replace("ș", "s").replace("ț", "t")
    return re.sub(r"[^A-Za-z0-9]+", "_", ascii_only).strip("_")


def load_fixture(name: str) -> str:
    path = FIXTURES / name
    return path.read_text(encoding="utf-8")


def load_expected() -> dict:
    return json.loads((FIXTURES / "expected.json").read_text(encoding="utf-8"))


class TestExtractStressedTokens(unittest.TestCase):
    """Перевіряє, що наголошені форми витягуються правильно."""

    def test_foarfeca_has_both_forms(self):
        html = load_fixture("foarfeca.html")
        tokens = extract_stressed_tokens(html, "foar")
        self.assertIn("fo<u>a</u>rfecă", tokens)
        self.assertIn("fo<u>a</u>rfeci", tokens)

    def test_buzunar_has_both_forms(self):
        html = load_fixture("buzunar.html")
        tokens = extract_stressed_tokens(html, "buzu")
        self.assertIn("buzun<u>a</u>r", tokens)
        self.assertIn("buzun<u>a</u>re", tokens)

    def test_alerga_infinitive(self):
        html = load_fixture("alerga.html")
        tokens = extract_stressed_tokens(html, "aler")
        self.assertIn("alerg<u>a</u>", tokens)

    def test_empty_html_returns_empty_list(self):
        self.assertEqual(extract_stressed_tokens("", "foo"), [])

    def test_no_tonic_accent_returns_empty(self):
        html = "<html><body><b>foarfecă</b></body></html>"
        self.assertEqual(extract_stressed_tokens(html, "foar"), [])


class TestDetectPos(unittest.TestCase):
    def test_feminine_noun(self):
        html = load_fixture("foarfeca.html")
        self.assertEqual(detect_pos(html), ("substantiv", "f"))

    def test_neuter_noun(self):
        html = load_fixture("buzunar.html")
        self.assertEqual(detect_pos(html), ("substantiv", "n"))

    def test_verb(self):
        html = load_fixture("alerga.html")
        pos, gender = detect_pos(html)
        self.assertEqual(pos, "verb")
        self.assertIsNone(gender)

    def test_adjective(self):
        html = load_fixture("puternic.html")
        pos, gender = detect_pos(html)
        self.assertEqual(pos, "adjectiv")
        self.assertIsNone(gender)


class TestPickPluralFromHeadword(unittest.TestCase):
    def test_foarfeca(self):
        html = load_fixture("foarfeca.html")
        tokens = extract_stressed_tokens(html, "foar")
        plural = pick_plural_from_headword(html, "foarfecă", tokens)
        self.assertEqual(plural, "fo<u>a</u>rfeci")

    def test_buzunar(self):
        html = load_fixture("buzunar.html")
        tokens = extract_stressed_tokens(html, "buzu")
        plural = pick_plural_from_headword(html, "buzunar", tokens)
        self.assertEqual(plural, "buzun<u>a</u>re")

    def test_rochie_handles_intermediate_content(self):
        """rochie.html має структуру <b>ROCHIE,</b> <i>rochii,</i> —
        перевіряємо, що regex не ловить <button> замість <b>."""
        html = load_fixture("rochie.html")
        tokens = extract_stressed_tokens(html, "roch")
        plural = pick_plural_from_headword(html, "rochie", tokens)
        self.assertEqual(plural, "r<u>o</u>chii")

    def test_timp_extracts_plural(self):
        """timp.html — складний випадок, де DEX має <b>TIMP,</b> (<b>II, V</b>) <i>timpuri,</i>."""
        html = load_fixture("timp.html")
        tokens = extract_stressed_tokens(html, "timp")
        plural = pick_plural_from_headword(html, "timp", tokens)
        self.assertEqual(plural, "t<u>i</u>mpuri")

    def test_manichiura_rejects_single_letter_noise(self):
        """manichiură: у DEX є <i>f</i> (для 'feminin'); перевіряємо,
        що він НЕ вибирається як плюрал (fail: had "două f" раніше)."""
        html = load_fixture("manichiura.html")
        tokens = extract_stressed_tokens(html, "mani")
        plural = pick_plural_from_headword(html, "manichiură", tokens)
        self.assertEqual(plural, "manichi<u>u</u>ri")


class TestBuildFronts(unittest.TestCase):
    def _noun(self, gender, sg, pl):
        return Lookup(
            word="x", pos="substantiv", gender=gender,
            article=ARTICLE_BY_GENDER[gender],
            plural_numeral=PLURAL_NUM_BY_GENDER[gender],
            stressed_singular=sg, stressed_plural=pl,
            candidate_fronts=[], all_stressed_forms=[], url="",
        )

    def test_feminine_noun_with_plural(self):
        l = self._noun("f", "fo<u>a</u>rfecă", "fo<u>a</u>rfeci")
        self.assertEqual(
            build_fronts(l),
            ["o fo<u>a</u>rfecă (două fo<u>a</u>rfeci)"],
        )

    def test_masculine_noun_no_plural(self):
        l = self._noun("m", "om", None)
        self.assertEqual(build_fronts(l), ["un om"])

    def test_neuter_noun_with_plural(self):
        l = self._noun("n", "buzun<u>a</u>r", "buzun<u>a</u>re")
        self.assertEqual(
            build_fronts(l),
            ["un buzun<u>a</u>r (două buzun<u>a</u>re)"],
        )

    def test_verb_prepends_a(self):
        l = Lookup(
            word="x", pos="verb", gender=None, article=None,
            plural_numeral=None,
            stressed_singular="alerg<u>a</u>",
            stressed_plural=None,
            candidate_fronts=[], all_stressed_forms=[], url="",
        )
        self.assertEqual(build_fronts(l), ["a alerg<u>a</u>"])

    def test_adjective_single_form(self):
        l = Lookup(
            word="x", pos="adjectiv", gender=None, article=None,
            plural_numeral=None,
            stressed_singular="put<u>e</u>rnic",
            stressed_plural=None,
            candidate_fronts=[], all_stressed_forms=[], url="",
        )
        self.assertEqual(build_fronts(l), ["put<u>e</u>rnic"])


class TestParseHtmlFull(unittest.TestCase):
    """Регресія — для кожного слова в expected.json звіряємо всі поля."""

    @classmethod
    def setUpClass(cls):
        cls.expected = load_expected()

    def _check(self, word: str, spec: dict):
        html = load_fixture(spec["fixture"])
        result = parse_html(html, word)
        if "expect_error_contains" in spec:
            self.assertIsNotNone(result.error, f"{word}: очікувався error")
            self.assertIn(spec["expect_error_contains"], result.error or "")
            return
        self.assertEqual(result.pos, spec["pos"], f"{word}: pos")
        self.assertEqual(result.gender, spec["gender"], f"{word}: gender")
        self.assertEqual(result.article, spec["article"], f"{word}: article")
        self.assertEqual(
            result.stressed_singular, spec["stressed_singular"],
            f"{word}: stressed_singular",
        )
        self.assertEqual(
            result.stressed_plural, spec["stressed_plural"],
            f"{word}: stressed_plural",
        )
        if spec["candidate_front_0"] is not None:
            self.assertTrue(
                result.candidate_fronts,
                f"{word}: candidate_fronts порожній",
            )
            self.assertEqual(
                result.candidate_fronts[0], spec["candidate_front_0"],
                f"{word}: candidate_front_0",
            )

    def _make_test(word: str):  # noqa: N805
        def _t(self):
            self._check(word, self.expected[word])
        _t.__name__ = f"test_{_slugify(word)}"
        return _t


# Динамічно додаємо по test_<word> методу для кожного слова в expected.json.
# Це дає кожному слову окреме ім'я в unittest output (легше діагностувати).
_expected_preload = json.loads(
    (FIXTURES / "expected.json").read_text(encoding="utf-8")
)
for _word, _spec in _expected_preload.items():
    if _word.startswith("_"):
        continue
    setattr(
        TestParseHtmlFull,
        f"test_{_slugify(_word)}",
        TestParseHtmlFull._make_test(_word),
    )


class TestEdgeCases(unittest.TestCase):
    def test_empty_html(self):
        result = parse_html("", "foo")
        self.assertIsNotNone(result.error)
        self.assertIn("empty", result.error)

    def test_too_short_html(self):
        result = parse_html("<html></html>", "foo")
        self.assertIsNotNone(result.error)

    def test_not_found_page(self):
        html = load_fixture("notfound.html")
        result = parse_html(html, "zzzxxxqqq")
        # DEX повертає валідну сторінку, але без <span class="tonic-accent">;
        # наш парсер встановлює error у цьому випадку.
        self.assertIsNotNone(result.error)
        self.assertEqual(result.pos, None)
        self.assertEqual(result.stressed_singular, None)

    def test_html_without_pos_abbrev(self):
        html = '<html><body>' + ('<p>x</p>' * 200) + '</body></html>'
        pos, gender = detect_pos(html)
        self.assertIsNone(pos)
        self.assertIsNone(gender)


if __name__ == "__main__":
    unittest.main(verbosity=2)
