"""Analog clock face renderer on a tkinter Canvas.

Includes a chronograph-style sub-dial at the 9 o'clock position that
displays the stopwatch seconds (0-60) as a small analog ring, clear of
all hour numerals.
"""

from __future__ import annotations

import math
import tkinter as tk

# ---------------------------------------------------------------------------
# Colour palette  (crisp black & white)
# ---------------------------------------------------------------------------
_CANVAS_BG   = "#f0f0f0"
_FACE_BG     = "#ffffff"
_BEZEL       = "#000000"
_TICK_MAJOR  = "#000000"
_TICK_MINOR  = "#888888"
_NUMBERS     = "#000000"
_HAND_HOUR   = "#000000"
_HAND_MIN    = "#000000"
_HAND_SEC    = "#cc0000"
_CENTER      = "#cc0000"

# Sub-dial (chronograph seconds ring)
_SUB_BG      = "#f0f0f0"
_SUB_BORDER  = "#000000"
_SUB_TICK    = "#555555"
_SUB_HAND    = "#cc0000"
_SUB_CENTER  = "#000000"
_SUB_LABEL   = "#000000"


class AnalogClockCanvas:
    """Renders a minimalist black-on-white analog clock with a chronograph sub-dial.

    The main face shows hours, minutes, and seconds.  A small sub-dial
    positioned at the 6 o'clock area displays the stopwatch elapsed
    seconds (0-60) as an analog sweep hand.

    Static face elements are drawn once via :meth:`draw_face`.
    Hands and the sub-dial sweep are redrawn every tick via
    :meth:`draw_hands`.

    Args:
        canvas: Target tkinter Canvas widget.
        cx: X coordinate of the clock centre.
        cy: Y coordinate of the clock centre.
        radius: Outer radius of the clock in pixels.
    """

    _HAND_TAG    = "hand"
    _SUBDIAL_TAG = "subdial_hand"

    def __init__(self, canvas: tk.Canvas, cx: float, cy: float, radius: float) -> None:
        self._canvas = canvas
        self._cx     = cx
        self._cy     = cy
        self._r      = radius

        # Sub-dial geometry: placed at the 3 o'clock inner zone (right of centre).
        # No hour numeral sits in this inner area, so it stays fully clear.
        # Radius reduced to 18% of main for a compact look.
        self._sub_r  = self._r * 0.18
        self._sub_cx = self._cx + self._r * 0.38
        self._sub_cy = self._cy

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def draw_face(self) -> None:
        """Draw the complete static clock face including the sub-dial ring."""
        self._draw_bezel()
        self._draw_inner_face()
        self._draw_tick_marks()
        self._draw_hour_numbers()
        self._draw_subdial_face()
        self._draw_center_dot()

    def draw_hands(self, hours: int, minutes: int, seconds: float,
                   sw_seconds: float = 0.0) -> None:
        """Redraw all hands and the sub-dial sweep.

        Args:
            hours: Current hour (0-23).
            minutes: Current minute (0-59).
            seconds: Current second with sub-second fraction (0-59.99).
            sw_seconds: Stopwatch elapsed seconds (0-59.99) for the sub-dial.
        """
        self._canvas.delete(self._HAND_TAG)
        self._canvas.delete(self._SUBDIAL_TAG)

        # Main clock hands
        sec_angle  = seconds * 6.0
        min_angle  = minutes * 6.0 + seconds * 0.1
        hour_angle = (hours % 12) * 30.0 + minutes * 0.5

        self._draw_hand(hour_angle,        length=0.50, width=5,
                        color=_HAND_HOUR, tag=self._HAND_TAG)
        self._draw_hand(min_angle,         length=0.72, width=3,
                        color=_HAND_MIN,  tag=self._HAND_TAG)
        self._draw_hand(sec_angle,         length=0.84, width=1,
                        color=_HAND_SEC,  tag=self._HAND_TAG)
        self._draw_hand(sec_angle + 180.0, length=0.15, width=1,
                        color=_HAND_SEC,  tag=self._HAND_TAG)

        # Main centre cap
        cap_r = self._r * 0.032
        self._canvas.create_oval(
            self._cx - cap_r, self._cy - cap_r,
            self._cx + cap_r, self._cy + cap_r,
            fill=_CENTER, outline="",
            tags=self._HAND_TAG,
        )

        # Sub-dial sweep hand
        self._draw_subdial_hand(sw_seconds)

    # ------------------------------------------------------------------
    # Private face helpers
    # ------------------------------------------------------------------

    def _draw_bezel(self) -> None:
        """Draw the outer black bezel ring."""
        r = self._r
        self._canvas.create_oval(
            self._cx - r, self._cy - r,
            self._cx + r, self._cy + r,
            fill=_BEZEL, outline="",
        )

    def _draw_inner_face(self) -> None:
        """Draw the white inner face."""
        r = self._r * 0.93
        self._canvas.create_oval(
            self._cx - r, self._cy - r,
            self._cx + r, self._cy + r,
            fill=_FACE_BG, outline="",
        )

    def _draw_tick_marks(self) -> None:
        """Draw 60 tick marks; every 5th is a longer black major mark."""
        for i in range(60):
            angle_rad = math.radians(i * 6 - 90)
            is_major  = (i % 5 == 0)
            outer     = self._r * 0.90
            inner     = self._r * (0.78 if is_major else 0.85)
            width     = 2 if is_major else 1
            color     = _TICK_MAJOR if is_major else _TICK_MINOR

            x1 = self._cx + outer * math.cos(angle_rad)
            y1 = self._cy + outer * math.sin(angle_rad)
            x2 = self._cx + inner * math.cos(angle_rad)
            y2 = self._cy + inner * math.sin(angle_rad)
            self._canvas.create_line(x1, y1, x2, y2, fill=color, width=width,
                                     capstyle=tk.ROUND)

    def _draw_hour_numbers(self) -> None:
        """Draw hour numerals 1-12 around the face."""
        font_size = max(9, int(self._r * 0.12))
        font      = ("Helvetica", font_size, "bold")
        label_r   = self._r * 0.63

        for hour in range(1, 13):
            angle_rad = math.radians(hour * 30 - 90)
            x = self._cx + label_r * math.cos(angle_rad)
            y = self._cy + label_r * math.sin(angle_rad)
            self._canvas.create_text(
                x, y, text=str(hour),
                fill=_NUMBERS, font=font, anchor=tk.CENTER,
            )

    def _draw_center_dot(self) -> None:
        """Draw the small black centre dot (below the hands layer)."""
        cap_r = self._r * 0.030
        self._canvas.create_oval(
            self._cx - cap_r, self._cy - cap_r,
            self._cx + cap_r, self._cy + cap_r,
            fill=_TICK_MAJOR, outline="",
        )

    # ------------------------------------------------------------------
    # Sub-dial helpers
    # ------------------------------------------------------------------

    def _draw_subdial_face(self) -> None:
        """Draw the static chronograph sub-dial ring at the 6 o'clock position."""
        sr = self._sub_r
        sx = self._sub_cx
        sy = self._sub_cy

        # Background circle
        self._canvas.create_oval(
            sx - sr, sy - sr, sx + sr, sy + sr,
            fill=_SUB_BG, outline=_SUB_BORDER, width=1,
        )

        # 12 tick marks (every 5 seconds)
        for i in range(12):
            angle_rad = math.radians(i * 30 - 90)
            outer = sr * 0.92
            inner = sr * 0.76
            x1 = sx + outer * math.cos(angle_rad)
            y1 = sy + outer * math.sin(angle_rad)
            x2 = sx + inner * math.cos(angle_rad)
            y2 = sy + inner * math.sin(angle_rad)
            self._canvas.create_line(x1, y1, x2, y2,
                                     fill=_SUB_TICK, width=1, capstyle=tk.ROUND)

        # Labels: 15, 30, 45, 60
        label_font = ("Helvetica", max(5, int(sr * 0.28)))
        label_r    = sr * 0.55
        for val, angle in ((60, -90), (15, 0), (30, 90), (45, 180)):
            angle_rad = math.radians(angle)
            x = sx + label_r * math.cos(angle_rad)
            y = sy + label_r * math.sin(angle_rad)
            self._canvas.create_text(
                x, y, text=str(val),
                fill=_SUB_LABEL, font=label_font, anchor=tk.CENTER,
            )

        # Centre dot
        self._canvas.create_oval(
            sx - 2, sy - 2, sx + 2, sy + 2,
            fill=_SUB_CENTER, outline="",
        )

    def _draw_subdial_hand(self, sw_seconds: float) -> None:
        """Draw the sub-dial sweep hand for *sw_seconds* (0-59.99).

        Args:
            sw_seconds: Stopwatch elapsed seconds with sub-second fraction.
        """
        angle_deg = sw_seconds * 6.0          # 360° / 60 s = 6° per second
        angle_rad = math.radians(angle_deg - 90)
        sr        = self._sub_r
        sx        = self._sub_cx
        sy        = self._sub_cy
        length    = sr * 0.80

        end_x = sx + length * math.cos(angle_rad)
        end_y = sy + length * math.sin(angle_rad)

        self._canvas.create_line(
            sx, sy, end_x, end_y,
            fill=_SUB_HAND, width=1, capstyle=tk.ROUND,
            tags=self._SUBDIAL_TAG,
        )

        # Sub-dial centre cap
        self._canvas.create_oval(
            sx - 2, sy - 2, sx + 2, sy + 2,
            fill=_SUB_CENTER, outline="",
            tags=self._SUBDIAL_TAG,
        )

    # ------------------------------------------------------------------
    # Private hand helper
    # ------------------------------------------------------------------

    def _draw_hand(self, angle_deg: float, length: float, width: int,
                   color: str, tag: str) -> None:
        """Draw a single clock hand from the centre toward *angle_deg*."""
        angle_rad = math.radians(angle_deg - 90)
        end_x = self._cx + self._r * length * math.cos(angle_rad)
        end_y = self._cy + self._r * length * math.sin(angle_rad)
        self._canvas.create_line(
            self._cx, self._cy, end_x, end_y,
            fill=color, width=width, capstyle=tk.ROUND, tags=tag,
        )
