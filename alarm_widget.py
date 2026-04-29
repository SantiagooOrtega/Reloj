"""Alarm widget: tkinter UI backed by AlarmModel."""

from __future__ import annotations

import subprocess
import threading
import tkinter as tk
from tkinter import font as tkfont

from alarm_model import AlarmModel

# ---------------------------------------------------------------------------
# Colour palette
# ---------------------------------------------------------------------------
_BG            = "#e8e8e8"
_BG_PANEL      = "#ffffff"
_FG            = "#000000"
_FG_DIM        = "#444444"
_BORDER        = "#999999"

_BTN_ARM_BG    = "#145228"
_BTN_ARM_FG    = "#000000"
_BTN_ARM_H     = "#0d3a1c"

_BTN_DISARM_BG = "#8a3d00"
_BTN_DISARM_FG = "#000000"
_BTN_DISARM_H  = "#6b2f00"

_BTN_DISMISS_BG = "#8a0000"
_BTN_DISMISS_FG = "#000000"
_BTN_DISMISS_H  = "#6b0000"

_ALERT_BG      = "#ffecec"
_ALERT_FG      = "#cc0000"
_ALERT_BOR     = "#cc0000"

# macOS system sound played when the alarm fires
_ALARM_SOUND   = "/System/Library/Sounds/Glass.aiff"
_ALARM_REPEATS = 3   # number of times the sound plays


class AlarmWidget(tk.Frame):
    """Alarm panel with HH:MM AM/PM spinboxes, arm/disarm button, and alert.

    When the alarm fires it plays a system ringtone (macOS ``afplay``) in a
    background thread and shows a flashing banner with a dedicated
    "Apagar alarma" dismiss button.

    Args:
        parent: Parent tkinter widget.
        model: :class:`AlarmModel` instance that owns the logic.
    """

    _FLASH_MS    = 400
    _FLASH_COUNT = 20   # 20 × 400 ms = 8 s of flashing

    def __init__(self, parent: tk.Widget, model: AlarmModel) -> None:
        super().__init__(parent, bg=_BG)
        self._model        = model
        self._flashing     = False
        self._flash_count  = 0
        self._flash_id: str | None = None
        self._sound_proc: subprocess.Popen | None = None  # type: ignore[type-arg]
        self._build_ui()

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def check_alarm(self) -> None:
        """Poll the model and trigger the alert + sound if the alarm fires.

        Should be called once per second from the main application loop.
        """
        if self._model.check():
            self._start_alert()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        self._build_title()
        self._build_time_picker()
        self._build_arm_button()
        self._build_alert_banner()

    def _build_title(self) -> None:
        title_font = tkfont.Font(family="Helvetica", size=10, weight="bold")
        tk.Label(
            self, text="ALARMA",
            font=title_font, fg=_FG_DIM, bg=_BG,
        ).pack(pady=(6, 2))

    def _build_time_picker(self) -> None:
        """Render the HH : MM AM/PM picker inside a white panel."""
        spin_font  = tkfont.Font(family="Courier", size=20, weight="bold")
        ampm_font  = tkfont.Font(family="Helvetica", size=10, weight="bold")
        label_font = tkfont.Font(family="Helvetica", size=8)

        panel = tk.Frame(self, bg=_BG_PANEL, relief=tk.FLAT,
                         highlightbackground=_BORDER, highlightthickness=1)
        panel.pack(padx=20, pady=2, fill=tk.X)

        inner = tk.Frame(panel, bg=_BG_PANEL)
        inner.pack(pady=6)

        self._hour_var = tk.StringVar(value="07")
        tk.Spinbox(
            inner, from_=1, to=12,
            textvariable=self._hour_var,
            width=3, font=spin_font,
            fg=_FG, bg=_BG_PANEL, buttonbackground=_BG_PANEL,
            relief=tk.FLAT, bd=0, justify=tk.CENTER,
            format="%02.0f", wrap=True,
        ).grid(row=0, column=0, padx=(6, 0))

        tk.Label(inner, text=":", font=spin_font, fg=_FG, bg=_BG_PANEL
                 ).grid(row=0, column=1, padx=2)

        self._minute_var = tk.StringVar(value="00")
        tk.Spinbox(
            inner, from_=0, to=59,
            textvariable=self._minute_var,
            width=3, font=spin_font,
            fg=_FG, bg=_BG_PANEL, buttonbackground=_BG_PANEL,
            relief=tk.FLAT, bd=0, justify=tk.CENTER,
            format="%02.0f", wrap=True,
        ).grid(row=0, column=2, padx=(2, 4))

        self._ampm_var = tk.StringVar(value="AM")
        self._ampm_btn = tk.Button(
            inner, textvariable=self._ampm_var,
            font=ampm_font, fg=_FG, bg=_BG_PANEL,
            activeforeground=_FG, activebackground=_BORDER,
            relief=tk.SOLID, bd=1, padx=5, pady=2,
            cursor="hand2", command=self._toggle_ampm,
        )
        self._ampm_btn.grid(row=0, column=3, padx=(2, 6))

        tk.Label(panel, text="hora        min",
                 font=label_font, fg=_FG_DIM, bg=_BG_PANEL,
                 ).pack(pady=(0, 4))

    def _build_arm_button(self) -> None:
        """Render the arm/disarm toggle button."""
        btn_font = tkfont.Font(family="Helvetica", size=10, weight="bold")
        row = tk.Frame(self, bg=_BG)
        row.pack(pady=(4, 8), padx=20, fill=tk.X)

        self._arm_btn = tk.Button(
            row, text="Activar alarma",
            font=btn_font,
            fg=_BTN_ARM_FG, bg=_BTN_ARM_BG,
            activeforeground=_BTN_ARM_FG, activebackground=_BTN_ARM_H,
            relief=tk.FLAT, bd=0, pady=7, cursor="hand2",
            command=self._on_toggle_arm,
        )
        self._arm_btn.pack(fill=tk.X)
        self._arm_btn.bind("<Enter>", lambda e: self._arm_btn.config(
            bg=_BTN_ARM_H if not self._model.is_armed else _BTN_DISARM_H))
        self._arm_btn.bind("<Leave>", lambda e: self._arm_btn.config(
            bg=_BTN_ARM_BG if not self._model.is_armed else _BTN_DISARM_BG))

    def _build_alert_banner(self) -> None:
        """Build the hidden alert banner + dismiss button (shown on firing)."""
        alert_font   = tkfont.Font(family="Helvetica", size=12, weight="bold")
        dismiss_font = tkfont.Font(family="Helvetica", size=10, weight="bold")

        # Container frame — hidden until alarm fires
        self._alert_frame = tk.Frame(self, bg=_ALERT_BG,
                                     highlightbackground=_ALERT_BOR,
                                     highlightthickness=1)

        self._alert_label = tk.Label(
            self._alert_frame,
            text="  Alarma activada!  ",
            font=alert_font, fg=_ALERT_FG, bg=_ALERT_BG,
            pady=6,
        )
        self._alert_label.pack()

        self._dismiss_btn = tk.Button(
            self._alert_frame,
            text="Apagar alarma",
            font=dismiss_font,
            fg=_BTN_DISMISS_FG, bg=_BTN_DISMISS_BG,
            activeforeground=_BTN_DISMISS_FG, activebackground=_BTN_DISMISS_H,
            relief=tk.FLAT, bd=0, pady=5, cursor="hand2",
            command=self._on_dismiss,
        )
        self._dismiss_btn.pack(fill=tk.X, padx=12, pady=(0, 8))

    # ------------------------------------------------------------------
    # Button callbacks
    # ------------------------------------------------------------------

    def _toggle_ampm(self) -> None:
        """Toggle the AM/PM selector between AM and PM."""
        self._ampm_var.set("PM" if self._ampm_var.get() == "AM" else "AM")

    def _on_toggle_arm(self) -> None:
        """Toggle the alarm between armed and disarmed states."""
        if self._model.is_armed:
            self._model.disarm()
            self._set_button_state(armed=False)
            self._hide_alert()
        else:
            try:
                hour   = int(float(self._hour_var.get()))
                minute = int(float(self._minute_var.get()))
                ampm   = self._ampm_var.get()
                self._model.set(hour, minute, ampm)
                self._model.arm()
                self._set_button_state(armed=True)
            except ValueError:
                pass

    def _on_dismiss(self) -> None:
        """Stop the sound and hide the alert banner."""
        self._stop_sound()
        self._hide_alert()
        self._set_button_state(armed=False)

    # ------------------------------------------------------------------
    # Sound helpers
    # ------------------------------------------------------------------

    def _play_sound(self) -> None:
        """Play the alarm ringtone *_ALARM_REPEATS* times in a daemon thread."""
        def _run() -> None:
            for _ in range(_ALARM_REPEATS):
                if self._sound_proc is not None and self._sound_proc.poll() is None:
                    break  # stopped externally
                try:
                    self._sound_proc = subprocess.Popen(
                        ["afplay", _ALARM_SOUND],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    self._sound_proc.wait()
                except FileNotFoundError:
                    break  # afplay not available; skip silently

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()

    def _stop_sound(self) -> None:
        """Terminate the afplay process if it is still running."""
        if self._sound_proc is not None and self._sound_proc.poll() is None:
            self._sound_proc.terminate()
        self._sound_proc = None

    # ------------------------------------------------------------------
    # Visual state helpers
    # ------------------------------------------------------------------

    def _set_button_state(self, *, armed: bool) -> None:
        """Update the arm button label and colour."""
        if armed:
            self._arm_btn.config(
                text="Desactivar alarma",
                fg=_BTN_DISARM_FG, bg=_BTN_DISARM_BG,
                activebackground=_BTN_DISARM_H,
            )
        else:
            self._arm_btn.config(
                text="Activar alarma",
                fg=_BTN_ARM_FG, bg=_BTN_ARM_BG,
                activebackground=_BTN_ARM_H,
            )

    def _start_alert(self) -> None:
        """Show the alert banner, start flashing, and play the ringtone."""
        if self._flashing:
            return
        self._flashing    = True
        self._flash_count = 0
        self._set_button_state(armed=False)
        self._alert_frame.pack(fill=tk.X, padx=20, pady=(0, 8))
        self._play_sound()
        self._flash()

    def _flash(self) -> None:
        """Toggle the alert banner background for one flash step."""
        if self._flash_count >= self._FLASH_COUNT:
            self._flashing = False
            return
        current = self._alert_frame.cget("bg")
        next_bg = "#ffffff" if current == _ALERT_BG else _ALERT_BG
        self._alert_frame.config(bg=next_bg)
        self._alert_label.config(bg=next_bg)
        self._flash_count += 1
        self._flash_id = self.after(self._FLASH_MS, self._flash)

    def _hide_alert(self) -> None:
        """Hide the alert banner and cancel any pending flash."""
        if self._flash_id is not None:
            self.after_cancel(self._flash_id)
            self._flash_id = None
        self._flashing = False
        self._alert_frame.pack_forget()
