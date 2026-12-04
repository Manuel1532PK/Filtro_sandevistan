"""Tema Interferencia de Filvistan y transiciones de sus controles."""

import sys
import tkinter as tk
from tkinter import ttk

TITLE = "Filvistan"
BG = "#080b10"
PANEL = "#111720"
PREVIEW = "#090d14"
CONTROL = "#18212c"
EDGE = "#2a3644"
TEXT = "#eef4f8"
MUTED = "#a5b4c2"
ACCENT = "#8de7e6"


def animations_enabled() -> bool:
    if sys.platform != "win32":
        return True
    from ctypes import byref, windll
    from ctypes.wintypes import BOOL

    enabled = BOOL()
    # SPI_GETCLIENTAREAANIMATION consulta la preferencia de Windows.
    return not windll.user32.SystemParametersInfoW(0x1042, 0, byref(enabled), 0) or bool(enabled.value)


def animate_button(button: ttk.Button, style: ttk.Style, *, primary: bool, animate: bool) -> None:
    base, hover, pressed = ((ACCENT, "#b2f5f1", "#6ec5cd") if primary
                            else (CONTROL, "#25384a", "#172638"))
    key = f"Filvistan{button.winfo_id()}.{'Primary.' if primary else ''}TButton"
    button.configure(style=key)
    style.configure(key, background=base)
    style.map(key, background=[("disabled", "#151c26")],
              foreground=[("disabled", "#7b8b9c")])
    current = base
    scheduled = None

    def paint(target: str):
        nonlocal current, scheduled
        if scheduled is not None:
            button.after_cancel(scheduled)
            scheduled = None
        source = button.winfo_rgb(current)
        dest = button.winfo_rgb(target)
        steps = 6 if animate else 1

        def step(index):
            nonlocal current, scheduled
            ratio = index / steps
            channels = [round((start + (end - start) * ratio) / 257) for start, end in zip(source, dest)]
            current = "#" + "".join(f"{channel:02x}" for channel in channels)
            style.configure(key, background=current)
            scheduled = button.after(16, step, index + 1) if index < steps else None

        step(1)

    def on_release(event):
        inside = 0 <= event.x < button.winfo_width() and 0 <= event.y < button.winfo_height()
        paint(hover if inside else base)

    button.bind("<Enter>", lambda _event: paint(hover), add="+")
    button.bind("<Leave>", lambda _event: paint(base), add="+")
    button.bind("<ButtonPress-1>", lambda _event: paint(pressed), add="+")
    button.bind("<ButtonRelease-1>", on_release, add="+")

    def on_destroy(_event: tk.Event):
        if scheduled is not None:
            button.after_cancel(scheduled)

    button.bind("<Destroy>", on_destroy, add="+")
