"""Word and character error rate, plus the text normalisation they depend on."""

from __future__ import annotations

import pytest

from backend.eval.asr_metrics import cer, normalize, wer
from backend.eval.run_asr_eval import Rate, markdown_table


def test_identical_text_scores_zero() -> None:
    text = "Кеңес ертең басталады"
    assert wer(text, text) == 0.0
    assert cer(text, text) == 0.0


def test_one_substitution_in_four_words_is_a_quarter() -> None:
    reference = "жиналыс ертең сағат онда"
    hypothesis = "жиналыс ертең сағат ертең"
    assert wer(reference, hypothesis) == 0.25


def test_empty_hypothesis_is_one() -> None:
    reference = "жиналыс ертең басталады"
    assert wer(reference, "") == 1.0
    assert cer(reference, "") == 1.0


def test_kazakh_letters_survive_normalisation() -> None:
    normalized = normalize("Әлібек Қазақстандағы үлкен өзенге барды, әкесі үйде.", "kk")
    assert "әлібек" in normalized
    for char in "әғқңөұүһі":
        assert char in normalize(f"сөз {char} сөз", "kk")


def test_punctuation_and_case_are_ignored() -> None:
    reference = "Жиналыс ертең басталады!"
    hypothesis = "жиналыс, ертең басталады?"
    assert wer(reference, hypothesis) == 0.0
    assert normalize(reference, "kk") == "жиналыс ертең басталады"


def test_normalisation_collapses_spaces() -> None:
    assert normalize("  Жиналыс   ертең  ", "kk") == "жиналыс ертең"


def test_cer_counts_character_substitutions_without_spaces() -> None:
    assert cer("Қол хат", "Колхат") == 1 / 6


def test_asr_table_reports_wer_and_cer_per_language() -> None:
    kk = Rate(model="fake", lang="kk")
    kk.add("Қол хат", "Колхат", 1.0)
    kk.add("Қол хат", "Қол хат", 3.0)
    ru = Rate(model="fake", lang="ru")
    ru.add("кот", "кит", 1.0)

    table = markdown_table([kk, ru])
    assert "| model | lang | n | WER | CER | sec/utt |" in table
    assert "| fake | kk | 2 | 0.500 | 0.083 | 2.00 |" in table
    assert "| fake | ru | 1 | 1.000 | 0.333 | 1.00 |" in table


def test_asr_rate_validates_its_row_language() -> None:
    rate = Rate(model="fake", lang="unknown")
    with pytest.raises(ValueError, match="Unsupported language"):
        rate.add("кот", "кот", 1.0)
