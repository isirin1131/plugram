# i18n Usage

This project uses **aiogram's built-in i18n** + **Babel** for translations. Locale is determined automatically from the Telegram user's `language_code` — nothing is stored in the database.

## Marking strings for translation

```python
from aiogram.utils.i18n import gettext as _

await message.answer(_('Hello!'))
```

For strings used in **filter expressions** (evaluated before handlers), use lazy gettext:

```python
from aiogram.utils.i18n import lazy_gettext as __

@router.message(F.text == __('Menu'))
```

## `_()` vs `__()` — when to use which

`_()` (gettext) translates **immediately**. `__()` (lazy_gettext) returns a **lazy proxy** that defers translation until the string is actually consumed.

This distinction matters because of **when** code runs:

```
BOT STARTUP (no user, no locale)
│
├─ _('Menu')    → "Menu"          (translated immediately, stuck as English)
├─ __('Menu')   → LazyProxy(...)  (not translated yet, just a placeholder)
│
─── time passes, user sends a message ───
│
├─ SimpleI18nMiddleware sets locale = "zh"
│
├─ F.text == "Menu"              → compares against "Menu" (English only)
├─ F.text == LazyProxy(...)      → proxy resolves to "菜单" → compares against "菜单" ✓
```

### The problem with `_()` in filters

```python
# This line runs at IMPORT TIME (bot startup) — no user, no locale context
@router.message(F.text == _('Menu'))   # ← _() resolves to "Menu" right now, forever
async def handle_menu(message: Message):
    ...
```

The filter becomes hardcoded to English. A Chinese user sending `菜单` will never match.

### The fix with `__()`

```python
@router.message(F.text == __('Menu'))  # ← returns a lazy proxy, resolves per-request
async def handle_menu(message: Message):
    await message.answer(_('Here is the menu'))  # ← handler body, locale is set, _() is fine
```

When a message arrives, the middleware sets the locale first, then the proxy resolves to the correct language for comparison.

### Quick reference

| Location | Timing | Use |
|---|---|---|
| Handler body (`await message.answer(...)`) | Runs per-request, locale already set | `_()` |
| Filter expression (`F.text == ...`) | Defined at import, evaluated per-request | `__()` |
| Module-level constant (`BUTTONS = [...]`) | Defined at import | `__()` |

## Babel commands (all via `uv run`)

```bash
# 1. Extract strings from source code → .pot template
uv run pybabel extract -k _:1 -k __:1 --input-dirs=app -o locales/messages.pot

# 2. Add a new locale (one-time per language)
uv run pybabel init -i locales/messages.pot -d locales -D messages -l <LANG>

# 3. Update existing .po files after adding new strings
uv run pybabel update -i locales/messages.pot -d locales -D messages

# 4. Compile .po → .mo (must run before deployment)
uv run pybabel compile -d locales -D messages
```

## File structure

```
locales/
  messages.pot          ← template (re-generated, don't edit)
  zh/LC_MESSAGES/
    messages.po         ← translate here
    messages.mo         ← compiled (git-ignore or commit, your choice)
```

## Typical workflow

1. Add `_('...')` calls in handlers
2. Run **extract** → **update** → translate `.po` → **compile**
3. Restart bot
