#!/usr/bin/env bash
# Додає картки через AnkiConnect із JSON-файлу.
# Формат JSON — масив об'єктів {"front": "...", "back": "..."}.
# Використання: ./scripts/add_notes.sh <шлях_до_json>
#
# ВАЖЛИВО: скрипт не робить бекап — викликай ./scripts/backup.sh ДО цього.

set -euo pipefail

INPUT="${1:?Передай шлях до JSON-файлу зі словами}"
# Default — назва колоди в основного користувача (caron ǎ).
# Override через env var: `ANKI_DECK_NAME="My Deck" ./scripts/add_notes.sh ...`
DECK_NAME="${ANKI_DECK_NAME:-Limba românǎ}"
MODEL_NAME="${ANKI_MODEL_NAME:-Basic (and reversed card)}"
ANKI_URL="${ANKI_CONNECT_URL:-http://127.0.0.1:8765}"

if [[ ! -f "${INPUT}" ]]; then
  echo "ERROR: файл не знайдено: ${INPUT}" >&2
  exit 1
fi

python3 - "$INPUT" "$DECK_NAME" "$MODEL_NAME" "$ANKI_URL" <<'PY'
import json, sys, urllib.request

input_path, deck, model, url = sys.argv[1:5]
with open(input_path, encoding="utf-8") as fh:
    words = json.load(fh)

if not isinstance(words, list) or not words:
    print("ERROR: очікую непорожній JSON-масив", file=sys.stderr)
    sys.exit(1)

notes = []
for w in words:
    front = w["front"].strip()
    back = w["back"].strip()
    if not front or not back:
        print(f"ERROR: порожнє поле в {w!r}", file=sys.stderr)
        sys.exit(1)
    notes.append({
        "deckName": deck,
        "modelName": model,
        "fields": {"Front": front, "Back": back},
        "options": {"allowDuplicate": False},
        "tags": [],
    })

payload = {"action": "addNotes", "version": 6, "params": {"notes": notes}}
req = urllib.request.Request(
    url, data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(req, timeout=10) as r:
    resp = json.load(r)

if resp.get("error"):
    print(f"ERROR від AnkiConnect: {resp['error']}", file=sys.stderr)
    sys.exit(1)

ids = resp["result"]
ok = sum(1 for i in ids if i)
fail = sum(1 for i in ids if i is None)
print(f"Додано: {ok}/{len(ids)} (пропущено дублікатів або помилок: {fail})")
for w, i in zip(words, ids):
    status = i if i else "SKIP (дубль?)"
    print(f"  [{status}] {w['front']}  →  {w['back']}")
PY
