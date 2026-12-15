"""Rule-based formatting for ASR text."""

_KAZAKH = {"kk", "kaz", "kazakh"}


def postprocess_text(text: str, language: str | None) -> str:
    if (language or "").lower() not in _KAZAKH:
        return text

    text = " ".join(text.split())
    if not text:
        return text
    # Only the first letter: capitalising after an abbreviation like "ж." would corrupt abbreviations.
    if text[0].isalpha():
        text = text[0].upper() + text[1:]
    # Add a period only after a word or number, never after , ; : » or a quote.
    return f"{text}." if text[-1].isalnum() else text
