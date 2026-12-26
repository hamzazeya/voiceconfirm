"""Strict parsing for complete, single-line telephone transcripts."""

import re

_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
_DIGITS = {word: str(index) for index, word in enumerate(_WORDS)}
_DIGITS["oh"] = "0"
_REPEATS = {"double": 2, "triple": 3}

# Only an area code may be parenthesized. Keep this traditional notation
# separate from free-standing transcript tokens.
_PARENS = re.compile(r"(?:(?:\+?1)[ .-]?)?\(\d{3}\)[ .-]?\d{3}[ .-]?\d{4}")
_SEPARATOR = re.compile(r" *[-.,] *| +")
_NATIONAL = re.compile(r"[2-9]\d{2}[2-9]\d{6}")
_ERROR = "Expected a complete NANP telephone number."


def _text(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("Expected a text transcript.")
    if len(value) > 256 or not value.isascii() or not value.isprintable():
        raise ValueError("Expected up to 256 printable ASCII characters.")
    return value.strip().lower().removesuffix(".").rstrip()


def _expand(text: str) -> str:
    """Consume the entire transcript. Never mine a number from arbitrary prose."""
    pieces = []
    repeat = 1
    for token in _SEPARATOR.split(text):
        if token in _REPEATS:
            if repeat != 1:
                raise ValueError("Nested digit repetitions are ambiguous.")
            repeat = _REPEATS[token]
            continue

        digits = _DIGITS.get(token, token)
        if not digits.isdecimal() or (repeat != 1 and len(digits) != 1):
            raise ValueError("Expected digits or single digit words.")
        pieces.append(digits * repeat)
        repeat = 1

    if repeat != 1:
        raise ValueError("Missing digit after repetition.")
    return "".join(pieces)


def _last_four(value: str) -> str:
    digits = _expand(_text(value))
    if len(digits) != 4:
        raise ValueError("Expected exactly four digits.")
    return digits


def normalize_phone(value: str) -> str:
    """Return +1 and ten national digits, or raise TypeError or ValueError.

    Accept formatted numbers or English single-digit transcripts. This checks
    NANP structure only. No numbering-plan data or network service is consulted.
    """
    text = _text(value)
    if "(" in text or ")" in text:
        if not _PARENS.fullmatch(text):
            raise ValueError(_ERROR)
        digits = re.sub(r"\D", "", text)
    else:
        international = text.startswith(("+", "plus "))
        if text.startswith("+"):
            text = text[1:].lstrip()
        elif text.startswith("plus "):
            text = text[5:].lstrip()
        digits = _expand(text)
        if international and not digits.startswith("1"):
            raise ValueError(_ERROR)

    national = digits.removeprefix("1")
    if not _NATIONAL.fullmatch(national):
        raise ValueError(_ERROR)
    return "+1" + national


def format_readback(value: str) -> str:
    """Spell a valid number in English 1-3-3-4 groups. Output is sensitive."""
    number = normalize_phone(value)
    groups = (number[1], number[2:5], number[5:8], number[8:])
    return "plus " + ", ".join(
        " ".join(_WORDS[int(digit)] for digit in group) for group in groups
    )
