---
name: romanian-anki
description: Use whenever the user sends Romanian or Ukrainian words to add to the Anki deck "Limba românǎ". Triggers on any message that looks like a single word/phrase, a list of words, a screenshot with foreign text, or explicit requests like "додай", "внеси в колоду", "додай в anki". Handles full pipeline — dexonline lookup (via scripts/dex_lookup.py, NOT WebFetch), double-check, table preview, user approval, backup, AnkiConnect call, history logging, git commit.
---

# Romanian → Anki word-adder

## Коли активуватися

Активуйся автоматично, коли у розмові з'являється:
- Румунське або українське слово/фраза (одне або кілька) БЕЗ явного контексту іншої задачі
- Список слів (комами, по рядках, нумерований)
- Скріншот зі словом
- Явні команди: "додай", "внеси", "в колоду", "в anki", "нове слово"

НЕ активуйся, якщо користувач явно питає щось інше (інфраструктура, баги, редагування коду).

## Критичне правило: НЕ використовуй WebFetch для dexonline

WebFetch обробляє сторінку малою моделлю, яка губить `<span class="tonic-accent">` і може дати невірний наголос. **Завжди** використовуй `scripts/dex_lookup.py` — він парсить HTML напряму й точно витягає наголос, форми, частину мови, рід.

## Пайплайн — суворо по кроках

### 1. Зрозуміти вхід
- Визнач мову кожного слова (рум / укр).
- Якщо слово українською → спершу підбери румунський еквівалент (web-пошук або dexonline search).
- Якщо неоднозначно — спитай користувача, яке саме значення (напр. "замок" як building vs. lock).

### 1.5 GATE: прогін тестів парсера (обов'язково)

**Перед ПЕРШИМ викликом `dex_lookup.py` у сесії** запусти:

```bash
./scripts/run_tests.sh
```

Якщо exit code ≠ 0 — **зупинись**. Діагностика:

1. Прочитай який тест упав (`test_*` — назва в output).
2. Порівняй `tests/fixtures/*.html` з поточним DEX:
   ```bash
   ./tests/fixtures/refresh.sh <слово-з-фікстури>
   ```
3. Якщо DEX змінив розмітку → оновити `scripts/dex_lookup.py`, освіжити фікстури, **додати новий тест** на знайдений edge-case.
4. Перезапустити `run_tests.sh`, поки всі passed.
5. Тільки тоді продовжити додавання слова.

**Перед викликом `add_notes.sh`** запусти `run_tests.sh` ще раз — страховка, що нічого не дрейфувало між кроками.

### 2. Парсинг dexonline через скрипт

Працюй з кореня проєкту `/Users/taxistsamael/claude-projects/limba-româna`.

```bash
python3 scripts/dex_lookup.py <слово1> <слово2> ...
```

Вихід — JSON-масив з полями для кожного слова:
- `pos` — частина мови (`substantiv`, `verb`, `adjectiv`, …)
- `gender` — для іменників: `m`/`f`/`n`
- `article` — `un`/`o` (автоматично з роду)
- `plural_numeral` — `doi`/`două`
- `stressed_singular`, `stressed_plural` — форми з `<u>…</u>` наголосом
- `candidate_fronts` — готові кандидати Front
- `all_stressed_forms` — усі знайдені форми з наголосом (для ручного вибору)
- `url` — посилання для перевірки

### 3. ПОВТОРНА перевірка (критично!)

Викликай скрипт **двічі** з тими самими словами. Порівняй:
- `stressed_singular`
- `stressed_plural`
- `pos` / `gender`

Якщо другий виклик дає інше — щось нестабільно; повідом користувача і покажи обидва варіанти.

Якщо все збігається — переходимо далі.

```bash
python3 scripts/dex_lookup.py foarfecă > /tmp/dex1.json
python3 scripts/dex_lookup.py foarfecă > /tmp/dex2.json
diff /tmp/dex1.json /tmp/dex2.json  # має бути порожньо
```

### 4. Сформуй Front

Використовуй `candidate_fronts[0]` як базу. За потреби уточни контекст:

| Ситуація | Що робити |
|---|---|
| Іменник загального вжитку | Брати `candidate_fronts[0]` як є |
| Іменник у конкретному контексті | Додати ` de {контекст}` у кінці: `o fo<u>a</u>rfecă (două fo<u>a</u>rfeci) de manichiură` |
| Дієслово | `a {інфінітив}` — уже так в `candidate_fronts[0]` |
| Прикметник | Основна форма; можна додати варіанти роду якщо релевантно |
| `pos=null` або `candidate_fronts` порожній | Вибрати вручну з `all_stressed_forms`, повідомити користувача |

**Односкладові** слова або слова з однією голосною — без `<u>` (скрипт все одно не поверне таких).

### 5. Back (українською)

- Основний переклад.
- Додаткові значення через кому: `бігти, біжати`.
- Пояснення/контекст — `<br>(…)` або `(…)` в кінці: `спека<br>(коли влітку у школярів)`.

### 6. Показ таблиці (ПЕРЕД додаванням)

```markdown
| # | Front (ром) | Back (укр) | Частина мови | DEX |
|---|---|---|---|---|
| 1 | o fo<u>a</u>rfecă (două fo<u>a</u>rfeci) de manichiură | манікюрні ножиці | іменник, ж.р. | [посилання](https://dexonline.ro/definitie/foarfec%C4%83) |
```

Скажи: **"Дай відмашку — додаю."**

### 7. Чекай підтвердження

Користувач може:
- Підтвердити ("ок" / "додавай" / "так") → крок 8
- Виправити → перероби й покажи оновлену таблицю
- Скасувати → зупинись

**НІКОЛИ** не додавай без явного підтвердження.

### 8. Додавання в Anki

```bash
# 8a. Gate-перевірка ще раз + бекап
./scripts/run_tests.sh   # має бути OK; інакше — стоп
./scripts/backup.sh "before-<короткий-опис>"

# 8b. Зберегти JSON із картками
cat > /tmp/anki_batch.json <<'EOF'
[
  {"front": "o fo<u>a</u>rfecă (două fo<u>a</u>rfeci) de manichiură", "back": "манікюрні ножиці"}
]
EOF

# 8c. Додати
./scripts/add_notes.sh /tmp/anki_batch.json
```

Перевір вихід: `Додано: N/N`. Якщо `0/N` — перевір, чи не дубль.

### 9. Логування історії

Додай у [added-words.md](../../../added-words.md) новий розділ. Формат:

```markdown
## 2026-04-17 14:30

- `o fo<u>a</u>rfecă (două fo<u>a</u>rfeci) de manichiură` → манікюрні ножиці
```

Дата через `date +"%Y-%m-%d %H:%M"`. Групуй за датою, якщо той же день.

### 10. Git-коміт

```bash
cd "/Users/taxistsamael/claude-projects/limba-româna"
git add added-words.md
git commit -m "Add: <слово1>, <слово2>, …"
```

`.apkg` файли **не комітяться** (див. `.gitignore`).

## Типові пастки

- **Дубль**: AnkiConnect поверне `null` для існуючого слова. Повідом користувача, не падай.
- **Артикль при іменнику**: `un` для ч.р./с.р., `o` для ж.р. Скрипт робить це автоматично.
- **Числівник у мн.**: `doi` для ч.р., `două` для ж./с.р. Теж автоматично.
- **Наголос у множині теж показуй** (скрипт вже це робить): `o fo<u>a</u>rfecă (două fo<u>a</u>rfeci)`.
- **Румунські діакритики**: `ă ș ț î â` — копіюй з dexonline (скрипт повертає правильно).
- **HTML-екранування**: не використовуй `&lt;` — Anki приймає сирий HTML (`<u>`, `<br>`).
- **Односкладові слова**: без `<u>` (скрипт іноді поверне без — якщо тільки одна голосна).

## Швидка перевірка інфраструктури

```bash
# AnkiConnect живий?
curl -s -X POST http://127.0.0.1:8765 -d '{"action":"version","version":6}'
# Парсер працює (unit-тести + regression)?
./scripts/run_tests.sh
# Парсер + live DEX?
./scripts/run_tests.sh --live
# Ручний sanity-чек:
python3 scripts/dex_lookup.py timp
```

## Якщо нове слово дає дивний результат

Якщо `dex_lookup.py` повернув щось нетипове (порожній plural, неправильний рід, helterskelter наголос), додай його в тест-пайплайн ПЕРЕД тим, як міксати його в колоду:

1. `./tests/fixtures/refresh.sh <слово>` — скачати HTML.
2. Додати слово в `tests/fixtures/_words.txt`.
3. Додати golden-запис у `tests/fixtures/expected.json`.
4. Запустити `./scripts/run_tests.sh` — якщо падає, значить треба фіксити парсер.
5. Після fixes — цикл: write test → run → fix → run → pass.
