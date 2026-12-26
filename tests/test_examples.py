"""Host-side transcript ordering and synthetic dialogue regressions."""
import unittest
from pathlib import Path
import runpy

from voiceconfirm import State, Status

ROOT = Path(__file__).resolve().parents[1]
Conversation = runpy.run_path(str(ROOT / "examples" / "final_turns.py"))["Conversation"]
collect = runpy.run_path(str(ROOT / "examples" / "dialogue.py"))["collect"]


class ExampleTests(unittest.TestCase):
    def test_duplicate_and_late_turns(self):
        call = Conversation()
        self.assertIs(call.on_final(1, "offer", "2125550123"), Status.AWAITING_CONFIRMATION)
        self.assertIsNone(call.on_final(1, "repeat", "2125550123"))
        self.assertIs(call.session.state, State.PENDING)
        self.assertIs(call.on_final(2, "last_four", "0144"), Status.AWAITING_CONFIRMATION)
        self.assertIsNone(call.on_final(1, "repeat", "2125550123"))
        self.assertIs(call.on_final(3, "repeat", "2125550144"), Status.CONFIRMED)
        self.assertEqual(call.session.confirmed_phone, "+12125550144")

    def test_dialogue_correction_and_finish(self):
        turns = iter(["2125550123", "2125550123", "last 0144", "2125550144", "done"])
        messages = []
        self.assertEqual(collect(lambda _: next(turns), messages.append), "+12125550144")
        self.assertNotIn("+12125550144", " ".join(messages))

    def test_dialogue_cancel(self):
        turns = iter(["2125550123", "cancel"])
        self.assertIsNone(collect(lambda _: next(turns), lambda _: None))

    def test_dialogue_eof(self):
        def read(_):
            raise EOFError
        self.assertIsNone(collect(read, lambda _: None))
