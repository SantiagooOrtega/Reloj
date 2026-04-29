"""Alarm model: stores a target HH:MM + AM/PM and checks for a match."""

from __future__ import annotations

from clock_model import ClockModel


class AlarmModel:
    """Stores a single HH:MM AM/PM alarm and checks whether it is firing.

    The alarm fires when the clock's 24-hour time matches the target.
    It fires only once per minute crossing and auto-disarms after firing.

    Args:
        clock: :class:`ClockModel` instance used to read the current time.
    """

    def __init__(self, clock: ClockModel) -> None:
        self._clock          = clock
        self._target_hour_24 = 7    # stored in 24-hour format internally
        self._target_minute  = 0
        self._armed          = False
        self._fired          = False

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def is_armed(self) -> bool:
        """``True`` when the alarm is active and waiting to fire."""
        return self._armed

    @property
    def target_hour_24(self) -> int:
        """Alarm target hour in 24-hour format (0-23)."""
        return self._target_hour_24

    @property
    def target_minute(self) -> int:
        """Alarm target minute (0-59)."""
        return self._target_minute

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def set(self, hour_12: int, minute: int, am_pm: str) -> None:
        """Set the alarm target time using 12-hour format with AM/PM.

        Args:
            hour_12: Target hour in 12-hour format (1-12).
            minute: Target minute (0-59).
            am_pm: Either ``"AM"`` or ``"PM"`` (case-insensitive).

        Raises:
            ValueError: If any argument is out of range or am_pm is invalid.
        """
        if not (1 <= hour_12 <= 12):
            raise ValueError(f"hour_12 must be 1-12, got {hour_12}")
        if not (0 <= minute <= 59):
            raise ValueError(f"minute must be 0-59, got {minute}")
        am_pm = am_pm.strip().upper()
        if am_pm not in ("AM", "PM"):
            raise ValueError(f"am_pm must be 'AM' or 'PM', got {am_pm!r}")

        # Convert to 24-hour
        if am_pm == "AM":
            self._target_hour_24 = 0 if hour_12 == 12 else hour_12
        else:
            self._target_hour_24 = 12 if hour_12 == 12 else hour_12 + 12

        self._target_minute = minute
        self._fired         = False

    def arm(self) -> None:
        """Arm the alarm so it will fire when the target time is reached."""
        self._armed = True
        self._fired = False

    def disarm(self) -> None:
        """Disarm the alarm; it will not fire until armed again."""
        self._armed = False
        self._fired = False

    def check(self) -> bool:
        """Return ``True`` if the alarm should fire right now.

        Returns ``True`` only on the first call during the matching minute.
        Auto-disarms after firing.

        Returns:
            ``True`` on the first second of the matching minute, ``False``
            otherwise.
        """
        if not self._armed:
            return False

        time_matches = (
            self._clock.hours   == self._target_hour_24
            and self._clock.minutes == self._target_minute
        )

        if time_matches and not self._fired:
            self._fired = True
            self._armed = False
            return True

        # Reset _fired once we leave the target minute
        if not time_matches:
            self._fired = False

        return False

    def __repr__(self) -> str:
        h12  = self._target_hour_24 % 12 or 12
        ampm = "AM" if self._target_hour_24 < 12 else "PM"
        state = "armed" if self._armed else "disarmed"
        return f"AlarmModel({h12:02d}:{self._target_minute:02d} {ampm}, {state})"
