"""Per-conversation state and stateless comparison."""

from dataclasses import dataclass, field
from enum import StrEnum

from ._numbers import _last_four, normalize_phone


class State(StrEnum):
    """Durable state between turns."""

    EMPTY = "empty"
    PENDING = "pending"
    CONFIRMED = "confirmed"


class Status(StrEnum):
    """Outcome of one operation. An invalid repeat can still leave a pending number."""

    INVALID_INITIAL = "invalid_initial"
    INVALID_CONFIRMATION = "invalid_confirmation"
    INVALID_CORRECTION = "invalid_correction"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    ALREADY_PENDING = "already_pending"
    NO_PENDING_NUMBER = "no_pending_number"
    MISMATCH = "mismatch"
    CONFIRMED = "confirmed"
    ALREADY_CONFIRMED = "already_confirmed"


class PhoneSession:
    """One conversation, processed in order. Feed only final, distinct turns.

    No input is logged or persisted. Keep each instance private to one caller.
    """

    __slots__ = ("_number", "_state")

    def __init__(self) -> None:
        self._number: str | None = None
        self._state = State.EMPTY

    @property
    def state(self) -> State:
        """Current collection phase, independent of the last operation's status."""
        return self._state

    @property
    def confirmed_phone(self) -> str | None:
        """Return a canonical number only after a matching repeat."""
        return self._number if self._state is State.CONFIRMED else None

    def reset(self) -> None:
        """Drop the stored number and return to the empty state."""
        self._number = None
        self._state = State.EMPTY

    def offer(self, value: str) -> Status:
        """Start a new attempt. A second offer cannot confirm or replace it."""
        if self._state is State.CONFIRMED:
            return Status.ALREADY_CONFIRMED
        if self._state is State.PENDING:
            return Status.ALREADY_PENDING
        try:
            self._number = normalize_phone(value)
        except (TypeError, ValueError):
            return Status.INVALID_INITIAL
        self._state = State.PENDING
        return Status.AWAITING_CONFIRMATION

    def confirm(self, repeated: str) -> Status:
        """Compare a full repeat. Retry malformed input and discard mismatches."""
        if self._state is State.CONFIRMED:
            return Status.ALREADY_CONFIRMED
        if self._state is State.EMPTY:
            return Status.NO_PENDING_NUMBER
        try:
            number = normalize_phone(repeated)
        except (TypeError, ValueError):
            return Status.INVALID_CONFIRMATION

        if number != self._number:
            self.reset()
            return Status.MISMATCH
        self._state = State.CONFIRMED
        return Status.CONFIRMED

    def correct(self, replacement: str) -> Status:
        """Withdraw any earlier number and start over with a full replacement."""
        self.reset()
        result = self.offer(replacement)
        if result is Status.INVALID_INITIAL:
            return Status.INVALID_CORRECTION
        return result

    def correct_last_four(self, replacement: str) -> Status:
        """Replace exactly four trailing digits and require a fresh full repeat.

        An invalid correction withdraws the old number as well. Ask for a new
        full number in that case.
        """
        if self._number is None:
            return Status.NO_PENDING_NUMBER
        try:
            suffix = _last_four(replacement)
        except (TypeError, ValueError):
            self.reset()
            return Status.INVALID_CORRECTION
        return self.correct(self._number[:-4] + suffix)


@dataclass(frozen=True, slots=True)
class Confirmation:
    """Stateless result. The phone is omitted from its string representation."""

    status: Status
    phone: str | None = field(repr=False)


def confirm_phone(initial: str, repeated: str) -> Confirmation:
    """Compare two independent transcripts, reporting the first failure."""
    session = PhoneSession()
    status = session.offer(initial)
    if status is Status.AWAITING_CONFIRMATION:
        status = session.confirm(repeated)
    return Confirmation(status, session.confirmed_phone)
