from pathlib import Path

from ds_credit import extract


DATASET_DIR = Path(__file__).resolve().parents[1] / "dataset"


def test_extract_required_examples() -> None:
    assert extract("Сумма: 1 250 000,00 руб.")["amount"] == 1_250_000.0
    assert extract("ИНН 7701234567")["inn"] == "7701234567"
    assert extract("без цифр")["amount"] is None


def test_extract_dataset_expected_fields() -> None:
    expected = {
        "contract_001.txt": {
            "amount": 1_250_000.0,
            "date": "2025-03-01",
            "inn": "7701234567",
            "contractor": "ООО «ТехАгро»",
        },
        "invoice_001.txt": {
            "amount": 1_250_000.0,
            "date": "2025-03-03",
            "inn": "7701234567",
            "contractor": "ООО «ТехАгро»",
        },
        "invoice_002.txt": {
            "amount": 900_000.0,
            "date": "2025-02-28",
            "inn": "5047123456",
            "contractor": "АО «АгроСнаб»",
        },
        "spec_001.txt": {
            "amount": 1_250_000.0,
            "date": "2025-03-01",
            "inn": "7701234567",
            "contractor": "ООО «ТехАгро»",
        },
        "act_001.txt": {
            "amount": 1_250_000.0,
            "date": "2025-03-24",
            "inn": "7701234567",
            "contractor": "ООО «ТехАгро»",
        },
        "act_002.txt": {
            "amount": 500_000.0,
            "date": "2025-04-01",
            "inn": "504712345678",
            "contractor": "ИП Смирнов В.А.",
        },
    }

    for filename, fields in expected.items():
        text = (DATASET_DIR / filename).read_text(encoding="utf-8")
        extracted = extract(text)
        for field, value in fields.items():
            assert extracted[field] == value, f"{filename}: {field}"


def test_extract_subject_when_present() -> None:
    text = (DATASET_DIR / "invoice_002.txt").read_text(encoding="utf-8")
    assert "семян подсолнечника" in str(extract(text)["subject"])


def test_extract_ocr_noise_does_not_use_negated_hints() -> None:
    text = (DATASET_DIR / "scan_ocr_001.txt").read_text(encoding="utf-8")
    fields = extract(text)

    assert fields["amount"] is None
    assert fields["date"] is None
    assert fields["inn"] is None
