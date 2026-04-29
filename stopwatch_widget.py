"""Stopwatch widget: tkinter UI backed by StopwatchModel."""

from __future__ import annotations

import time
import tkinter as tk
from tkinter import font as tkfont

from stopwatch_model import StopwatchModel

# ---------------------------------------------------------------------------
# Colour palette
# ---------------------------------------------------------------------------
_BG       = "#e8e8e8"
_BG_PANEL = "#ffffff"
_FG       = "#000000"
_FG_DIM   = "#444444"
_BORDER   = "#999999"

_BTN_START_BG  = "#145228"
_BTN_START_FG  = "#000000"
_BTN_START_H   = "#0d3a1c"

_BTN_PAUSE_BG  = "#8a3d00"
_BTN_PAUSE_FG  = "#000000"
_BTN_PAUSE_H   = "#6b2f00"

_BTN_RESET_BG  = "#8a0000"
_BTN_RESET_FG  = "#000000"
_BTN_RESET_H   = "#6b0000"


class StopwatchWidget(tk.Frame):
    """Stopwatch panel showing MM:SS:cs and three control buttons.

    Args:
        parent: Parent tkinter widget.
        model: :class:`StopwatchModel` instance that owns the logic.
    """

    _REFRESH_MS = 50

    def __init__(self, parent: tk.Widget, model: StopwatchModel) -> None:
        super().__init__(parent, bg=_BG)
        self._model          = model
        self._time_var       = tk.StringVar(value="00:00:00")
        self._after_id: str | None = None
        self._last_tick_time: float | None = None
        self._build_ui()

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def update_display(self) -> None:
        """Refresh the time label from the current model state."""
        mm = self._model.elapsed_minutes
        ss = self._model.elapsed_seconds
        cs = self._model.elapsed_centiseconds
        self._time_var.set(f"{mm:02d}:{ss:02d}:{cs:02d}")

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        self._build_title()
        self._build_display()
        self._build_buttons()

    def _build_title(self) -> None:
        title_font = tkfont.Font(family="Helvetica", size=10, weight="bold")
        tk.Label(
            self, text="CRONOMETRO",
            font=title_font, fg=_FG_DIM, bg=_BG,
        ).pack(pady=(8, 4))

    def _build_display(self) -> None:
        display_font = tkfont.Font(family="Courier", size=32, weight="bold")
        legend_font  = tkfont.Font(family="Helvetica", size=8)

        panel = tk.Frame(self, bg=_BG_PANEL, relief=tk.FLAT,
                         highlightbackground=_BORDER, highlightthickness=1)
        panel.pack(padx=20, pady=2, fill=tk.X)

        tk.Label(
            panel, textvariable=self._time_var,
            font=display_font, fg=_FG, bg=_BG_PANEL,
            padx=12, pady=8,
        ).pack()

        tk.Label(
            panel, text="min      seg      cs",
            font=legend_font, fg=_FG_DIM, bg=_BG_PANEL,
        ).pack(pady=(0, 6))

    def _build_buttons(self) -> None:
        btn_font = tkfont.Font(family="Helvetica", size=10, weight="bold")
        row = tk.Frame(self, bg=_BG)
        row.pack(pady=(6, 10), padx=20, fill=tk.X)

        specs = [
            ("Iniciar",   _BTN_START_BG, _BTN_START_FG, _BTN_START_H, self._on_start),
            ("Pausar",    _BTN_PAUSE_BG, _BTN_PAUSE_FG, _BTN_PAUSE_H, self._on_pause),
            ("Reiniciar", _BTN_RESET_BG, _BTN_RESET_FG, _BTN_RESET_H, self._on_reset),
        ]

        for col, (label, bg, fg, bg_h, cmd) in enumerate(specs):
            btn = tk.Button(
                row, text=label,
                font=btn_font, fg=fg,
                bg=bg, activeforeground=fg, activebackground=bg_h,
                relief=tk.FLAT, bd=0,
                padx=8, pady=7,
                cursor="hand2", command=cmd,
            )
            btn.grid(row=0, column=col, padx=3, sticky="ew")
            row.columnconfigure(col, weight=1)
            btn.bind("<Enter>", lambda e, b=btn, c=bg_h: b.config(bg=c))
            btn.bind("<Leave>", lambda e, b=btn, c=bg:   b.config(bg=c))

    # ------------------------------------------------------------------
    # Button callbacks
    # ------------------------------------------------------------------

    def _on_start(self) -> None:
        self._model.start()
        self._last_tick_time = time.time()
        self._schedule_refresh()

    def _on_pause(self) -> None:
        self._model.pause()
        self._cancel_refresh()
        self._last_tick_time = None
        self.update_display()

    def _on_reset(self) -> None:
        self._model.reset()
        self._cancel_refresh()
        self._last_tick_time = None
        self.update_display()

    # ------------------------------------------------------------------
    # Refresh loop
    # ------------------------------------------------------------------

    def _schedule_refresh(self) -> None:
        if self._after_id is None:
            self._after_id = self.after(self._REFRESH_MS, self._tick_and_refresh)

    def _cancel_refresh(self) -> None:
        if self._after_id is not None:
            self.after_cancel(self._after_id)
            self._after_id = None

    def _tick_and_refresh(self) -> None:
        self._after_id = None
        if not self._model.is_running:
            return
        now = time.time()
        if self._last_tick_time is not None and now - self._last_tick_time >= 1.0:
            self._model.tick()
            self._last_tick_time += 1.0
        self.update_display()
        self._schedule_refresh()
