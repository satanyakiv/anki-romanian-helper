# anki-romanian-helper

Add Romanian words to an Anki deck with stress-marked forms, pulled live from [dexonline.ro](https://dexonline.ro). Driven from [Claude Code](https://www.anthropic.com/claude-code) via a project skill — you paste words in chat, Claude looks them up, shows you a preview table, and on your OK pushes them through AnkiConnect into your deck.

> Original use: a personal deck called `Limba românǎ`. Other users can point it at any deck via an env var.

## What it does

- **Pulls forms from dexonline.** Stress is rendered as `<u>vowel</u>` HTML directly in the Front field, so cards show the correct accent without phonetic transcription.
- **Composes the Front per part of speech.**
  - Noun → `o foarfecă (două foarfeci)` (with article + plural numeral)
  - Verb → `a alerga` (with infinitive particle)
  - Adjective / adverb → bare word
- **Backups before every batch.** Calls AnkiConnect's `exportPackage` and saves a timestamped `.apkg` to `backups/`. Yes, every time.
- **Tested parser.** Offline regression tests over real DEX HTML fixtures. The parser has known edge cases (homonyms, multi-lexeme pages) and they're locked down with golden answers.
- **Full audit trail.** `added-words.md` lists every word ever added, grouped by date.

## How a typical session looks

```
You:    мріяти, готувати, pasăre, a sărbători
Claude: [runs ./scripts/run_tests.sh — gate]
        [calls scripts/dex_lookup.py twice for stability]
        [shows a preview table with Front, Back, POS, DEX link]
        Дай відмашку — додаю.
You:    ок
Claude: [./scripts/backup.sh "before-batch-..."]
        [./scripts/add_notes.sh /tmp/anki_batch.json]
        Додано: 4/4
        [appends to added-words.md, git commit, AnkiConnect sync]
```

The pipeline lives in [`.claude/skills/romanian-anki/SKILL.md`](.claude/skills/romanian-anki/SKILL.md). Card-format rules, stress conventions, and safety invariants live in [`CLAUDE.md`](CLAUDE.md).

## Requirements

- macOS (the skill assumes it; nothing here truly platform-locks, but tested only on macOS)
- [Anki Desktop](https://apps.ankiweb.net/) running
- [AnkiConnect](https://ankiweb.net/shared/info/2055492159) add-on installed in Anki (code: `2055492159`)
- Python 3.9+
- `curl`, `git`
- An existing deck and a note type called `Basic (and reversed card)` (Anki ships with this by default)
- Claude Code with permission to run the project's scripts

## Setup

### Quick path — let Claude do it

Open Claude Code in this repo and paste the contents of [`SETUP.md`](SETUP.md). It walks Claude through the install: AnkiConnect health check, deck-name detection (yours might differ from the default), test run, and a dry-run on one word.

### Manual path

1. Install the AnkiConnect add-on in Anki (Tools → Add-ons → Get Add-ons → `2055492159`). Restart Anki.
2. Verify it answers:
   ```bash
   curl -s -X POST http://127.0.0.1:8765 \
     -d '{"action":"version","version":6}'
   ```
   Expected: `{"result": 6, "error": null}` or similar.
3. Clone this repo and `cd` into it.
4. If your deck isn't called `Limba românǎ` (caron `ǎ`, not breve `ă`), set:
   ```bash
   export ANKI_DECK_NAME="Your Deck Name"
   ```
   You can put it in your shell rc file or pass it inline before each script call.
5. Run the parser test gate:
   ```bash
   ./scripts/run_tests.sh
   ```
   All 35+ tests should pass.
6. Open Claude Code in the project root and start adding words.

## Configuration

| Env var             | Default                       | Purpose                          |
| ------------------- | ----------------------------- | -------------------------------- |
| `ANKI_DECK_NAME`    | `Limba românǎ`                | Target deck for new cards        |
| `ANKI_MODEL_NAME`   | `Basic (and reversed card)`   | Note type to use                 |
| `ANKI_CONNECT_URL`  | `http://127.0.0.1:8765`       | AnkiConnect endpoint             |

Both `scripts/add_notes.sh` and `scripts/backup.sh` honor these.

## Project layout

```
.
├── CLAUDE.md                # project rules — card format, stress, deck safety
├── README.md                # this file
├── SETUP.md                 # paste-into-Claude-Code first-run prompt
├── added-words.md           # history of every batch added
├── backups/                 # timestamped .apkg backups (gitignored)
├── scripts/
│   ├── add_notes.sh         # AnkiConnect addNotes wrapper (reads JSON batch)
│   ├── backup.sh            # exportPackage → backups/<ts>.apkg
│   ├── dex_lookup.py        # dexonline.ro parser → JSON
│   └── run_tests.sh         # test gate (offline + optional --live)
├── tests/
│   ├── fixtures/            # cached DEX HTML + golden expected.json
│   ├── test_dex_lookup.py   # offline unit + regression
│   └── test_live_dexonline.py  # optional live-network smoke test
└── .claude/
    └── skills/romanian-anki/
        └── SKILL.md         # the actual pipeline Claude follows
```

## Running tests

```bash
./scripts/run_tests.sh           # offline only — fast, what you'd run as a gate
./scripts/run_tests.sh --live    # also hits dexonline.ro, ~10 s
```

The offline suite reads fixtures under `tests/fixtures/*.html` and compares parser output against `expected.json`. To add a regression case for a misbehaving word:

```bash
./tests/fixtures/refresh.sh <word>     # caches the DEX page
# add an entry to expected.json
./scripts/run_tests.sh                 # should fail
# fix the parser; re-run; should pass
```

## A few honest caveats

- **DEX has homonyms.** A query like `a găti` (cook) sits on a page that also lists `agăta` (hang). The parser was once tricked by this; now it strips the `a ` infinitive particle before substring-matching. Edge cases like this exist — when something looks off, refresh the fixture and add a test.
- **`ǎ` (caron) vs `ă` (breve).** The original deck name is spelled with caron because that's how it was created years ago. Cards themselves use breve, the actual Romanian letter. Don't normalize the deck name even if it looks wrong.
- **Sync is your job.** The pipeline calls AnkiConnect `sync` after each batch, but if Anki isn't logged in to AnkiWeb, nothing leaves the laptop.
- **Cards are not deleted.** Multi-device sync makes deletion unreliable — a stale device can resurrect a card. The skill uses `suspend` instead. If you really need a delete, do it manually in Anki.

## License

[MIT](LICENSE).

## Credits

dexonline.ro for the dictionary data.
AnkiConnect (code `2055492159`) for the local API.
