import json
import sys
import tkinter as tk
from pathlib import Path

from config import OPENAI_API_KEY  # Fails fast if key is missing  # noqa: F401
from app import FloatingApp

SAVED_FILE = Path(__file__).parent / "saved_phrases.json"

if __name__ == "__main__":
    if "--phrases" in sys.argv:
        if not SAVED_FILE.exists():
            print("No saved phrases yet.")
            sys.exit(0)

        data = json.loads(SAVED_FILE.read_text(encoding="utf-8"))

        idx = sys.argv.index("--phrases")
        arg = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else "all"
        entries = data if arg == "all" else data[-int(arg):]

        for i, entry in enumerate(entries, 1):
            print(f"{i}. [{entry.get('date', '')}] {entry.get('result', '')}")
        sys.exit(0)

    root = tk.Tk()
    FloatingApp(root)
    root.mainloop()
