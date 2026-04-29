"""Clock model built on top of CircularDoublyLinkedList."""

from __future__ import annotations

import time

from circular_doubly_linked_list import CircularDoublyLinkedList, Node


class TimeUnit:
    """A cyclic counter backed by a :class:`CircularDoublyLinkedList`.

    The ring contains consecutive integers built with
    :meth:`CircularDoublyLinkedList.build_range`.  A single internal
    pointer tracks the *current* position; calling :meth:`tick` advances
    it one step forward and signals whether the counter wrapped around.

    Args:
        start: First value of the range (inclusive).
        end_exclusive: Upper bound of the range (exclusive).

    Example::

        seconds = TimeUnit(0, 60)   # ring: 0 → 1 → … → 59 → 0
        wrapped = seconds.tick()    # False (moved 0 → 1)
    """

    def __init__(self, start: int, end_exclusive: int) -> None:
        self._ring: CircularDoublyLinkedList = CircularDoublyLinkedList.build_range(
            start, end_exclusive
        )
        self._start: int = start
        self._current: Node = self._ring.head  # type: ignore[assignment]

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def value(self) -> int:
        """Current integer value of this time unit."""
        return self._current.data  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def tick(self) -> bool:
        """Advance the pointer one step forward.

        Returns:
            ``True`` if the counter just wrapped around to its starting
            value (i.e. a carry-over occurred), ``False`` otherwise.
        """
        self._current = self._current.next  # type: ignore[assignment]
        return self._current.data == self._start

    def set_value(self, value: int) -> None:
        """Move the pointer to the node that holds *value*.

        Args:
            value: Target value; must exist in the ring.

        Raises:
            ValueError: If *value* is not present in the ring.
        """
        node = self._ring.find_node(value)
        if node is None:
            raise ValueError(
                f"Value {value!r} is not in the ring "
                f"[{self._start}, {self._start + len(self._ring)})."
            )
        self._current = node

    def reset(self) -> None:
        """Reset the pointer back to the starting value of the ring."""
        self.set_value(self._start)

    def __repr__(self) -> str:
        return f"TimeUnit(value={self.value}, range=[{self._start}, {self._start + len(self._ring)}))"


class ClockModel:
    """A simple HH:MM:SS clock driven by a :class:`TimeUnit` per field.

    Internally uses three independent rings:

    * seconds — 0 to 59
    * minutes — 0 to 59
    * hours   — 0 to 23

    Calling :meth:`tick` advances seconds by one step and propagates
    carry-overs to minutes and then to hours, exactly like a real clock.

    Example::

        clock = ClockModel()
        clock.sync_to_system()
        clock.tick()
        print(clock)   # HH:MM:SS
    """

    def __init__(self) -> None:
        self._seconds = TimeUnit(0, 60)
        self._minutes = TimeUnit(0, 60)
        self._hours = TimeUnit(0, 24)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def seconds(self) -> int:
        """Current seconds value (0–59)."""
        return self._seconds.value

    @property
    def minutes(self) -> int:
        """Current minutes value (0–59)."""
        return self._minutes.value

    @property
    def hours(self) -> int:
        """Current hours value (0–23)."""
        return self._hours.value

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def tick(self) -> None:
        """Advance the clock by one second, propagating carry-overs.

        Carry-over chain:
        * seconds wrap  → minutes tick
        * minutes wrap  → hours tick
        * hours wrap    → silently rolls over to 00:00:00
        """
        minute_carry = self._seconds.tick()
        if minute_carry:
            hour_carry = self._minutes.tick()
            if hour_carry:
                self._hours.tick()

    def sync_to_system(self) -> None:
        """Set the clock to the current local system time.

        Uses :func:`time.localtime` so no external dependencies are needed.
        """
        now = time.localtime()
        self._hours.set_value(now.tm_hour)
        self._minutes.set_value(now.tm_min)
        self._seconds.set_value(now.tm_sec)

    def reset(self) -> None:
        """Reset all three time units to zero (00:00:00)."""
        self._seconds.reset()
        self._minutes.reset()
        self._hours.reset()

    def __repr__(self) -> str:
        return (
            f"ClockModel({self.hours:02d}:{self.minutes:02d}:{self.seconds:02d})"
        )

    def __str__(self) -> str:
        return f"{self.hours:02d}:{self.minutes:02d}:{self.seconds:02d}"
