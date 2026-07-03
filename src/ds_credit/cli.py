"""Small CLI for running the document processing pipeline on the dataset."""

from __future__ import annotations

import argparse
from pathlib import Path

from ds_credit import check_subject, classify, extract


def main() -> None:
    """Run dataset validation and print Markdown tables."""

    parser = argparse.ArgumentParser(description="Run document intelligence checks.")
    parser.add_argument("--dataset", default="dataset", help="Path to dataset directory.")
    args = parser.parse_args()

    dataset_dir = Path(args.dataset)
    _print_extract_table(dataset_dir)
    print()
    _print_subject_table(dataset_dir / "subjects_test.txt")


def _print_extract_table(dataset_dir: Path) -> None:
    print("| file | type | amount | date | inn | contractor | subject |")
    print("|---|---|---:|---|---|---|---|")
    for path in sorted(dataset_dir.glob("*.txt")):
        if path.name == "subjects_test.txt":
            continue
        text = path.read_text(encoding="utf-8")
        fields = extract(text)
        doc_type, confidence = classify(text)
        print(
            "| "
            f"{path.name} | {doc_type} ({confidence:.2f}) | "
            f"{fields['amount']} | {fields['date']} | {fields['inn']} | "
            f"{fields['contractor']} | {fields['subject']} |"
        )


def _print_subject_table(path: Path) -> None:
    print("| expected | subject | result | confidence | reason |")
    print("|---|---|---|---:|---|")
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#") or "|" not in line:
            continue
        expected, subject = [part.strip() for part in line.split("|", maxsplit=1)]
        matches, confidence, reason = check_subject(subject)
        print(f"| {expected} | {subject} | {matches} | {confidence:.2f} | {reason} |")


if __name__ == "__main__":
    main()
