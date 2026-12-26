"""Map ordered, final transcript events to one session per conversation."""

from typing import Literal

from voiceconfirm import PhoneSession, Status

Action = Literal["offer", "repeat", "replace", "last_four"]


class Conversation:
    """The host assigns increasing turn numbers and the expected action.

    Ignore interim transcripts upstream. Retries of one turn must keep its ID.
    Serialize calls per conversation and drop the object when it ends.
    """

    def __init__(self) -> None:
        self.session = PhoneSession()
        self._latest = -1

    def on_final(self, turn: int, action: Action, text: str) -> Status | None:
        """Ignore duplicate or late deliveries, even after a correction."""
        if turn <= self._latest:
            return None
        operations = {
            "offer": self.session.offer,
            "repeat": self.session.confirm,
            "replace": self.session.correct,
            "last_four": self.session.correct_last_four,
        }
        operation = operations[action]
        self._latest = turn
        return operation(text)


if __name__ == "__main__":
    call = Conversation()
    events: list[tuple[int, Action, str]] = [
        (1, "offer", "two one two, triple five, zero one two three"),
        (1, "repeat", "2125550123"),  # duplicate delivery
        (2, "last_four", "oh one double four"),
        (3, "repeat", "(212) 555-0144"),
    ]
    for event in events:
        result = call.on_final(*event)
        if result is not None:
            print(result.value)
    # Consume call.session.confirmed_phone in an authorized handler only.
    call.session.reset()
