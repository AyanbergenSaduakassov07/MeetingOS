"""Word and character error rate, plus the text normalisation they depend on."""

from __future__ import annotations

from backend.eval.asr_metrics import cer, normalize, wer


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
