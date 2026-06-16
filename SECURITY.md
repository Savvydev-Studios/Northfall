# Security Audit — Northfall

This document records the security review requested for this project and the
hardening applied. **Scope context matters:** Northfall is a single-player,
fully offline pygame desktop game. It has **no web server, no HTTP/API endpoints,
no login routes, no database, no frontend, no network sockets, and no secrets.**
Several items on a typical web-app security checklist therefore do not apply, and
this report says so plainly rather than inventing an attack surface that doesn't
exist.

## Checklist results

### 1. Rate limiting on endpoints / login routes (max 5 / 15 min) — N/A
The game exposes **no endpoints and no authentication**. There are no login,
signup, or password-reset routes to rate-limit. Nothing listens on a socket.
> If networked features are ever added (e.g. an online leaderboard or a Claude
> API call), rate limiting should be implemented *server-side* on those routes at
> that time. There is nothing to limit today.

### 2. Scan for hardcoded API keys / tokens / passwords — PASS (none found)
Scanned the whole tree for `api_key`, `secret`, `token`, `password`, `bearer`,
`sk-…`, `AKIA…`, private keys, etc.

- **No secrets of any kind are present.** The only regex hits were the word
  "bearer" inside narrative dialogue in `northfall/story.py` ("the Mark-bearer",
  "first bearer") — story text, not credentials.
- No `.env` file exists, and none is needed.

### 3. Move sensitive data to environment variables; nothing committed to Git — PASS
- There is **no sensitive data** in the codebase to move.
- `.gitignore` excludes `.env` (and `.venv/`, `__pycache__/`, build artifacts and
  editor folders), so any secrets a future contributor adds locally will not be
  committed.
- Nothing is exposed in a frontend because there is no frontend.
- **Secure pattern for the future:** if you add a feature that needs a secret,
  load it with `python-dotenv` and read it via `os.environ.get("API_KEY")` — never
  hardcode it. Put the real value only in a local `.env` (already gitignored) and
  ship a committed `.env.example` containing `API_KEY=YOUR_API_KEY_HERE`. This
  scaffolding was intentionally **not** added now because no key is used yet and
  unused/placeholder credential code is itself a smell.

### 4. Sanitize all user input; reject oversized/malformed — DONE
The only free-form input in the game is the **character name** typed in the
creator. Everything else is fixed menu selection (gender, class, colors) or
discrete key presses, which cannot carry a payload.

Hardening applied (`northfall/settings.py` → `sanitize_name` / `is_name_char`,
used by `creator.py` and `character.py`):
- **Whitelist only** `A–Z a–z 0–9 space . ' -`; everything else (control codes,
  emoji, zero-width characters, paste bombs, markup) is dropped.
- **Length hard-capped** at `MAX_NAME_LEN = 12`, enforced both per-keystroke and
  again on character creation.
- Whitespace is collapsed and trimmed; an empty/blank result falls back to a safe
  default. The `Character` constructor sanitizes defensively even if called
  directly, so bad input cannot reach rendering or save logic.

### 5. Full security audit / remaining vulnerabilities — DONE (see below)

## Audit findings

| Area | Result |
|------|--------|
| Hardcoded secrets | None found |
| Dangerous calls (`eval`, `exec`, `compile`, `__import__`) | None |
| Code/data execution (`pickle`, `marshal`, `shelve`) | None |
| Shell/process (`os.system`, `subprocess`, `shell=True`) | None |
| Network (`socket`, `requests`, `urllib`, `urlopen`) | None |
| Untrusted file reads / path traversal | None — game writes/reads no user files or save files |
| Unbounded user input | Mitigated — name field whitelisted + length-capped |
| Dependencies | `pygame` only (see `requirements.txt`); no transitive web stack |
| Secrets in git history | None — first commit contains no secrets, `.env` ignored |

**Conclusion:** No vulnerabilities found. The codebase has essentially no
remote attack surface (offline, no network, no secrets, no code-eval, no shell).
The single user-input vector (the name field) is validated and bounded. The
repository is safe to publish publicly.

_Re-run the supporting checks at any time:_
```bash
# secret scan
grep -rEi "api[_-]?key|secret|token|password|bearer|sk-[a-z0-9]{10,}|AKIA[0-9A-Z]{16}" .
# dangerous calls
grep -rEn "\b(eval|exec|pickle|subprocess|os\.system|socket|requests\.|urllib)\b" northfall/
```
