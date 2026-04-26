# Limba românǎ — Anki word-adder

Проєкт для додавання румунських слів у мою Anki-колоду `Limba românǎ`.

## Стек

- **Anki Desktop** (macOS, `/Applications/Anki.app`) з плагіном **AnkiConnect** на `http://127.0.0.1:8765`
- Anki-профіль: `User 1` (`~/Library/Application Support/Anki2/User 1/`)
- **Колода за замовчанням:** `Limba românǎ` (зверни увагу: `ǎ` — caron U+01CE, не breve `ă` U+0103) — ~1200+ нотаток. Усі картки додаються сюди; іншу колоду не використовуй без явного запиту. Перевизначається через env var `ANKI_DECK_NAME="My Deck"` (для іншого користувача з власною назвою — див. `README.md` → Setup).
- Модель нотатки: `Basic (and reversed card)` — дві картки в обидва боки (Front↔Back)
- Довідник наголосів і форм: **dexonline.ro** (обов'язково парсити звідти)

## Формат картки

**Front (румунська):** слово з HTML-тегом `<u>…</u>` на наголошеній голосній.

Приклади за частинами мови:

| Частина мови | Формат Front | Приклад |
|---|---|---|
| Іменник | `{un/o} {слово} ({doi/două} {множина})` | `o fo<u>a</u>rfecă (două fo<u>a</u>rfeci)` |
| Іменник з контекстом | те саме + ` de {контекст}` | `o fo<u>a</u>rfecă (două fo<u>a</u>rfeci) de manichiură` |
| Дієслово | `a {інфінітив}` | `a alerg<u>a</u>` |
| Прикметник | саме слово (опц. з варіантами роду) | `putern<u>i</u>c` |
| Прислівник / вигук | саме слово | `însor<u>i</u>t!` |

**Back (українська):** переклад. Опційні уточнення в новому рядку через `<br>(…)` або в дужках після: напр. `спека<br>(коли влітку у школярів)`.

### Правила наголосу

- Використовуй **`<u>літера</u>`** (новий стиль). Старі картки мають `<b>` — не відтворювати.
- Наголос ставиться на голосну згідно з dexonline (там наголос показаний підкресленням).
- Якщо слово односкладове або наголос очевидний (одна голосна) — можна без `<u>`.

## Робочий процес додавання

Виконується через скіл [romanian-anki](.claude/skills/romanian-anki/SKILL.md) — він описує повний пайплайн (dexonline → повторна перевірка → таблиця → підтвердження → бекап → AnkiConnect → історія → git). Тут — тільки про домен і безпеку.

## Безпека колекції

- `.apkg` файли (`Limba românǎ.apkg` у корені + `backups/*.apkg`) **в git не комітяться** — дивись [.gitignore](.gitignore).
- Перед **кожним** додаванням слів — обов'язковий бекап через `backup.sh`.
- Бекапи лежать у `backups/` із таймстемпом.
- Якщо щось зламалось — імпортуй бекап через Anki (File → Import).

## Структура

```
.
├── CLAUDE.md                           # цей файл
├── Limba românǎ.apkg                   # початковий експорт колоди
├── added-words.md                      # історія доданих слів
├── backups/                            # .apkg бекапи (ігноруються git)
├── scripts/
│   ├── backup.sh                       # бекап колоди
│   ├── add_notes.sh                    # додавання нотаток
│   ├── dex_lookup.py                   # парсер dexonline.ro
│   └── run_tests.sh                    # прогон тестів парсера (gate)
├── tests/
│   ├── fixtures/
│   │   ├── _words.txt                  # список тестових слів
│   │   ├── refresh.sh                  # скачати HTML з dexonline
│   │   ├── expected.json               # golden answers
│   │   └── *.html                      # HTML-фікстури
│   ├── test_dex_lookup.py              # офлайн unit + regression
│   └── test_live_dexonline.py          # live-тест (перевірка розмітки DEX)
└── .claude/
    └── skills/
        └── romanian-anki/
            └── SKILL.md                # інструкції для Claude
```

## Тестовий пайплайн парсера

`scripts/run_tests.sh` — обов'язковий gate перед кожним парсингом і перед `add_notes.sh` (деталі в SKILL.md §"Gate"). Якщо падає — не додавати слова, спершу фіксити парсер і додати тест на зламаний case.

## Команди для перевірки

```bash
# Перевірити, що AnkiConnect працює
curl -s -X POST http://127.0.0.1:8765 -d '{"action":"version","version":6}'

# Кількість нотаток у колоді
curl -s -X POST http://127.0.0.1:8765 \
  -d '{"action":"findNotes","version":6,"params":{"query":"deck:\"Limba românǎ\""}}' \
  | python3 -c 'import json,sys;print(len(json.load(sys.stdin)["result"]))'
```
