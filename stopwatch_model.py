"""Stopwatch model built on top of CircularDoublyLinkedList."""

from __future__ import annotations

import time

from circular_doubly_linked_list import CircularDoublyLinkedList, Node


class StopwatchModel:
    """A stopwatch with second/minute rings backed by CircularDoublyLinkedList.

    Seconds and minutes are tracked via cyclic rings (0–59).  The
    centiseconds fraction is derived live from :func:`time.time` so it
    always reflects wall-clock sub-second precision without an extra ring.

    Typical usage::

        sw = StopwatchModel()
        sw.start()
        # … call sw.tick() once per second from your event loop …
        sw.pause()
        print(sw.elapsed_seconds, sw.elapsed_minutes)
        sw.reset()

    Attributes:
        _seconds_ring: 60-node ring for the seconds counter.
        _minutes_ring: 60-node ring for the minutes counter.
    """

    _SECONDS_MAX = 60
    _MINUTES_MAX = 60

    def __init__(self) -> None:
        self._seconds_ring: CircularDoublyLinkedList = (
            CircularDoublyLinkedList.build_range(0, self._SECONDS_MAX)
        )
        self._minutes_ring: CircularDoublyLinkedList = (
            CircularDoublyLinkedList.build_range(0, self._MINUTES_MAX)
        )

        self._sec_ptr: Node = self._seconds_ring.head  # type: ignore[assignment]
        self._min_ptr: Node = self._minutes_ring.head  # type: ignore[assignment]

        self._running: bool = False
        self._start_time: float | None = None   # wall-clock snapshot on start/resume
        self._elapsed_offset: float = 0.0       # accumulated seconds before last pause
        self._frozen_cs: int = 0                # centiseconds frozen at pause time

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def is_running(self) -> bool:
        """``True`` while the stopwatch is counting, ``False`` when paused."""
        return self._running

    @property
    def elapsed_seconds(self) -> int:
        """Seconds component of the elapsed time (0–59)."""
        return self._sec_ptr.data  # type: ignore[return-value]

    @property
    def elapsed_minutes(self) -> int:
        """Minutes component of the elapsed time (0–59).

        Note:
            The counter wraps silently at 59 → 0, mirroring a physical
            stopwatch that has no hours display.
        """
        return self._min_ptr.data  # type: ignore[return-value]

    @property
    def elapsed_centiseconds(self) -> int:
        """Live sub-second counter expressed as centiseconds (0–99).

        While running, computed from the fractional part of the total
        elapsed wall-clock time.  While paused, returns the value that
        was frozen at the moment :meth:`pause` was called so the display
        does not jump to 00.
        """
        if not self._running or self._start_time is None:
            return self._frozen_cs
        elapsed = self._elapsed_offset + (time.time() - self._start_time)
        return int(elapsed % 1 * 100)

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Start or resume the stopwatch.

        Has no effect if the stopwatch is already running.
        """
        if self._running:
            return
        self._running = True
        self._start_time = time.time()

    def pause(self) -> None:
        """Pause the stopwatch, freezing the current elapsed values.

        Saves the current centiseconds so the display holds its value
        instead of resetting to 00.  Has no effect if already paused.
        """
        if not self._running:
            return
        if self._start_time is not None:
            delta = time.time() - self._start_time
            self._elapsed_offset += delta
            self._frozen_cs = int(self._elapsed_offset % 1 * 100)
        self._running = False
        self._start_time = None

    def reset(self) -> None:
        """Stop the stopwatch and reset all counters to zero."""
        self._running = False
        self._start_time = None
        self._elapsed_offset = 0.0
        self._frozen_cs = 0
        self._sec_ptr = self._seconds_ring.head  # type: ignore[assignment]
        self._min_ptr = self._minutes_ring.head  # type: ignore[assignment]

    def tick(self) -> None:
        """Advance the stopwatch by one second.

        Intended to be called once per second by an external event loop
        or timer.  Silently ignored when the stopwatch is paused.

        Carry-over: when seconds wrap from 59 → 0, minutes advance by one.
        """
        if not self._running:
            return

        self._sec_ptr = self._sec_ptr.next  # type: ignore[assignment]
        if self._sec_ptr.data == 0:          # wrapped around → carry to minutes
            self._min_ptr = self._min_ptr.next  # type: ignore[assignment]

    # ------------------------------------------------------------------
    # Dunder helpers
    # ------------------------------------------------------------------

    def __repr__(self) -> str:
        state = "running" if self._running else "paused"
        return (
            f"StopwatchModel("
            f"{self.elapsed_minutes:02d}:{self.elapsed_seconds:02d}."
            f"{self.elapsed_centiseconds:02d}, {state})"
        )

    def __str__(self) -> str:
        return (
            f"{self.elapsed_minutes:02d}:{self.elapsed_seconds:02d}."
            f"{self.elapsed_centiseconds:02d}"
        )
