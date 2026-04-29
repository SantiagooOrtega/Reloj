"""Main application: wires together all models and widgets."""

from __future__ import annotations

import time
import tkinter as tk
from tkinter import font as tkfont

from alarm_model import AlarmModel
from alarm_widget import AlarmWidget
from analog_clock_canvas import AnalogClockCanvas
from clock_model import ClockModel
from stopwatch_model import StopwatchModel
from stopwatch_widget import StopwatchWidget

# ---------------------------------------------------------------------------
# Colour palette
# ---------------------------------------------------------------------------
_BG      = "#e8e8e8"
_FG      = "#000000"
_FG_DIM  = "#444444"
_BORDER  = "#aaaaaa"

# ---------------------------------------------------------------------------
# Spanish locale tables (display-only)
# ---------------------------------------------------------------------------
_DAYS_ES: list[str] = [
    "Lunes", "Martes", "Miercoles", "Jueves",
    "Viernes", "Sabado", "Domingo",
]
_MONTHS_ES: list[str] = [
    "", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]


class ClockApplication:
    """Main window integrating the analog clock, stopwatch, and alarm.

    Args:
        root: Root tkinter window.
    """

    _WIN_W   = 360
    _WIN_H   = 820
    _CLOCK_R = 138
    _TICK_MS = 50

    def __init__(self, root: tk.Tk) -> None:
        self._root            = root
        self._clock_model     = ClockModel()
        self._stopwatch_model = StopwatchModel()
        self._alarm_model     = AlarmModel(self._clock_model)
        self._last_second     = -1

        self._configure_window()
        self._build_ui()
        self._clock_model.sync_to_system()
        self._tick()

    # ------------------------------------------------------------------
    # Window configuration
    # ------------------------------------------------------------------

    def _configure_window(self) -> None:
        """Set the window title, size, background, and centre it on screen."""
        self._root.title("Reloj")
        self._root.configure(bg=_BG)
        self._root.resizable(True, True)

        sw = self._root.winfo_screenwidth()
        sh = self._root.winfo_screenheight()
        x  = (sw - self._WIN_W) // 2
        y  = (sh - self._WIN_H) // 2
        self._root.geometry(f"{self._WIN_W}x{self._WIN_H}+{x}+{y}")

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        """Build and pack all UI sections top to bottom."""
        self._build_clock_canvas()
        self._build_digital_time()
        self._build_date_label()
        self._build_separator()
        self._build_stopwatch()
        self._build_separator()
        self._build_alarm()

    def _build_clock_canvas(self) -> None:
        """Create the Canvas and draw the static clock face."""
        canvas_w = self._WIN_W
        canvas_h = self._WIN_W - 30

        self._canvas = tk.Canvas(
            self._root,
            width=canvas_w, height=canvas_h,
            bg=_BG, highlightthickness=0,
        )
        self._canvas.pack()

        self._analog = AnalogClockCanvas(
            self._canvas,
            cx=canvas_w // 2,
            cy=canvas_h // 2,
            radius=self._CLOCK_R,
        )
        self._analog.draw_face()

    def _build_digital_time(self) -> None:
        """Render the digital HH:MM:SS AM/PM label."""
        self._digital_var = tk.StringVar(value="12:00:00 AM")
        digital_font = tkfont.Font(family="Courier", size=20, weight="bold")
        tk.Label(
            self._root,
            textvariable=self._digital_var,
            font=digital_font, fg=_FG, bg=_BG,
        ).pack(pady=(0, 2))

    def _build_date_label(self) -> None:
        """Render the Spanish date label."""
        self._date_var = tk.StringVar(value="")
        date_font = tkfont.Font(family="Helvetica", size=9)
        tk.Label(
            self._root,
            textvariable=self._date_var,
            font=date_font, fg=_FG_DIM, bg=_BG,
        ).pack(pady=(0, 6))

    def _build_separator(self) -> None:
        """Render a 1 px separator line."""
        tk.Frame(self._root, height=1, bg=_BORDER).pack(
            fill=tk.X, padx=20, pady=(0, 2)
        )

    def _build_stopwatch(self) -> None:
        """Embed the StopwatchWidget."""
        self._sw_widget = StopwatchWidget(self._root, self._stopwatch_model)
        self._sw_widget.pack(fill=tk.X, padx=12, pady=(2, 4))

    def _build_alarm(self) -> None:
        """Embed the AlarmWidget."""
        self._alarm_widget = AlarmWidget(self._root, self._alarm_model)
        self._alarm_widget.pack(fill=tk.X, padx=12, pady=(2, 10))

    # ------------------------------------------------------------------
    # Main tick loop
    # ------------------------------------------------------------------

    def _tick(self) -> None:
        """Main 50 ms loop: sync the clock model and refresh all displays."""
        now       = time.localtime()
        now_float = time.time()

        if now.tm_sec != self._last_second:
            self._last_second = now.tm_sec
            self._clock_model.sync_to_system()
            self._refresh_digital_time(now)
            self._refresh_date(now)
            self._alarm_widget.check_alarm()

        frac_seconds = now.tm_sec + (now_float % 1)

        # Stopwatch elapsed seconds with sub-second fraction for the sub-dial
        sw_elapsed = (
            self._stopwatch_model.elapsed_minutes * 60
            + self._stopwatch_model.elapsed_seconds
            + self._stopwatch_model.elapsed_centiseconds / 100.0
        ) % 60.0

        self._analog.draw_hands(
            self._clock_model.hours,
            self._clock_model.minutes,
            frac_seconds,
            sw_seconds=sw_elapsed,
        )

        self._root.after(self._TICK_MS, self._tick)

    # ------------------------------------------------------------------
    # Display refresh helpers
    # ------------------------------------------------------------------

    def _refresh_digital_time(self, now: time.struct_time) -> None:
        """Update the digital time label in 12-hour AM/PM format."""
        h12  = now.tm_hour % 12 or 12
        ampm = "AM" if now.tm_hour < 12 else "PM"
        self._digital_var.set(f"{h12:02d}:{now.tm_min:02d}:{now.tm_sec:02d} {ampm}")

    def _refresh_date(self, now: time.struct_time) -> None:
        """Update the date label with the full Spanish date string."""
        day   = _DAYS_ES[now.tm_wday]
        month = _MONTHS_ES[now.tm_mon]
        self._date_var.set(f"{day}, {now.tm_mday} de {month} de {now.tm_year}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    root = tk.Tk()
    ClockApplication(root)
    root.mainloop()
