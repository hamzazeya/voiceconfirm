# VoiceConfirm

VoiceConfirm is a small, framework-independent Python library for collecting and confirming spoken North American telephone numbers. It accepts a complete transcript, normalizes it to `+1` followed by ten digits, and requires a matching repeat before a session exposes a confirmed number.

**Status:** initial alpha release (`0.1.0`), licensed under MIT. This is a new project; it is not a production-certified or widely adopted library.

## Requirements and local use

Python 3.11 or later. No external runtime dependencies. Clone the repository and install locally:

```sh
git clone https://github.com/hamzazeya/voiceconfirm.git
cd voiceconfirm
python -m pip install .
```

The package is not published on PyPI. The build requires setuptools 77.0.3 or later. Alternatively, use `PYTHONPATH=src` from the checkout to try the examples without installing.

## Quick start

```python
from voiceconfirm import PhoneSession, Status

session = PhoneSession()
assert session.offer("two one two, triple five, zero one two three") is Status.AWAITING_CONFIRMATION
assert session.confirmed_phone is None
# Collect a new, independent final transcript from the caller first.
assert session.confirm("(212) 555-0123") is Status.CONFIRMED
assert session.confirmed_phone == "+12125550123"
session.reset()
```

Examples use fictional 555-01xx numbers. Never print or log real caller numbers in production.

## Public API

| API | Behavior |
| --- | --- |
| `normalize_phone(text)` | Normalize a complete English spoken or formatted number; raises `TypeError` or `ValueError` on invalid input. |
| `format_readback(text)` | Produce a spoken English readback in 1-3-3-4 groups. The returned text is sensitive. |
| `PhoneSession.offer(text)` | Start a pending attempt; repeated offers do not confirm or replace it. |
| `PhoneSession.confirm(text)` | Compare a separate full repeat; malformed repeats retain pending state, mismatches reset it. |
| `PhoneSession.correct(text)` | Withdraw the old value and offer a replacement; requires a new repeat. |
| `PhoneSession.correct_last_four(text)` | Replace the final four digits; requires a new full repeat. Invalid correction withdraws the old number. |
| `PhoneSession.reset()` | Drop the session's reference to the number. |
| `PhoneSession.state` / `confirmed_phone` | Read the state or retrieve a number only after confirmation. |
| `confirm_phone(initial, repeated)` | Stateless comparison of two independent transcripts; returns a `Confirmation`. |

`State` describes the collection phase; `Status` describes the outcome of the most recent operation. A confirmation is not proof that the caller owns or can receive calls at that number.

## Integration

Keep one session per conversation, serialize operations, and use only complete, final transcript events. The host must assign distinct turn IDs, reject duplicates and late events, and explicitly choose the operation. The library cannot tell whether two identical strings came from two separate utterances. `examples/final_turns.py` illustrates a simple host-side sequence guard, not a complete voice-provider integration. `examples/dialogue.py` is a local interactive demonstration.

## Scope and limitations

- English single-digit words, `oh`, `double` and `triple`, and supported numeric formats; no arbitrary prose extraction or multilingual transcription.
- NANP structural checks only: area and exchange prefixes must start with 2–9. No live numbering-plan lookup, assignment, reachability, carrier, identity or ownership checks.
- No audio capture, speech recognition, network calls, persistence or authentication.
- Session objects are mutable, intended for a single serialized conversation, and not thread-safe. Reset removes the stored reference but does not securely erase Python strings from memory.
- Error messages and the `Confirmation` representation omit input numbers; the returned number and readback remain sensitive. Host applications are responsible for storage, transport, consent and logging.

## Development

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python examples/final_turns.py
```

See `CONTRIBUTING.md` and `SECURITY.md`. The project is an early-stage extraction from a voice-intake experiment; external adoption, production reliability and compatibility beyond tested environments have not been established.
