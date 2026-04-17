#!/usr/bin/env bash
# Прогонить тести парсера dex_lookup.py.
#
#   ./scripts/run_tests.sh            — тільки офлайн (швидко, ~<1 сек)
#   ./scripts/run_tests.sh --live     — офлайн + live-перевірка dexonline.ro
#
# Exit code ≠ 0 означає "парсер зламаний — НЕ додавай слова в колоду".

set -euo pipefail
cd "$(dirname "$0")/.."

MODE="${1:-offline}"

if [[ "$MODE" == "--live" ]]; then
  echo "=== Running all tests (offline + live) ==="
  python3 -m unittest discover -s tests -p 'test_*.py' -v
else
  echo "=== Running offline tests only ==="
  python3 -m unittest discover -s tests -p 'test_dex_lookup.py' -v
fi
