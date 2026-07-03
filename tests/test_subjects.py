from pathlib import Path

from ds_credit import check_subject


DATASET_DIR = Path(__file__).resolve().parents[1] / "dataset"


def test_check_subject_examples() -> None:
    assert check_subject("Поставка минеральных удобрений")[0] is True
    assert check_subject("аренда офиса")[0] is False


def test_check_subject_dataset_pass_fail() -> None:
    for line in (DATASET_DIR / "subjects_test.txt").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#") or "|" not in line:
            continue
        expected, subject = [part.strip() for part in line.split("|", maxsplit=1)]
        matches, confidence, reason = check_subject(subject)

        if expected == "PASS":
            assert matches is True, subject
            assert confidence >= 0.6
        elif expected == "FAIL":
            assert matches is False, subject
            assert confidence >= 0.55

        assert reason
