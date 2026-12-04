"""Pantalla de inicio Interferencia."""

from math import pi, sin
from pathlib import Path
from time import perf_counter
import tkinter as tk

from PIL import Image, ImageEnhance, ImageOps, ImageTk

from gesture_filters.appearance import ACCENT, BG, EDGE, MUTED, TEXT, TITLE

SPLASH_IMAGE = Path("assets/filvistan-splash.png")
INTRO_SECONDS = 2.2


class StartupScreen:
    def __init__(self, root: tk.Tk, on_ready, *, animate: bool, artwork: Path = SPLASH_IMAGE) -> None:
        self.root = root
        self.on_ready = on_ready
        self.animate = animate
        self.canvas = tk.Canvas(root, bg=BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.heading = self.canvas.create_text(0, 0, text=TITLE, anchor="w", fill=TEXT,
                                               font=("Segoe UI Semibold", 38))
        self.caption = self.canvas.create_text(0, 0, text="Cargando filtros", anchor="w",
                                               fill=MUTED, font=("Segoe UI", 11))
        self.rule = self.canvas.create_line(0, 0, 0, 0, fill=EDGE, width=2)
        self.progress = self.canvas.create_line(0, 0, 0, 0, fill=ACCENT, width=2)
        self.art = self.canvas.create_image(0, 0)
        self.echoes = [self.canvas.create_image(0, 0, state="hidden") for _ in range(2)]
        self.fallback = self.canvas.create_text(0, 0, text="F", fill=ACCENT,
                                                font=("Segoe UI Semibold", 156), state="hidden")
        self.photos = self._load_images(artwork)
        self.running_since = perf_counter()
        self.canvas.bind("<Configure>", self._place)
        self.root.after(0, self._tick)

    def _load_images(self, path):
        try:
            with Image.open(path) as original:
                image = original.convert("RGB")
        except OSError:
            self.canvas.itemconfigure(self.fallback, state="normal")
            return None

        image.thumbnail((390, 490), Image.Resampling.LANCZOS)
        dim = ImageEnhance.Brightness(image).enhance(0.63)
        photos = [ImageTk.PhotoImage(bitmap, master=self.canvas) for bitmap in (image, dim)]
        self.canvas.itemconfigure(self.art, image=photos[0])

        width, height = image.size
        for index, (center, tint) in enumerate(((0.42, "#80faff"), (0.57, "#e991d0"))):
            middle = round(height * center)
            strip_height = round(height * 0.13)
            band = image.crop((0, middle - strip_height // 2, width, middle + strip_height // 2))
            mono = ImageOps.grayscale(band)
            colored = ImageOps.colorize(mono, BG, tint).convert("RGBA")
            colored.putalpha(mono.point(lambda channel: min(138, max(0, (channel - 26) * 2))))
            photos.append(ImageTk.PhotoImage(colored, master=self.canvas))
            self.canvas.itemconfigure(self.echoes[index], image=photos[-1])
        return photos

    def _place(self, event=None) -> None:
        self._draw(min(1.0, (perf_counter() - self.running_since) / INTRO_SECONDS))

    def _draw(self, progress: float) -> None:
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        text_x, text_y = width * 0.09, height * 0.43
        self.canvas.coords(self.heading, text_x, text_y)
        self.canvas.coords(self.caption, text_x, text_y + 92)
        self.canvas.coords(self.rule, text_x, text_y + 67, text_x + 144, text_y + 67)
        self.canvas.coords(self.progress, text_x, text_y + 67, text_x + 144 * progress, text_y + 67)
        art_x, art_y = width * 0.70, height * 0.51
        drift = round(23 * sin(progress * 2 * pi)) if self.animate else 0
        glitch = self.animate and (0.23 <= progress <= 0.34 or 0.59 <= progress <= 0.69)
        self.canvas.coords(self.fallback, art_x + drift, art_y)
        if self.photos is None:
            self.canvas.itemconfigure(self.fallback, fill=("#67b5bd" if glitch else ACCENT))
            return
        self.canvas.coords(self.art, art_x + drift, art_y)
        self.canvas.itemconfigure(self.art, image=self.photos[int(glitch)])
        image_height = self.photos[0].height()
        for index, (echo, center) in enumerate(zip(self.echoes, (0.42, 0.57))):
            offset = (22 if index == 0 else -18) if glitch else 0
            self.canvas.coords(echo, art_x + drift + offset, art_y + image_height * (center - 0.5))
            self.canvas.itemconfigure(echo, state="normal" if glitch else "hidden")

    def _tick(self) -> None:
        if not self.animate:
            self._draw(0.4)
            self.root.after(420, self._finish)
            return
        progress = (perf_counter() - self.running_since) / INTRO_SECONDS
        if progress >= 1:
            self._finish()
            return
        self._draw(progress)
        self.root.after(32, self._tick)

    def _finish(self) -> None:
        self.canvas.destroy()
        self.photos = None
        self.on_ready()
