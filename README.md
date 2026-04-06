# EN Assistant

A minimal macOS floating window that translates Korean → English and checks English grammar, powered by GPT-4o-mini.

Always on top. Always ready.

---

## Features

- **Korean input** → idiomatic English translation (not literal)
- **English input** → grammar check with corrections
- **Borderless floating window** — stays above all other apps
- Keyboard shortcuts work even with Korean IME active (via macOS Edit menu)
- Save useful expressions to a local JSON file

---

## Setup

**1. Clone and install dependencies**

```bash
git clone https://github.com/jaeeun-us/ENassistant
cd english-translation-module
pip install -r requirements.txt
```

**2. Add your OpenAI API key**

Create a `.env` file in the project root:

```
OPENAI_API_KEY=sk-proj-...
```

**3. (Optional) Add a shell alias**

```bash
# ~/.zshrc
alias ENasst="python3 /path/to/english-translation-module/main.py"
```

---

## Usage

### Launch the app

```bash
ENasst
# or
python3 main.py
```

### In the floating window

| Action | Result |
|---|---|
| Type + `Enter` | Translate (Korean) or grammar check (English) |
| `Enter` ×3 | Copy result to clipboard |
| `Shift+Enter` ×3 | Save result to `saved_phrases.json` |
| `Space` ×3 | Clear the input box |
| Drag header | Move the window |
| `×` | Close |

**Keyboard shortcuts** (input box):

| Shortcut | Action |
|---|---|
| `Cmd+A` | Select all |
| `Cmd+C` | Copy selection |
| `Cmd+V` | Paste |
| `Cmd+Z` | Undo |

> When using Korean IME, use the macOS menu bar **Edit** menu for these shortcuts.

### View saved phrases (CLI)

```bash
ENasst --phrases          # show all
ENasst --phrases 10       # show last 10
ENasst --phrases all      # show all
```

---

## Project Structure

```
├── main.py          # Entry point; handles CLI flags
├── app.py           # FloatingApp UI and interaction logic
├── api_client.py    # OpenAI API calls (translate, grammar check)
├── config.py        # Loads .env and validates API key
├── requirements.txt
├── saved_phrases.json  # Created on first save
└── .env             # Not committed — add your own
```

---

## Requirements

- macOS (window management relies on macOS-specific APIs)
- Python 3.11+
- OpenAI API key
