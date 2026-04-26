# One-shot setup for a new user

Hand this to Claude Code on a fresh machine and it'll wire up the project end-to-end: AnkiConnect health check, deck-name detection, env config, test gate, dry-run lookup. Stop and ask if something looks off.

## How to use

1. Install [Claude Code](https://docs.claude.com/en/docs/claude-code/overview).
2. Make sure [Anki](https://apps.ankiweb.net/) is installed AND running, with the [AnkiConnect](https://ankiweb.net/shared/info/2055492159) add-on (code `2055492159`).
3. Clone this repo:
   ```bash
   git clone https://github.com/satanyakiv/anki-romanian-helper.git
   cd anki-romanian-helper
   ```
4. Open Claude Code in that directory:
   ```bash
   claude
   ```
5. Paste **everything** below the `--- PROMPT ---` line as your first message.

The whole thing usually finishes in under a minute on a working setup. If AnkiConnect isn't installed yet, Claude will pause and tell you how to install it.

---

--- PROMPT ---

You are setting up the `anki-romanian-helper` project on a fresh machine. Walk through these steps in order. After each one, report what happened in one sentence. Stop and ask the user if anything goes wrong — don't try to recover silently.

**1. Confirm we're in the project root.**

```bash
test -f scripts/dex_lookup.py && test -f scripts/add_notes.sh && echo OK
```

If this prints `OK`, continue. Otherwise tell the user the directory looks wrong and stop.

**2. Check Python.**

```bash
python3 --version
```

Need 3.9 or higher. If missing or older, tell the user to install Python 3 (Homebrew: `brew install python`) and stop.

**3. Check AnkiConnect.**

```bash
curl -s -X POST http://127.0.0.1:8765 \
  -d '{"action":"version","version":6}' --max-time 3
```

Expected: a JSON response with `"result"` (a number) and `"error": null`.

If the request fails or times out:
- Anki is probably not running, or AnkiConnect isn't installed.
- Tell the user to (a) launch Anki Desktop, (b) install the AnkiConnect add-on with code `2055492159` (Tools → Add-ons → Get Add-ons), (c) restart Anki.
- Stop and wait for them to confirm.

**4. List existing decks.**

```bash
curl -s -X POST http://127.0.0.1:8765 \
  -d '{"action":"deckNames","version":6}'
```

Show the list to the user. The default this project ships with is `Limba românǎ` (with a caron `ǎ`, not a breve `ă` — they look almost identical).

Three branches:
- **The exact string `Limba românǎ` is in the list.** Default works, no env var needed. Continue to step 5.
- **A similar-looking deck exists** (`Limba română`, `Romanian`, etc.). Show the candidates to the user and ask which one to target. Save the chosen name as `DECK_NAME` for the next steps.
- **No Romanian deck at all.** Ask the user what they want — create a new deck via AnkiConnect (`createDeck` action), or point at an existing differently-named deck. Don't guess.

**5. If the chosen deck name differs from the default, persist the env var.**

Detect the user's shell:

```bash
echo "$SHELL"
```

Append the export to the appropriate rc file (`~/.zshrc` for zsh, `~/.bashrc` for bash). Use a heredoc-safe form and only add the line if it isn't there yet:

```bash
RC_FILE="$HOME/.zshrc"  # or ~/.bashrc
LINE='export ANKI_DECK_NAME="<exact deck name>"'
grep -qxF "$LINE" "$RC_FILE" || echo "$LINE" >> "$RC_FILE"
```

Tell the user to either run `source ~/.zshrc` or open a new terminal so the var takes effect. For the rest of this setup session, also `export` it inline so the current shell sees it.

**6. Run the parser test gate.**

```bash
./scripts/run_tests.sh
```

Expected: all 35+ tests pass with `OK` at the end. If anything fails, stop and report the failure verbatim — don't try to fix it.

**7. Make sure the note type exists.**

```bash
curl -s -X POST http://127.0.0.1:8765 \
  -d '{"action":"modelNames","version":6}'
```

The default note type is `Basic (and reversed card)` (Anki ships with it). If it's missing, tell the user to import it or change `ANKI_MODEL_NAME` in their env to whatever model they want — but don't pick one silently.

**8. Dry-run a dexonline lookup.**

```bash
python3 scripts/dex_lookup.py "a găti" pasăre
```

Expected output: a JSON array. Confirm `a găti` resolves to `candidate_fronts: ["a găt<u>i</u>"]` (i.e. the verb "to cook," not `agăta` which means "to hang"). If it resolves to `agăta`, the parser fix didn't make it into this checkout — stop and tell the user.

**9. Sanity-check a backup.**

```bash
./scripts/backup.sh "setup-smoke-test"
```

Should print `OK: бекап створено → ...`. The file lands in `backups/`. Confirm it exists and is non-empty (`ls -lh backups/ | tail -1`).

**10. Done.**

Tell the user setup is complete. Suggest a first add: drop a Romanian or Ukrainian word into the chat. The `romanian-anki` skill should auto-trigger on word-shaped input (the description in the skill's frontmatter handles this).

If `~/.claude/CLAUDE.md` doesn't already mention preferring Ukrainian responses or other workflow rules, ask whether the user wants any defaults set up — but don't change global settings without asking.

--- END PROMPT ---
