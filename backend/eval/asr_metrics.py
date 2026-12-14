"""Word error rate (WER) and character error rate (CER) for ASR evaluation.

Both rates are the normalised Levenshtein edit distance: substitutions,
deletions and insertions each count as one edit, divided by the length of the
reference. Lower is better; 0.0 is a perfect transcript and 1.0 means the
hypothesis is as wrong as an empty string.

Text is normalised before scoring so that punctuation and capitalisation do not
count as errors: no ASR model can be expected to reproduce a comma that carries
no spoken information, and scoring it would hide real word errors.

Standard library only — this must stay runnable inside the plain interpreter,
without the ASR stack installed.
"""

from __future__ import annotations

# Languages this harness scores. "kk-ru" holds the mixed-language future, but
# the normalisation rule below is shared: no rule needs to differ yet.
# shortcut: one normalisation rule for every language, revisit when a language
# pack needs script- or punctuation-specific handling.
LANGUAGES = frozenset({"kk", "ru", "kk-ru"})


def normalize(text: str, lang: str = "kk") -> str:
    """Lowercase, drop punctuation and collapse whitespace, keeping letters.

    Every alphanumeric character survives, which is what keeps the nine
    Kazakh-only Cyrillic letters (including "ә", "қ", "ң") and any
    code-switched Latin word intact.
    ``lang`` is validated so a typo in the manifest fails loudly instead of
    scoring against the wrong rule set.
    """
    if lang not in LANGUAGES:
        raise ValueError(f"Unsupported language for normalisation: {lang!r}")
    kept = [char.lower() if char.isalnum() else " " for char in text]
    return " ".join("".join(kept).split())


def edit_distance(left: list[str], right: list[str]) -> int:
    """Levenshtein distance between two sequences of tokens or characters."""
    if not left:
        return len(right)
    if not right:
        return len(left)

    previous = list(range(len(right) + 1))
    for row, source_token in enumerate(left, start=1):
        current = [row]
        for column, target_token in enumerate(right, start=1):
            cost = 0 if source_token == target_token else 1
            current.append(
                min(
                    previous[column] + 1,  # deletion
                    current[column - 1] + 1,  # insertion
                    previous[column - 1] + cost,  # substitution
                )
            )
        previous = current
    return previous[-1]


def _rate(reference_units: list[str], hypothesis_units: list[str]) -> float:
    if not reference_units:
        return 0.0 if not hypothesis_units else 1.0
    return edit_distance(reference_units, hypothesis_units) / len(reference_units)


def wer(reference: str, hypothesis: str, lang: str = "kk") -> float:
    """Word error rate: word edits divided by reference word count."""
    return _rate(normalize(reference, lang).split(), normalize(hypothesis, lang).split())


def cer(reference: str, hypothesis: str, lang: str = "kk") -> float:
    """Character error rate, computed with spaces removed.

    Spaces are dropped because word boundaries are already scored by WER; a
    missing space would otherwise count twice.
    """
    return _rate(list(normalize(reference, lang).replace(" ", "")), list(normalize(hypothesis, lang).replace(" ", "")))
