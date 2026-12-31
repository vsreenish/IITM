"""text.py — small text helpers shared by the offline stand-ins and the golden-set checks."""
import re

# A run of letters and digits.
WORD = re.compile(r"[a-z0-9]+")

# Words that carry no meaning of their own. They are left out when two texts are compared.
FILLER_WORDS = frozenset("""
a an and are as at be by can do does for from has have how i if in is it its many may me must my
of on or our should that the their there they this to was we what when where which who will with
you your
""".split())

# The gap after a full stop, exclamation mark or question mark.
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def content_words(text: str) -> list[str]:
    """The words of a text that carry meaning, in lower case.

    Filler words are dropped, and a plural "s" is trimmed so that "claims"
    matches "claim".

        content_words("How many claims are there?")  →  ["claim"]
    """
    words = []
    for word in WORD.findall(text.lower()):
        if word in FILLER_WORDS:
            continue

        looks_plural = len(word) > 3 and word.endswith("s") and not word.endswith("ss")
        if looks_plural:
            word = word[:-1]

        words.append(word)
    return words
