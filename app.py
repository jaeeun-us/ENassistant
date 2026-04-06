import json
import subprocess
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path

from api_client import check_grammar, translate_to_english

BG_DARK = "#1e1e1e"
BG_INPUT = "#2d2d2d"
FG_WHITE = "#ffffff"
FG_MUTED = "#888888"
FG_RESULT = "#7ec8e3"
FG_CLOSE = "#ff5f57"

SAVED_FILE = Path(__file__).parent / "saved_phrases.json"


def _mac_activate():
    try:
        from AppKit import NSApp
        NSApp.activateIgnoringOtherApps_(True)
    except Exception:
        pass


class FloatingApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self._last_input = ""
        self._drag_x = self._drag_y = 0
        self._enter_count = 0
        self._shift_enter_count = 0
        self._setup_window()
        self._build_ui()

    # ── window ────────────────────────────────────────────────────────────

    def _setup_window(self):
        self.root.title("EN Assistant")
        self.root.geometry("320x340+40+40")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.95)
        self.root.configure(bg=BG_DARK)
        # Register a macOS app-level Edit menu so Cmd+A/C/V/Z are handled by
        # the OS menu layer — this fires even when the Korean IME is active.
        menubar = tk.Menu(self.root)
        edit = tk.Menu(menubar, tearoff=0)
        edit.add_command(label="Select All", command=self._select_all,   accelerator="Command+A")
        edit.add_command(label="Copy",       command=self._copy_selection, accelerator="Command+C")
        edit.add_command(label="Paste",      command=self._paste,         accelerator="Command+V")
        edit.add_command(label="Undo",       command=self._undo,          accelerator="Command+Z")
        menubar.add_cascade(label="Edit", menu=edit)
        self.root.config(menu=menubar)

    def _drag_start(self, event):
        self._drag_x = event.x_root - self.root.winfo_x()
        self._drag_y = event.y_root - self.root.winfo_y()

    def _drag_move(self, event):
        self.root.geometry(f"+{event.x_root - self._drag_x}+{event.y_root - self._drag_y}")

    # ── UI ────────────────────────────────────────────────────────────────

    def _build_ui(self):
        # Header / drag handle
        header = tk.Frame(self.root, bg=BG_DARK, pady=4)
        header.pack(fill="x", padx=8)
        header.bind("<Button-1>", self._drag_start)
        header.bind("<B1-Motion>", self._drag_move)

        title = tk.Label(header, text="EN Assistant", font=("Helvetica", 11, "bold"),
                         bg=BG_DARK, fg=FG_WHITE, cursor="fleur")
        title.pack(side="left")
        title.bind("<Button-1>", self._drag_start)
        title.bind("<B1-Motion>", self._drag_move)

        close = tk.Label(header, text="×", font=("Helvetica", 13),
                         bg=BG_DARK, fg=FG_CLOSE, cursor="hand2", padx=4)
        close.pack(side="right")
        close.bind("<Button-1>", lambda e: (_mac_activate(), self.root.destroy()))

        tk.Frame(self.root, height=1, bg="#3a3a3a").pack(fill="x", padx=8)

        # Input
        input_frame = tk.Frame(self.root, bg=BG_DARK, pady=6)
        input_frame.pack(fill="x", padx=8)

        hint = tk.Label(input_frame, text="Type here + Enter (Korean or English):",
                 font=("Helvetica", 9), bg=BG_DARK, fg=FG_MUTED)
        hint.pack(anchor="w")
        hint.bind("<Button-1>", self._activate_for_input)

        self.input_box = tk.Text(
            input_frame, height=4, width=36, font=("Helvetica", 13),
            bg=BG_INPUT, fg=FG_WHITE, insertbackground=FG_WHITE,
            relief="flat", padx=8, pady=6, wrap="word", undo=True,
        )
        self.input_box.pack(fill="x")
        input_frame.bind("<Button-1>", self._activate_for_input)
        self.input_box.bind("<Return>", self._on_enter)
        self.input_box.bind("<Shift-Return>", self._on_shift_enter)
        self.input_box.bind("<space>", self._on_space)
        self.input_box.bind("<Button-1>", self._activate_for_input, add=True)

        for mod in ("Control", "Command", "Meta"):
            self.input_box.bind(f"<{mod}-a>", self._select_all)
            self.input_box.bind(f"<{mod}-A>", self._select_all)
            self.input_box.bind(f"<{mod}-c>", self._copy_selection)
            self.input_box.bind(f"<{mod}-C>", self._copy_selection)
            self.input_box.bind(f"<{mod}-v>", self._paste)
            self.input_box.bind(f"<{mod}-V>", self._paste)

        # Virtual events bypass the Korean IME
        self.input_box.bind("<<SelectAll>>", self._select_all)
        self.input_box.bind("<<Copy>>", self._copy_selection)
        self.input_box.bind("<<Paste>>", self._paste)
        # Undo: let tkinter's default Cmd+Z handle it (wired to Cocoa NSResponder.undo:)

        self.input_box.focus_set()

        tk.Frame(self.root, height=1, bg="#3a3a3a").pack(fill="x", padx=8, pady=(6, 0))

        # Result
        result_frame = tk.Frame(self.root, bg=BG_DARK, pady=6)
        result_frame.pack(fill="x", padx=8)

        tk.Label(result_frame, text="→",
                 font=("Helvetica", 9), bg=BG_DARK, fg=FG_MUTED).pack(anchor="w")

        self.result_box = tk.Text(
            result_frame, height=5, width=36, font=("Helvetica", 12),
            bg=BG_DARK, fg=FG_RESULT, relief="flat", padx=8, pady=6,
            wrap="word", state="disabled", cursor="arrow",
        )
        self.result_box.pack(fill="x")

        hints = tk.Label(
            result_frame,
            text="• Enter ×3  →  copy\n• Shift+Enter ×3  →  save\n• Space ×3  →  clear",
            font=("Helvetica", 8), bg=BG_DARK, fg=FG_MUTED, justify="left",
        )
        hints.pack(anchor="w", pady=(4, 0))

    # ── input actions ─────────────────────────────────────────────────────

    def _activate_for_input(self, event=None):
        _mac_activate()
        self.input_box.focus_force()

    def _on_space(self, event=None):
        prev = self.input_box.get("insert-2c", "insert")
        if prev == "  ":
            self.input_box.delete("1.0", "end")
            return "break"

    def _select_all(self, event=None):
        self.input_box.focus_force()
        self.input_box.tag_add("sel", "1.0", "end-1c")
        return "break"

    def _copy_selection(self, event=None):
        self.input_box.focus_force()
        try:
            text = self.input_box.get("sel.first", "sel.last")
            subprocess.run(["pbcopy"], input=text.encode("utf-8"), check=True)
        except tk.TclError:
            pass
        return "break"

    def _paste(self, event=None):
        self.input_box.focus_force()
        try:
            text = self.root.clipboard_get()
        except tk.TclError:
            return "break"
        try:
            self.input_box.delete("sel.first", "sel.last")
        except tk.TclError:
            pass
        self.input_box.insert("insert", text)
        return "break"

    def _undo(self, event=None):
        self.input_box.focus_force()
        self.input_box.event_generate("<<Undo>>")
        return "break"

    # ── enter / result ────────────────────────────────────────────────────

    def _on_enter(self, event=None):
        text = self.input_box.get("1.0", "end-1c").strip()
        if not text:
            return "break"
        if text == self._last_input:
            self._enter_count += 1
            if self._enter_count >= 2:
                self._enter_count = 0
                self._copy_result()
        else:
            self._last_input = text
            self._enter_count = 0
            self._process_text(text)
        return "break"

    def _on_shift_enter(self, event=None):
        self._enter_count = 0
        self._shift_enter_count += 1
        if self._shift_enter_count >= 3:
            self._shift_enter_count = 0
            self._save_phrase()
        return "break"

    def _save_phrase(self):
        result = self.result_box.get("1.0", "end-1c").strip()
        if not result or result == "...":
            return
        if result.startswith("Corrected:"):
            result = result.splitlines()[0].removeprefix("Corrected:").strip()
        entry = {
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "input": self._last_input,
            "result": result,
        }
        data = []
        if SAVED_FILE.exists():
            try:
                data = json.loads(SAVED_FILE.read_text(encoding="utf-8"))
            except Exception:
                data = []
        data.append(entry)
        SAVED_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        # Flash result to confirm save
        self.result_box.config(fg=FG_WHITE)
        self.root.after(300, lambda: self.result_box.config(fg=FG_RESULT))

    def _copy_result(self):
        result = self.result_box.get("1.0", "end-1c").strip()
        if not result or result == "...":
            return
        if result.startswith("Corrected:"):
            result = result.splitlines()[0].removeprefix("Corrected:").strip()
        subprocess.run(["pbcopy"], input=result.encode("utf-8"), check=True)
        self.result_box.config(fg=FG_WHITE)
        self.root.after(300, lambda: self.result_box.config(fg=FG_RESULT))

    def _process_text(self, text: str):
        self._set_result("...")

        def worker():
            try:
                has_korean = any("\uAC00" <= ch <= "\uD7A3" for ch in text)
                result = translate_to_english(text) if has_korean else check_grammar(text)
            except Exception as e:
                result = f"[Error: {e}]"
            self.root.after(0, lambda: self._set_result(result))

        threading.Thread(target=worker, daemon=True).start()

    def _set_result(self, text: str):
        self.result_box.config(state="normal")
        self.result_box.delete("1.0", "end")
        self.result_box.insert("1.0", text)
        self.result_box.config(state="disabled")
