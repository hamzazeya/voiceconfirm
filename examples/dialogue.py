"""Try a local conversation with synthetic transcripts. Run after installation."""

from collections.abc import Callable

from voiceconfirm import PhoneSession, State, Status

_PROMPTS = {
    State.EMPTY: "Say the complete number: ",
    State.PENDING: "Repeat the complete number: ",
    State.CONFIRMED: "Type done to finish, or enter a correction: ",
}
_MESSAGES = {
    Status.INVALID_INITIAL: "I need a complete +1 plan number.",
    Status.INVALID_CONFIRMATION: "Please repeat all ten digits.",
    Status.INVALID_CORRECTION: "Number withdrawn. Let's start again.",
    Status.MISMATCH: "The numbers differed. Let's start again.",
    Status.CONFIRMED: "The two numbers matched.",
    Status.NO_PENDING_NUMBER: "Start with a complete number.",
    Status.ALREADY_CONFIRMED: "Use change to replace the number.",
}


def collect(
    read: Callable[[str], str] = input, write: Callable[[str], None] = print
) -> str | None:
    """Collect one confirmed number. Cancellation, EOF and interruption return None."""
    session = PhoneSession()
    write("Use fictional numbers only. Commands: change, last FOUR, cancel, done.")
    try:
        while True:
            line = read(_PROMPTS[session.state])
            command, _, digits = line.strip().partition(" ")
            command = command.lower()
            if command == "cancel":
                return None
            if command == "done":
                if session.confirmed_phone is not None:
                    return session.confirmed_phone
                write("Please confirm a number first.")
                continue
            if command == "change":
                if not digits:
                    session.reset()
                    continue
                status = session.correct(digits)
            elif command == "last":
                status = session.correct_last_four(digits)
            elif session.state is State.PENDING:
                status = session.confirm(line)
            else:
                status = session.offer(line)
            if status in _MESSAGES:
                write(_MESSAGES[status])
    except (EOFError, KeyboardInterrupt):
        return None
    finally:
        session.reset()


if __name__ == "__main__":
    print("Complete." if collect() else "Cancelled.")
