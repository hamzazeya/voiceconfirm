"""Fictional phone numbers and deliberately malformed input."""

import unittest

from voiceconfirm import format_readback, normalize_phone

CANONICAL = "+12125550123"


class NumberTests(unittest.TestCase):
    def test_numeric_formats(self):
        for transcript in (
            "2125550123",
            "12125550123",
            CANONICAL,
            "  212-555-0123 ",
            "212.555.0123",
            "(212) 555-0123",
            "+1 (212) 555 0123",
            "1-(212)-555-0123",
            "212 555 01 23",
            "2 1 2 5 5 5 0 1 2 3",
        ):
            with self.subTest(transcript=transcript):
                self.assertEqual(normalize_phone(transcript), CANONICAL)

    def test_spoken_and_mixed_input(self):
        for transcript in (
            "two one two five five five zero one two three",
            "TWO One two, triple five, oh one two three.",
            "plus one two one two triple 5 0123",
            "+1 212 double five 5 zero 123",
            "one 212 5 double 5 01 two three",
            "212    triple    five    0123",
            "plus 1, 212, 555, 0 1 2 3",
            "two-one-two, 555, oh-one-two-three",
            "212 - 555 - 0123",
        ):
            with self.subTest(transcript=transcript):
                self.assertEqual(normalize_phone(transcript), CANONICAL)

    def test_leading_zeroes_and_double_oh(self):
        self.assertEqual(normalize_phone("212 triple five oh one double oh"), "+12125550100")

    def test_wrong_type(self):
        for transcript in (None, 2125550123, True, b"2125550123", [], {}):
            with self.subTest(kind=type(transcript)), self.assertRaises(TypeError):
                normalize_phone(transcript)

    def test_shape_is_required(self):
        for transcript in (
            "",
            " ",
            "5550123",
            "212555012",
            "21255501234",
            "121255501234",
            "0125550123",
            "1125550123",
            "2120550123",
            "2121550123",
            "two one two one five five oh one two three",
            "1 1 212 555 0123",
        ):
            with self.subTest(transcript=transcript), self.assertRaises(ValueError):
                normalize_phone(transcript)

    def test_international_prefix_must_be_explicitly_one(self):
        for transcript in (
            "+2125550123",
            "plus two one two 555 0123",
            "+44 212 555 0123",
            "plus four four 212 555 0123",
            "00 1 212 555 0123",
            "++12125550123",
            "plus +1 212 555 0123",
            "plusone 212 555 0123",
            "212+5550123",
        ):
            with self.subTest(transcript=transcript), self.assertRaises(ValueError):
                normalize_phone(transcript)

    def test_no_guessing_or_silent_token_deletion(self):
        for transcript in (
            "call 212 555 0123",
            "212-555-0123 ext 8",
            "2125550123 x",
            "212 555 0123 or 212 555 0124",
            "212 555 twelve 3",
            "to one two 555 0123",
            "two one too 555 0123",
            "212 555 O 123",
            "21255501 two3",
            "21255501twothree",
            "212 555 a 0123",
            "212-555--0123",
            "212/555/0123",
            "212 555 0123..",
            "(212 555-0123",
            "(21)2 555 0123",
            "212 (555) 0123",
            "-2125550123",
            "2125550123,",
        ):
            with self.subTest(transcript=transcript), self.assertRaises(ValueError):
                normalize_phone(transcript)

    def test_malformed_repetitions(self):
        for transcript in (
            "2125550123 double",
            "212 double double 5 0123",
            "212 triple double 5 0123",
            "212 double 55 0123",
            "212 triple 55 0123",
            "212 triple-five-five 0123",
        ):
            with self.subTest(transcript=transcript), self.assertRaises(ValueError):
                normalize_phone(transcript)

    def test_non_ascii_and_control_characters(self):
        for char in ("\n", "\r", "\t", "\x00", "\u200b", "\u202e", "\u00a0", "\x7f"):
            with self.subTest(char=repr(char)), self.assertRaises(ValueError):
                normalize_phone("212" + char + "5550123")
        for value in ("２125550123", "٢125550123", "2125550123\n", "212—555—0123"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_phone(value)

    def test_bound_applies_before_stripping(self):
        self.assertEqual(normalize_phone("2125550123".ljust(256)), CANONICAL)
        with self.assertRaises(ValueError):
            normalize_phone("2125550123".ljust(257))

    def test_readback_groups_and_zero_pronunciation(self):
        self.assertEqual(
            format_readback("212 555 0123"),
            "plus one, two one two, five five five, zero one two three",
        )

    def test_invalid_number_cannot_be_read_back(self):
        with self.assertRaises(ValueError):
            format_readback("5550123")

    def test_round_trips_across_fictional_range(self):
        for area in ("202", "212", "415", "604", "907"):
            for line in range(100, 200):
                expected = f"+1{area}555{line:04d}"
                self.assertEqual(normalize_phone(expected), expected)
                self.assertEqual(normalize_phone(format_readback(expected)), expected)

    def test_unknown_insertion_at_every_boundary_is_rejected(self):
        for position in range(len(CANONICAL) + 1):
            for noise in ("?", "x", "\0", "_", "@", "\n", "#", "\u200b"):
                text = CANONICAL[:position] + noise + CANONICAL[position:]
                with self.subTest(position=position, noise=noise), self.assertRaises(
                    ValueError
                ):
                    normalize_phone(text)

    def test_error_does_not_echo_transcript(self):
        for value in (CANONICAL + " ext", f"no {CANONICAL}", CANONICAL + "\n"):
            with self.assertRaises(ValueError) as caught:
                normalize_phone(value)
            self.assertNotIn(CANONICAL, repr(caught.exception))
