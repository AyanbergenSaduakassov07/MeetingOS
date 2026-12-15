import pytest

from backend.transcription.postprocess import postprocess_text


@pytest.mark.parametrize(
    ("text", "language", "expected"),
    [
        ("  қазақстанда\tNASA  жұмыс істейді ", "kk", "Қазақстанда NASA жұмыс істейді."),
        ("қош келдіңіз! бәрі дайын?", "kk", "Қош келдіңіз! бәрі дайын?"),
        ("Дайын.", "kk", "Дайын."),
        ("біз ертең,", "kk", "Біз ертең,"),
        ("сөз;", "kk", "Сөз;"),
        ("ол айтты: «дайын.»", "kk", "Ол айтты: «дайын.»"),
        ("2024 ж. қаңтарда", "kk", "2024 ж. қаңтарда."),
        ("қош келдіңіз", "kazakh", "Қош келдіңіз."),
        ("\t  ", "kk", ""),
        ("  добрый   день ", "ru", "  добрый   день "),
        ("  сәлем  ", None, "  сәлем  "),
    ],
)
def test_postprocess_only_formats_kazakh(text: str, language: str | None, expected: str) -> None:
    assert postprocess_text(text, language) == expected
