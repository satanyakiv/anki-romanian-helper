# Limba românǎ — Anki word-adder

Проєкт для додавання румунських слів у мою Anki-колоду `Limba românǎ`.

## Стек

- **Anki Desktop** (macOS, `/Applications/Anki.app`) з плагіном **AnkiConnect** на `http://127.0.0.1:8765`
- Anki-профіль: `User 1` (`~/Library/Application Support/Anki2/User 1/`)
- Колода: `Limba românǎ` (~1200+ нотаток)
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

1. Користувач кидає слово/список (українською або румунською).
2. Claude для кожного слова:
   - Парсить `https://dexonline.ro/definitie/{слово}` → частина мови, рід, форми, наголос.
   - **Перед показом таблиці робить ПОВТОРНУ перевірку на dexonline** для кожного слова (окремий виклик) — верифікація форм і наголосів.
3. Claude показує таблицю:
   | # | Front (ром) | Back (укр) | Частина мови |
4. Користувач дає відмашку ("додавай" / "ок" / правки).
5. Claude:
   - Робить бекап: `./scripts/backup.sh "before-<опис>"`
   - Зберігає дані у тимчасовий JSON.
   - Викликає: `./scripts/add_notes.sh <json>`
   - Додає запис у [added-words.md](added-words.md) з датою та списком слів.
   - Комітить зміни в git (markdown, не .apkg).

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

Перед КОЖНИМ додаванням слів (і перед `add_notes.sh`) запускай:

```bash
./scripts/run_tests.sh            # офлайн (<1 сек)
./scripts/run_tests.sh --live     # + live DEX (~кілька сек)
```

Якщо падає — НЕ додавай слова, спершу полагодь парсер і допиши тест на case, що зламався.

## Команди для перевірки

```bash
# Перевірити, що AnkiConnect працює
curl -s -X POST http://127.0.0.1:8765 -d '{"action":"version","version":6}'

# Кількість нотаток у колоді
curl -s -X POST http://127.0.0.1:8765 \
  -d '{"action":"findNotes","version":6,"params":{"query":"deck:\"Limba românǎ\""}}' \
  | python3 -c 'import json,sys;print(len(json.load(sys.stdin)["result"]))'
```
