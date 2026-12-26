"""State-transition and privacy regressions using fictional numbers."""
import unittest

from voiceconfirm import Confirmation, PhoneSession, State, Status, confirm_phone

A = "+12125550123"
B = "+12125550144"


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.s = PhoneSession()

    def offer(self):
        self.assertIs(self.s.offer(A), Status.AWAITING_CONFIRMATION)
        self.assertIs(self.s.state, State.PENDING)
        self.assertIsNone(self.s.confirmed_phone)

    def confirmed(self):
        self.offer()
        self.assertIs(self.s.confirm(A), Status.CONFIRMED)
        self.assertIs(self.s.state, State.CONFIRMED)
        self.assertEqual(self.s.confirmed_phone, A)

    def test_initial_state(self):
        self.assertIs(self.s.state, State.EMPTY)
        self.assertIsNone(self.s.confirmed_phone)

    def test_invalid_initial(self):
        self.assertIs(self.s.offer("5550123"), Status.INVALID_INITIAL)
        self.assertIs(self.s.state, State.EMPTY)
        self.assertIsNone(self.s.confirmed_phone)

    def test_confirm_without_offer(self):
        self.assertIs(self.s.confirm(A), Status.NO_PENDING_NUMBER)
        self.assertIs(self.s.state, State.EMPTY)

    def test_duplicate_offer_does_not_confirm_or_replace(self):
        self.offer()
        self.assertIs(self.s.offer(A), Status.ALREADY_PENDING)
        self.assertIs(self.s.offer(B), Status.ALREADY_PENDING)
        self.assertIsNone(self.s.confirmed_phone)
        self.assertIs(self.s.confirm(A), Status.CONFIRMED)

    def test_matching_different_formats(self):
        self.offer()
        self.assertIs(self.s.confirm("two one two triple five oh one two three"), Status.CONFIRMED)
        self.assertEqual(self.s.confirmed_phone, A)

    def test_invalid_repeat_preserves_pending(self):
        self.offer()
        self.assertIs(self.s.confirm("not a number"), Status.INVALID_CONFIRMATION)
        self.assertIs(self.s.state, State.PENDING)
        self.assertIsNone(self.s.confirmed_phone)
        self.assertIs(self.s.confirm(A), Status.CONFIRMED)

    def test_mismatch_withdraws_pending(self):
        self.offer()
        self.assertIs(self.s.confirm(B), Status.MISMATCH)
        self.assertIs(self.s.state, State.EMPTY)
        self.assertIsNone(self.s.confirmed_phone)
        self.assertIs(self.s.confirm(A), Status.NO_PENDING_NUMBER)

    def test_confirmed_is_not_replaced_by_offer_or_repeat(self):
        self.confirmed()
        self.assertIs(self.s.offer(B), Status.ALREADY_CONFIRMED)
        self.assertIs(self.s.confirm(B), Status.ALREADY_CONFIRMED)
        self.assertEqual(self.s.confirmed_phone, A)

    def test_full_correction_withdraws_confirmed_value(self):
        self.confirmed()
        self.assertIs(self.s.correct(B), Status.AWAITING_CONFIRMATION)
        self.assertIsNone(self.s.confirmed_phone)
        self.assertIs(self.s.confirm(B), Status.CONFIRMED)
        self.assertEqual(self.s.confirmed_phone, B)

    def test_invalid_full_correction_withdraws_confirmed_value(self):
        self.confirmed()
        self.assertIs(self.s.correct("bad"), Status.INVALID_CORRECTION)
        self.assertIs(self.s.state, State.EMPTY)
        self.assertIsNone(self.s.confirmed_phone)

    def test_last_four_correction_requires_new_full_repeat(self):
        self.confirmed()
        self.assertIs(self.s.correct_last_four("oh one double four"), Status.AWAITING_CONFIRMATION)
        self.assertIsNone(self.s.confirmed_phone)
        self.assertIs(self.s.confirm("0144"), Status.INVALID_CONFIRMATION)
        self.assertIs(self.s.confirm(B), Status.CONFIRMED)
        self.assertEqual(self.s.confirmed_phone, B)

    def test_invalid_suffix_withdraws_pending_or_confirmed(self):
        for confirmed in (False, True):
            with self.subTest(confirmed=confirmed):
                self.s.reset()
                self.offer()
                if confirmed:
                    self.s.confirm(A)
                self.assertIs(self.s.correct_last_four("12345"), Status.INVALID_CORRECTION)
                self.assertIs(self.s.state, State.EMPTY)
                self.assertIsNone(self.s.confirmed_phone)

    def test_suffix_without_existing_number(self):
        self.assertIs(self.s.correct_last_four("0144"), Status.NO_PENDING_NUMBER)

    def test_reset_from_confirmed_and_pending(self):
        self.confirmed()
        self.s.reset()
        self.assertIs(self.s.state, State.EMPTY)
        self.assertIsNone(self.s.confirmed_phone)
        self.offer()
        self.s.reset()
        self.assertIs(self.s.confirm(A), Status.NO_PENDING_NUMBER)

    def test_sessions_are_isolated(self):
        self.confirmed()
        other = PhoneSession()
        self.assertIs(other.offer(B), Status.AWAITING_CONFIRMATION)
        self.assertIsNone(other.confirmed_phone)
        self.assertEqual(self.s.confirmed_phone, A)

    def test_stateless_statuses(self):
        cases = [("bad", A, Status.INVALID_INITIAL, None),
                 (A, "bad", Status.INVALID_CONFIRMATION, None),
                 (A, B, Status.MISMATCH, None), (A, A, Status.CONFIRMED, A)]
        for first, second, status, number in cases:
            with self.subTest(status=status):
                self.assertEqual(confirm_phone(first, second), Confirmation(status, number))

    def test_repr_does_not_include_number(self):
        self.confirmed()
        self.assertNotIn(A, repr(self.s))
        self.assertNotIn(A, repr(confirm_phone(A, A)))
        self.assertNotIn(A, str(confirm_phone(A, A)))


if __name__ == "__main__":
    unittest.main()
