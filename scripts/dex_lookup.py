#!/usr/bin/env python3
"""
Парсить dexonline.ro і витягує:
- частину мови (substantiv / verb / adjectiv / adverb / ...)
- рід (для іменників: m / f / n)
- форми з правильним наголосом у стилі <u>літера</u>

Використання:
    python3 scripts/dex_lookup.py <слово> [<слово2> ...]

Вихід (stdout): JSON-масив з об'єктами.
Наголос у dexonline позначається тегом <span class="tonic-accent">X</span>.
"""

from __future__ import annotations

import json
import re
import sys
import urllib.parse
import urllib.request
from dataclasses import dataclass, asdict
from typing import Optional

DEX_URL = "https://dexonline.ro/definitie/{word}"
UA = "Mozilla/5.0 (compatible; romanian-anki/1.0)"

POS_MAP = {
    "s. f.": ("substantiv", "f"),
    "s.f.": ("substantiv", "f"),
    "s. m.": ("substantiv", "m"),
    "s.m.": ("substantiv", "m"),
    "s. n.": ("substantiv", "n"),
    "s.n.": ("substantiv", "n"),
    "vb.": ("verb", None),
    "v. tr.": ("verb", None),
    "v. intr.": ("verb", None),
    "adj.": ("adjectiv", None),
    "adv.": ("adverb", None),
    "interj.": ("interjecție", None),
    "num.": ("numeral", None),
    "pron.": ("pronume", None),
    "prep.": ("prepoziție", None),
    "conj.": ("conjuncție", None),
}

ARTICLE_BY_GENDER = {"m": "un", "f": "o", "n": "un"}
PLURAL_NUM_BY_GENDER = {"m": "doi", "f": "două", "n": "două"}


@dataclass
class Lookup:
    word: str
    pos: Optional[str]
    gender: Optional[str]
    article: Optional[str]
    plural_numeral: Optional[str]
    stressed_singular: Optional[str]
    stressed_plural: Optional[str]
    candidate_fronts: list[str]
    all_stressed_forms: list[str]
    url: str
    error: Optional[str] = None


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read().decode("utf-8", errors="replace")


ACCENT_MARK = "\u2020"  # U+2020 — тимчасовий маркер перед наголошеною літерою


def extract_stressed_tokens(html: str, root: str) -> list[str]:
    """Повертає унікальні токени виду 'fo<u>a</u>rfecă', що містять root.

    Алгоритм: span.tonic-accent → X з маркером, далі прибираємо всі теги,
    розбиваємо на слова, конвертуємо маркер назад у <u>…</u>.
    """
    # 1. Замінити тег наголосу на маркер перед літерою
    marked = re.sub(
        r'<span class="tonic-accent">([^<]+)</span>',
        lambda m: ACCENT_MARK + m.group(1),
        html,
    )
    # 2. Прибрати всі інші HTML-теги
    marked = re.sub(r'<[^>]+>', ' ', marked)
    # 3. Декодувати основні HTML entity
    marked = (marked.replace('&nbsp;', ' ')
                    .replace('&mdash;', '—')
                    .replace('&amp;', '&')
                    .replace('&lt;', '<')
                    .replace('&gt;', '>'))

    # 4. Токенізувати. Слово — послідовність літер із можливими маркерами.
    token_re = re.compile(
        rf'[A-Za-zăîâșțĂÎÂȘȚ{ACCENT_MARK}]+'
    )
    seen: list[str] = []
    seen_set: set[str] = set()
    for m in token_re.finditer(marked):
        tok = m.group(0)
        if ACCENT_MARK not in tok:
            continue
        plain = tok.replace(ACCENT_MARK, '').lower()
        if root not in plain:
            continue
        # Нижній регістр, потім конвертація маркера в <u>X</u>
        lowered = tok.lower()

        def to_u(match: re.Match) -> str:
            return f'<u>{match.group(1)}</u>'

        norm = re.sub(rf'{ACCENT_MARK}([a-zăîâșț])', to_u, lowered)
        if norm not in seen_set:
            seen.append(norm)
            seen_set.add(norm)
    return seen


def detect_pos(html: str) -> tuple[Optional[str], Optional[str]]:
    """Визначає частину мови і рід за abbrev-тегами."""
    for m in re.finditer(
        r'<abbr[^>]*data-bs-content="([^"]+)"[^>]*>([^<]+)</abbr>',
        html,
    ):
        abbr = m.group(2).strip()
        if abbr in POS_MAP:
            return POS_MAP[abbr]
    # Fallback: шукаємо прямий текст "substantiv feminin" тощо
    for k, v in POS_MAP.items():
        if re.search(rf'\b{re.escape(k)}\b', html):
            return v
    return None, None


def pick_plural_from_headword(html: str, word: str, tokens: list[str]) -> Optional[str]:
    """DEX має заголовки виду <b>WORD,</b> <i>PLURAL,</i> — дістаємо PLURAL."""
    # Підготуємо текст з маркерами наголосу
    marked = re.sub(
        r'<span class="tonic-accent">([^<]+)</span>',
        lambda m: ACCENT_MARK + m.group(1),
        html,
    )
    word_low = word.lower()
    # Шукаємо <b>HEADWORD</b> (possibly with intermediate tags/text)
    # <i>PLURAL</i>. Обмежуємо <b> саме тегом <b>, не <button>.
    # Між </b> і <i> може бути дрібний shtuff (section markers), до ~40 симв.
    pattern = re.compile(
        r'<b(?=[\s>])[^>]*>(.+?)</b>'           # headword
        r'(?:[^<]{0,40}(?:<(?!i[\s>])[^>]+>[^<]{0,40}){0,2})?'  # optional stuff, no outer <i>
        r'\s*<i(?=[\s>])[^>]*>(.+?)</i>',       # plural
        re.S,
    )

    def strip_tags(s: str) -> str:
        return re.sub(r'<[^>]+>', '', s).strip().rstrip(',.').strip()

    # Валідний токен-слово: суто літери (+ опц. діакритики), ≥3 симв.
    word_only = re.compile(r'^[a-zăîâșț]{3,}$')

    for m in pattern.finditer(marked):
        headword = strip_tags(m.group(1))
        plural = strip_tags(m.group(2))
        # Цифри в кінці — залишки <sup>1</sup> (омонімні індекси): ігноруємо.
        head_plain = re.sub(r'\d+\s*$', '',
                            headword.replace(ACCENT_MARK, '')).strip().lower()
        plural_plain = re.sub(r'\d+\s*$', '',
                              plural.replace(ACCENT_MARK, '')).strip().lower()
        # Відсікаємо шум: headword і plural мають бути суцільними словами.
        if not word_only.match(head_plain):
            continue
        if not word_only.match(plural_plain):
            continue
        # Множина має починатися з тієї ж літери, що й однина, —
        # це відсікає випадкові збіги типу "sau"/"manucure" після buzunar/manichiură.
        if plural_plain[0] != word_low[0]:
            continue
        if head_plain == word_low and plural_plain:
            for tok in tokens:
                if re.sub(r'<[^>]+>', '', tok) == plural_plain:
                    return tok
            # Якщо не знайшли з наголосом — поверни plain як є.
            return plural_plain
    return None


def pick_forms(html: str, tokens: list[str], word: str) -> tuple[Optional[str], Optional[str]]:
    """Однина = точне співпадіння з word (з наголосом); множина — з заголовка DEX."""
    word_low = word.lower()
    singular = None
    for tok in tokens:
        if re.sub(r'<[^>]+>', '', tok) == word_low:
            singular = tok
            break
    if singular is None and tokens:
        singular = tokens[0]

    plural = pick_plural_from_headword(html, word, tokens)
    return singular, plural


def build_fronts(l: Lookup) -> list[str]:
    fronts = []
    if l.pos == "substantiv" and l.article and l.stressed_singular:
        if l.stressed_plural:
            fronts.append(
                f"{l.article} {l.stressed_singular} ({l.plural_numeral} {l.stressed_plural})"
            )
        else:
            fronts.append(f"{l.article} {l.stressed_singular}")
    elif l.pos == "verb" and l.stressed_singular:
        # Інфінітив: зазвичай перша форма в tokens — це інфінітив з "a"
        form = l.stressed_singular
        if not form.startswith("a "):
            fronts.append(f"a {form}")
        else:
            fronts.append(form)
    elif l.stressed_singular:
        fronts.append(l.stressed_singular)
    return fronts


NOT_FOUND_MARKERS = (
    "Nu există definiții pentru",
    "Pagina nu a fost găsită",
    "cuvântul nu a fost găsit",
)


def _empty_lookup(word: str, url: str, error: Optional[str]) -> Lookup:
    return Lookup(
        word=word, pos=None, gender=None, article=None,
        plural_numeral=None, stressed_singular=None,
        stressed_plural=None, candidate_fronts=[],
        all_stressed_forms=[], url=url, error=error,
    )


def parse_html(html: str, word: str, url: str = "") -> Lookup:
    """Чистий парсинг — без мережі, придатний для тестів."""
    if not html or len(html) < 100:
        return _empty_lookup(word, url, "empty or too-short HTML")
    for marker in NOT_FOUND_MARKERS:
        if marker in html:
            return _empty_lookup(word, url, f"not found: {marker!r}")

    pos, gender = detect_pos(html)
    # Інфінітивна частка "a " не входить у форми DEX і ламає root-матчинг:
    # для "a găti" root був би "agăt" і збігався з "agăta" (вішати) замість "găti".
    word_lookup = word[2:] if word.lower().startswith("a ") else word
    # Корінь для пошуку форм — перші ~4 літери без діакритик у нижньому
    root = re.sub(r'[^a-zăâîșț]', '', word_lookup.lower())[:4]
    tokens = extract_stressed_tokens(html, root)
    singular, plural = pick_forms(html, tokens, word_lookup)
    # Для дієслів / прислівників / і т.п. множина з головки — це не "plural noun",
    # а форми інфлексії. У front-шаблон воно не входить.
    if pos in {"verb", "adverb", "interjecție", "prepoziție", "conjuncție", "pronume"}:
        plural = None

    l = Lookup(
        word=word,
        pos=pos,
        gender=gender,
        article=ARTICLE_BY_GENDER.get(gender) if gender else None,
        plural_numeral=PLURAL_NUM_BY_GENDER.get(gender) if gender else None,
        stressed_singular=singular,
        stressed_plural=plural,
        candidate_fronts=[],
        all_stressed_forms=tokens[:20],
        url=url,
    )
    l.candidate_fronts = build_fronts(l)

    # Не знайдено: DEX відповідає на всі URL, але без статей у ньому немає
    # жодного <span class="tonic-accent">. Використовуємо це як маркер "not found".
    if not tokens and pos is None:
        l.error = "no results on dexonline (no tonic-accent spans found)"
    return l


def lookup(word: str) -> Lookup:
    url = DEX_URL.format(word=urllib.parse.quote(word))
    try:
        html = fetch(url)
    except Exception as e:  # noqa: BLE001
        return _empty_lookup(word, url, str(e))
    return parse_html(html, word, url=url)


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: dex_lookup.py <word> [<word>...]", file=sys.stderr)
        return 2
    out = [asdict(lookup(w)) for w in sys.argv[1:]]
    json.dump(out, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
