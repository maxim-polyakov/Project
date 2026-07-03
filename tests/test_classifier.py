from pathlib import Path

from ds_credit import classify


DATASET_DIR = Path(__file__).resolve().parents[1] / "dataset"


def test_classify_required_example() -> None:
    doc_type, confidence = classify("Счёт на оплату №12 от 01.03.2025 ...")
    assert doc_type == "invoice"
    assert confidence > 0.5


def test_classify_dataset_files() -> None:
    expected = {
        "contract_001.txt": "contract",
        "spec_001.txt": "spec",
        "invoice_001.txt": "invoice",
        "invoice_002.txt": "invoice",
        "act_001.txt": "act",
        "act_002.txt": "act",
        "scan_ocr_001.txt": "unknown",
    }

    for filename, doc_type in expected.items():
        text = (DATASET_DIR / filename).read_text(encoding="utf-8")
        predicted, _confidence = classify(text)
        assert predicted == doc_type, filename
