#!/usr/bin/env bash
# Завантажує HTML-сторінки з dexonline.ro у tests/fixtures/<word>.html.
# Використання:
#   ./tests/fixtures/refresh.sh                       — оновити всі з _words.txt
#   ./tests/fixtures/refresh.sh foarfecă manichiură   — оновити лише вказані
#
# Список слів — tests/fixtures/_words.txt (по слову на рядок, # — коментар).

set -euo pipefail
cd "$(dirname "$0")"

WORDS_FILE="_words.txt"

# Нормалізує слово у назву файла: прибирає діакритики, знижує регістр.
# (щоб у fixtures лежали чисто-ASCII імена: foarfecă → foarfeca.html)
to_slug() {
  python3 -c "
import sys, unicodedata
s = sys.argv[1]
nf = unicodedata.normalize('NFD', s)
ascii_s = ''.join(c for c in nf if not unicodedata.combining(c))
ascii_s = ascii_s.replace('ș','s').replace('ț','t').replace('Ș','S').replace('Ț','T')
print(ascii_s.lower())
" "$1"
}

url_encode() {
  python3 -c "import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1]))" "$1"
}

fetch_word() {
  local word="$1"
  local slug; slug="$(to_slug "$word")"
  local enc; enc="$(url_encode "$word")"
  local out="${slug}.html"
  local url="https://dexonline.ro/definitie/${enc}"
  if curl -sfL -A "Mozilla/5.0 (romanian-anki-tests)" "$url" -o "$out"; then
    local size; size="$(wc -c < "$out" | tr -d ' ')"
    echo "  ✔ $word → $out (${size} B)"
  else
    echo "  ✗ $word → fetch failed (URL: $url)" >&2
    rm -f "$out"
    return 1
  fi
}

if [[ $# -gt 0 ]]; then
  echo "Fetching $# words from dexonline.ro…"
  for w in "$@"; do
    fetch_word "$w" || true
  done
else
  if [[ ! -f "$WORDS_FILE" ]]; then
    echo "ERROR: $WORDS_FILE не існує. Створіть або передайте слова як аргументи." >&2
    exit 1
  fi
  echo "Fetching words from $WORDS_FILE…"
  while IFS= read -r line; do
    # Пропустимо коментарі й порожні рядки
    case "$line" in
      ''|\#*) continue ;;
    esac
    word="$(printf '%s' "$line" | awk '{$1=$1; print}')"
    [[ -z "$word" ]] && continue
    fetch_word "$word" || true
  done < "$WORDS_FILE"
fi
echo "Готово."
