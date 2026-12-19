"""Ventana de escritorio de Filvistan."""

from dataclasses import dataclass, replace
from math import isfinite
from pathlib import Path
from threading import Event, Lock, Thread
from time import perf_counter
import tkinter as tk
from tkinter import filedialog, ttk

from gesture_filters.appearance import (
    ACCENT, BG, CONTROL, EDGE, MUTED, PANEL, PREVIEW, TEXT, TITLE, animate_button, animations_enabled,
)
from gesture_filters.config import CyberOptions, DEFAULT_MODEL, MAX_SILHOUETTES, GestureConfig, SandevistanOptions
from gesture_filters.startup import StartupScreen
EFFECTS = {"Sandevistan": "sandevistan", "Escala de grises": "gris", "Cyberpsychosis": "cyberpsychosis"}
STATE_NAMES = {
    "inactivo": "Esperando el gesto",
    "candidato": "Confirmando la selección",
    "activo": "Efecto activo",
    "perdido": "Gesto perdido",
    "fijado": "Cuadro fijo · redefine para repetir",
}


@dataclass(frozen=True)
class Settings:
    effect: str
    intensity: float
    seconds: int
    debug: bool
    silhouettes: int = MAX_SILHOUETTES
    palette: str = "neon"
    cyber: CyberOptions = CyberOptions()
    sandevistan: SandevistanOptions = SandevistanOptions()


class PreviewSession:
    """Procesa una fuente en segundo plano y conserva solo el último resultado."""

    def __init__(self, source: int | Path, backend: str, model: Path, settings: Settings) -> None:
        self.source, self.backend, self.model = source, backend, model
        self._settings = settings
        self._message = "Abriendo cámara…" if isinstance(source, int) else "Abriendo video…"
        self._latest = None
        self._lock = Lock()
        self._stop = Event()
        self._clear = Event()
        self.thread = Thread(target=self._run, daemon=True)

    def configure(self, settings: Settings) -> None:
        with self._lock:
            self._settings = settings

    def stop(self) -> None:
        self._stop.set()
        with self._lock:
            self._latest = None

    def clear_selection(self) -> None:
        self._clear.set()

    def take_latest(self):
        with self._lock:
            frame, self._latest = self._latest, None
            message = "Deteniendo…" if self._stop.is_set() and self.thread.is_alive() else self._message
            return frame, message

    def _run(self) -> None:
        message = "Vista detenida."
        try:
            if self._stop.is_set():
                return
            import cv2

            from gesture_filters.camera import open_capture
            from gesture_filters.segmentation import PersonSegmenter
            from gesture_filters.face_tracking import FaceTracker
            from gesture_filters.tracking import HandTracker

            cv2.setNumThreads(1)
            with open_capture(self.source, self.backend) as capture, HandTracker(self.model) as tracker, PersonSegmenter() as segmenter, FaceTracker() as face_tracker:
                self._play(capture, tracker, segmenter, face_tracker)
                if not self._stop.is_set():
                    message = "El video terminó."
        except Exception as exc:
            message = f"No se pudo mostrar la fuente. {exc}"
        finally:
            with self._lock:
                self._message = message

    def _play(self, capture, tracker, segmenter, face_tracker) -> None:
        import cv2

        from gesture_filters.camera import read_mirrored, video_timestamp
        from gesture_filters.effects.green import LIVE_TRAILS
        from gesture_filters.pipeline import FrameProcessor

        config = GestureConfig(lock_seconds=5.0, expansion=1.25)
        processor = FrameProcessor(self._settings.effect, config, LIVE_TRAILS, segmenter=segmenter, face_tracker=face_tracker)
        is_file = isinstance(self.source, Path)
        fps = capture.get(cv2.CAP_PROP_FPS)
        fps = fps if isfinite(fps) and fps > 0 else 30.0
        start = perf_counter()
        previous = -1.0
        selected_copies = self._settings.silhouettes
        while not self._stop.is_set():
            before_capture = perf_counter()
            frame = read_mirrored(capture, self.source)
            if frame is None:
                if not processor.metrics.frames:
                    raise RuntimeError("El video no entregó imágenes.")
                return
            captured = perf_counter()
            timestamp = video_timestamp(capture, previous, fps) if is_file else captured
            previous = timestamp
            with self._lock:
                settings = self._settings
            if self._clear.is_set():
                self._clear.clear()
                processor.clear_selection()
            if processor.controller.locked_until is None:
                selected_copies = settings.silhouettes
            processor.select(settings.effect, replace(LIVE_TRAILS, copies=selected_copies), palette=settings.palette, cyber=settings.cyber, sandevistan=settings.sandevistan)
            result = processor.process(frame, timestamp, tracker, before_capture, captured, settings.intensity, effect_seconds=settings.seconds)
            display = result.preview(settings.debug)
            state = STATE_NAMES[processor.controller.state.value]
            if result.region is not None:
                state += f" · {processor.controller.remaining(timestamp):.1f} s"
            rate = processor.metrics.frames / (perf_counter() - start)
            with self._lock:
                if self._stop.is_set():
                    return
                self._latest = display
                self._message = f"{state}  ·  {rate:.0f} FPS"
            if is_file:
                self._stop.wait(max(0.0, 1.0 / fps - (perf_counter() - before_capture)))


class DesktopApp:
    def __init__(self, root: tk.Tk, model: Path = DEFAULT_MODEL) -> None:
        from gesture_filters.camera import BACKENDS

        self.root, self.model = root, model
        self.backend_names = tuple(BACKENDS)
        self.animate = animations_enabled()
        self.session = None
        self.closing = False
        self.photo = None
        self.effect = tk.StringVar(root, "Sandevistan")
        self.intensity = tk.DoubleVar(root, 100.0)
        self.intensity_label = tk.StringVar(root, "Intensidad · 100 %")
        self.duration = tk.StringVar(root, "5")
        self.palette = tk.StringVar(root, "Neón")
        self.eye_echoes = tk.StringVar(root, "3")
        self.animation_speed = tk.StringVar(root, "1.0")
        self.contour_intensity = tk.StringVar(root, "100")
        self.eye_trail_seconds = tk.StringVar(root, "0.6")
        self.eye_displacement = tk.StringVar(root, "100")
        self.silhouette_speed = tk.StringVar(root, "1.0")
        self.silhouette_softness = tk.StringVar(root, "30")
        self.silhouettes = tk.StringVar(root, str(MAX_SILHOUETTES))
        self._configured_seconds = 5
        self._configured_copies = MAX_SILHOUETTES
        self.debug = tk.BooleanVar(root, False)
        self.camera = tk.StringVar(root, "0")
        self.backend = tk.StringVar(root, self.backend_names[0])
        self.status = tk.StringVar(root, "Selecciona una cámara o abre un video local.")
        self.source_label = tk.StringVar(root, "Vista previa")

        root.title(TITLE)
        root.geometry("1080x660")
        root.minsize(820, 705)
        root.configure(background=BG)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<Key-r>", self.clear_selection)
        root.bind("<Key-R>", self.clear_selection)
        self._style()
        self._layout()
        for control in (self.effect, self.intensity, self.duration, self.silhouettes, self.debug, self.palette, self.eye_echoes, self.animation_speed, self.contour_intensity, self.eye_trail_seconds, self.eye_displacement, self.silhouette_speed, self.silhouette_softness):
            control.trace_add("write", self.apply_settings)
        root.after(25, self._poll)

    def _style(self) -> None:
        style = self.style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 10), background=PANEL, foreground=TEXT)
        style.configure("TButton", padding=(12, 8), background=CONTROL, borderwidth=1, bordercolor=EDGE)
        style.map("TButton", background=[("active", "#25384a")], foreground=[("disabled", MUTED)])
        style.configure("Primary.TButton", background=ACCENT, foreground="#0c2a25", font=("Segoe UI Semibold", 10))
        style.map("Primary.TButton", background=[("disabled", "#151c26"), ("active", "#a0f2df")])
        style.configure("TCombobox", fieldbackground=CONTROL, arrowcolor=TEXT, padding=4)
        style.map("TCombobox", fieldbackground=[("readonly", CONTROL)],
                  foreground=[("readonly", TEXT)], selectforeground=[("readonly", TEXT)],
                  selectbackground=[("readonly", CONTROL)])
        style.configure("TSpinbox", fieldbackground=CONTROL, arrowcolor=TEXT, padding=3)
        style.configure("Horizontal.TScale", troughcolor="#293748", background=ACCENT)
        style.configure("TCheckbutton", indicatorcolor=CONTROL, padding=(0, 4))
        style.map("TCheckbutton", indicatorcolor=[("selected", ACCENT)], background=[("active", PANEL)])
        style.configure("TSeparator", background=EDGE)

    def _layout(self) -> None:
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=24, pady=(16, 12))
        tk.Label(header, text=TITLE, font=("Segoe UI Semibold", 23), fg=TEXT, bg=BG).pack(anchor="w")
        tk.Label(header, text="Forma dos L invertidas con las manos para delimitar el efecto.",
                 font=("Segoe UI", 10), bg=BG, fg=MUTED).pack(anchor="w")

        content = tk.Frame(self.root, bg=BG)
        content.pack(fill="both", expand=True, padx=24, pady=(0, 16))
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)
        view = tk.Frame(content, bg=PREVIEW)
        view.grid(row=0, column=1, sticky="nsew", padx=(14, 0))
        tk.Label(view, textvariable=self.source_label, font=("Segoe UI Semibold", 10),
                 fg=MUTED, bg=PREVIEW, anchor="w").pack(fill="x", padx=14, pady=(10, 3))
        self.canvas = tk.Canvas(view, bg=PREVIEW, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.preview_box = self.canvas.create_rectangle(0, 0, 0, 0, outline=EDGE, dash=(4, 4))
        self.image_item = self.canvas.create_image(0, 0, anchor="center")
        self.placeholder = self.canvas.create_text(0, 0, text="Vista previa detenida",
                                                   font=("Segoe UI", 13), fill=MUTED)
        self.canvas.bind("<Configure>", self._center_preview)
        tk.Label(view, textvariable=self.status, font=("Segoe UI", 10), fg=TEXT, bg=PREVIEW,
                 wraplength=460, anchor="w", justify="left").pack(fill="x", padx=14, pady=(4, 10))

        rail = tk.Frame(content, bg=ACCENT, padx=1)
        rail.grid(row=0, column=0, sticky="nsew")
        sidebar = tk.Frame(rail, bg=PANEL, padx=14, pady=10)
        sidebar.pack(fill="both", expand=True)
        sidebar.columnconfigure((0, 1), weight=1, minsize=111)
        ttk.Label(sidebar, text="Fuente", font=("Segoe UI Semibold", 13)).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 9))
        self.start_button = ttk.Button(sidebar, text="Iniciar cámara", style="Primary.TButton", command=self.open_camera)
        self.start_button.grid(row=1, column=0, columnspan=2, sticky="ew")
        self.video_button = ttk.Button(sidebar, text="Abrir video…", command=self.open_video)
        self.video_button.grid(row=2, column=0, sticky="ew", padx=(0, 3), pady=(6, 0))
        self.stop_button = ttk.Button(sidebar, text="Detener", command=self.stop, state="disabled")
        self.stop_button.grid(row=2, column=1, sticky="ew", padx=(3, 0), pady=(6, 0))
        ttk.Label(sidebar, text="Número de cámara").grid(row=4, column=0, sticky="w", pady=(9, 2))
        ttk.Label(sidebar, text="Backend").grid(row=4, column=1, sticky="w", padx=(7, 0), pady=(9, 2))
        self.camera_input = ttk.Spinbox(sidebar, from_=0, to=99, textvariable=self.camera, width=4)
        self.camera_input.grid(row=5, column=0, sticky="ew")
        self.backend_input = ttk.Combobox(sidebar, textvariable=self.backend, values=self.backend_names, state="readonly", width=7)
        self.backend_input.grid(row=5, column=1, sticky="ew", padx=(7, 0))

        ttk.Separator(sidebar).grid(row=6, column=0, columnspan=2, sticky="ew", pady=10)
        ttk.Label(sidebar, text="Efecto", font=("Segoe UI Semibold", 13)).grid(row=7, column=0, columnspan=2, sticky="w")
        ttk.Combobox(sidebar, textvariable=self.effect, values=tuple(EFFECTS), state="readonly").grid(
            row=8, column=0, columnspan=2, sticky="ew", pady=(6, 8))
        ttk.Label(sidebar, textvariable=self.intensity_label).grid(row=9, column=0, columnspan=2, sticky="w")
        ttk.Scale(sidebar, from_=0, to=100, variable=self.intensity).grid(
            row=10, column=0, columnspan=2, sticky="ew", pady=(3, 8))
        ttk.Label(sidebar, text="Duración (s)").grid(row=11, column=0, sticky="w")
        self.duration_input = self._number_input(sidebar, self.duration, 60, row=11)
        self.option_label = ttk.Label(sidebar, text="Siluetas")
        self.option_label.grid(row=12, column=0, sticky="w", pady=(5, 0))
        self.trail_input = self._number_input(sidebar, self.silhouettes, MAX_SILHOUETTES, row=12)
        self.palette_input = ttk.Combobox(sidebar, textvariable=self.palette, values=("Neón", "Roja"), state="readonly", width=7)
        self.palette_input.grid(row=12, column=1, sticky="ew", padx=(7, 0))
        self.palette_input.grid_remove()
        self.cyber_panel = ttk.Frame(sidebar)
        self.cyber_panel.grid(row=13, column=0, columnspan=2, sticky="ew", pady=(5, 0))
        self.cyber_panel.columnconfigure(0, weight=1)
        for row, (label, value, choices) in enumerate((
            ("Pares de ojos", self.eye_echoes, tuple(str(i) for i in range(7))),
            ("Velocidad (×)", self.animation_speed, ("0.25", "0.5", "0.75", "1.0", "1.5", "2.0", "3.0")),
            ("Contornos (%)", self.contour_intensity, tuple(str(i) for i in range(0, 101, 10))),
            ("Estela ocular (s)", self.eye_trail_seconds, ("0.25", "0.5", "0.6", "1.0", "1.5", "2.0", "3.0", "4.0", "5.0")),
            ("Desplazamiento (%)", self.eye_displacement, tuple(str(i) for i in range(0, 151, 25))),
        )):
            ttk.Label(self.cyber_panel, text=label).grid(row=row, column=0, sticky="w", pady=2)
            ttk.Combobox(self.cyber_panel, textvariable=value, values=choices, state="readonly",
                         width=6).grid(row=row, column=1, sticky="e", pady=2)
        self.cyber_panel.grid_remove()
        self.sandevistan_panel = ttk.Frame(sidebar)
        self.sandevistan_panel.grid(row=13, column=0, columnspan=2, sticky="ew", pady=(5, 0))
        self.sandevistan_panel.columnconfigure(0, weight=1)
        for row, (label, value, choices) in enumerate((
            ("Velocidad siluetas (×)", self.silhouette_speed, ("0", "0.25", "0.5", "0.75", "1.0", "1.5", "2.0", "3.0")),
            ("Suavidad bordes (%)", self.silhouette_softness, tuple(str(i) for i in range(0, 101, 10))),
        )):
            ttk.Label(self.sandevistan_panel, text=label).grid(row=row, column=0, sticky="w", pady=2)
            ttk.Combobox(self.sandevistan_panel, textvariable=value, values=choices, state="readonly",
                         width=6).grid(row=row, column=1, sticky="e", pady=2)
        ttk.Label(sidebar, text="Se aplica al próximo cuadro", foreground=MUTED).grid(
            row=14, column=0, columnspan=2, sticky="w", pady=(4, 0))
        ttk.Checkbutton(sidebar, text="Mostrar puntos de las manos", variable=self.debug).grid(
            row=15, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.reset_button = ttk.Button(sidebar, text="Redefinir cuadro · R", state="disabled", command=self.clear_selection)
        self.reset_button.grid(row=16, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        for button in (self.start_button, self.video_button, self.stop_button, self.reset_button):
            animate_button(button, self.style, primary=button is self.start_button, animate=self.animate)

    def _number_input(self, parent, value, maximum: int, *, row: int):
        def valid(text):
            return text == "" or (text.isascii() and text.isdecimal() and len(text) <= 2
                                  and 1 <= int(text) <= maximum)

        validate = (self.root.register(valid), "%P")
        field = ttk.Spinbox(parent, from_=1, to=maximum, width=7,
                            validate="key", validatecommand=validate, textvariable=value)
        field.grid(row=row, column=1, sticky="ew", padx=(7, 0), pady=(4, 0))
        field.bind("<FocusOut>", self._restore_number_inputs)
        return field

    def _restore_number_inputs(self, _event=None) -> None:
        if not self.duration.get():
            self.duration.set(str(self._configured_seconds))
        if not self.silhouettes.get():
            self.silhouettes.set(str(self._configured_copies))

    def _center_preview(self, event) -> None:
        center = (event.width / 2, event.height / 2)
        self.canvas.coords(self.image_item, *center)
        self.canvas.coords(self.placeholder, *center)
        self.canvas.coords(self.preview_box, event.width * 0.19, event.height * 0.20,
                           event.width * 0.81, event.height * 0.80)

    def settings(self) -> Settings:
        self._configured_seconds = int(self.duration.get() or self._configured_seconds)
        self._configured_copies = int(self.silhouettes.get() or self._configured_copies)
        return Settings(EFFECTS[self.effect.get()], self.intensity.get() / 100,
                        self._configured_seconds, self.debug.get(), self._configured_copies, "roja" if self.palette.get() == "Roja" else "neon",
                        CyberOptions(int(self.eye_echoes.get()), float(self.animation_speed.get()),
                                     int(self.contour_intensity.get()) / 100,
                                     float(self.eye_trail_seconds.get()), int(self.eye_displacement.get()) / 100),
                        SandevistanOptions(float(self.silhouette_speed.get()), int(self.silhouette_softness.get()) / 100))

    def apply_settings(self, *_unused) -> None:
        self.intensity_label.set(f"Intensidad · {self.intensity.get():.0f} %")
        if self.effect.get() == "Cyberpsychosis":
            self.option_label.configure(text="Paleta")
            self.trail_input.grid_remove()
            self.palette_input.grid()
            self.sandevistan_panel.grid_remove()
            self.cyber_panel.grid()
            self.root.minsize(820, 815)
        else:
            self.option_label.configure(text="Siluetas")
            self.palette_input.grid_remove()
            self.cyber_panel.grid_remove()
            if self.effect.get() == "Sandevistan":
                self.sandevistan_panel.grid()
                self.root.minsize(820, 705)
            else:
                self.sandevistan_panel.grid_remove()
                self.root.minsize(820, 625)
            self.trail_input.grid()
            self.trail_input.configure(state="normal" if self.effect.get() == "Sandevistan" else "disabled")
        settings = self.settings()
        if self.session is not None:
            self.session.configure(settings)

    def open_camera(self) -> None:
        try:
            camera = int(self.camera.get())
            if not 0 <= camera <= 99:
                raise ValueError
        except ValueError:
            self.status.set("Indica un número de cámara entre 0 y 99.")
            return
        self.start(camera)

    def open_video(self) -> None:
        selected = filedialog.askopenfilename(
            parent=self.root, title="Abrir video",
            filetypes=[("Videos", "*.mp4 *.avi *.mov *.mkv *.webm *.m4v"), ("Todos los archivos", "*.*")],
        )
        if selected:
            self.start(Path(selected))

    def start(self, source: int | Path) -> None:
        if self.session is not None or self.closing:
            return
        self._restore_number_inputs()
        self._clear_preview()
        self.source_label.set(f"Cámara {source}" if isinstance(source, int) else source.name)
        self.session = PreviewSession(source, self.backend.get(), self.model, self.settings())
        self.session.thread.start()
        self._buttons(running=True)

    def _buttons(self, *, running: bool) -> None:
        source_state = "disabled" if running else "normal"
        self.start_button.configure(state=source_state)
        self.video_button.configure(state=source_state)
        self.stop_button.configure(state="normal" if running else "disabled")
        self.reset_button.configure(state="normal" if running else "disabled")
        self.camera_input.configure(state=source_state)
        self.backend_input.configure(state="disabled" if running else "readonly")

    def _show_frame(self, frame) -> None:
        import cv2

        height, width = frame.shape[:2]
        scale = min(self.canvas.winfo_width() / width, self.canvas.winfo_height() / height)
        size = (max(1, round(width * scale)), max(1, round(height * scale)))
        interpolation = cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR
        resized = cv2.resize(frame, size, interpolation=interpolation)
        ok, ppm = cv2.imencode(".ppm", resized)
        if ok:
            self.photo = tk.PhotoImage(master=self.root, data=ppm.tobytes(), format="PPM")
            self.canvas.itemconfigure(self.image_item, image=self.photo)
            self.canvas.itemconfigure(self.placeholder, state="hidden")
            self.canvas.itemconfigure(self.preview_box, state="hidden")

    def _clear_preview(self) -> None:
        self.canvas.itemconfigure(self.image_item, image="")
        self.canvas.itemconfigure(self.placeholder, state="normal")
        self.canvas.itemconfigure(self.preview_box, state="normal")
        self.photo = None

    def _poll(self) -> None:
        if self.session is not None:
            finished = not self.session.thread.is_alive()
            frame, message = self.session.take_latest()
            self.status.set(message)
            if frame is not None and not self.closing:
                self._show_frame(frame)
            if finished:
                self.session = None
                self._buttons(running=False)
        if self.closing and self.session is None:
            self.root.destroy()
            return
        self.root.after(25, self._poll)

    def stop(self) -> None:
        if self.session is not None:
            self.session.stop()
            self._clear_preview()
            self.stop_button.configure(state="disabled")

    def clear_selection(self, *_unused) -> None:
        if self.session is not None:
            self.session.clear_selection()

    def close(self) -> None:
        self.closing = True
        self.stop()


def main() -> int:
    root = tk.Tk()
    root.title(TITLE)
    root.geometry("1080x660")
    root.minsize(820, 625)
    StartupScreen(root, lambda: DesktopApp(root), animate=animations_enabled())
    root.mainloop()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
