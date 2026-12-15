"""Rule-based formatting for ASR text."""

import re

_SENTENCE_START = re.compile(r"(^|[.!?…] )([^\W\d_])")


def postprocess_text(text: str, language: str | None) -> str:
    if language != "kk":
        return text

    text = " ".join(text.split())
    text = _SENTENCE_START.sub(lambda match: match[1] + match[2].upper(), text)
    return f"{text}." if text and not text.endswith((".", "!", "?", "…")) else text
