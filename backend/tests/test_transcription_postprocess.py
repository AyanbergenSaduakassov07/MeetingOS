import pytest

from backend.transcription.postprocess import postprocess_text


@pytest.mark.parametrize(
    ("text", "language", "expected"),
    [
        ("  қазақстанда\tNASA  жұмыс істейді ", "kk", "Қазақстанда NASA жұмыс істейді."),
        ("қош келдіңіз! бәрі дайын?", "kk", "Қош келдіңіз! Бәрі дайын?"),
        ("Дайын.", "kk", "Дайын."),
        ("\t  ", "kk", ""),
        ("  добрый   день ", "ru", "  добрый   день "),
        ("  сәлем  ", None, "  сәлем  "),
    ],
)
def test_postprocess_only_formats_kazakh(text: str, language: str | None, expected: str) -> None:
    assert postprocess_text(text, language) == expected
