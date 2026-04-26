#!/usr/bin/env bash
# Бекап колоди "Limba românǎ" через AnkiConnect ПЕРЕД додаванням слів.
# Використання: ./scripts/backup.sh [опційна_мітка]
# Приклад: ./scripts/backup.sh "before-batch-5-words"

set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
BACKUP_DIR="${PROJECT_DIR}/backups"
# Default — назва колоди в основного користувача (caron ǎ).
# Override через env var: `ANKI_DECK_NAME="My Deck" ./scripts/backup.sh`
DECK_NAME="${ANKI_DECK_NAME:-Limba românǎ}"
ANKI_URL="${ANKI_CONNECT_URL:-http://127.0.0.1:8765}"

TS="$(date +%Y-%m-%d_%H-%M-%S)"
LABEL="${1:-}"
SUFFIX="${LABEL:+_${LABEL}}"
OUT="${BACKUP_DIR}/${TS}${SUFFIX}.apkg"

mkdir -p "${BACKUP_DIR}"

# Перевірка AnkiConnect
if ! curl -sS -X POST "${ANKI_URL}" \
      -H 'Content-Type: application/json' \
      -d '{"action":"version","version":6}' \
      --max-time 3 >/dev/null; then
  echo "ERROR: AnkiConnect недоступний на ${ANKI_URL}. Чи запущений Anki?" >&2
  exit 1
fi

# exportPackage пише .apkg на диск — треба абсолютний шлях
PAYLOAD=$(cat <<JSON
{
  "action": "exportPackage",
  "version": 6,
  "params": {
    "deck": "${DECK_NAME}",
    "path": "${OUT}",
    "includeSched": true
  }
}
JSON
)

RESP=$(curl -sS -X POST "${ANKI_URL}" -H 'Content-Type: application/json' -d "${PAYLOAD}")
ERR=$(echo "${RESP}" | python3 -c 'import json,sys;print(json.load(sys.stdin).get("error") or "")')

if [[ -n "${ERR}" ]]; then
  echo "ERROR від AnkiConnect: ${ERR}" >&2
  exit 1
fi

if [[ ! -f "${OUT}" ]]; then
  echo "ERROR: бекап не створено — ${OUT} не існує" >&2
  exit 1
fi

SIZE=$(du -h "${OUT}" | cut -f1)
echo "OK: бекап створено → ${OUT} (${SIZE})"
