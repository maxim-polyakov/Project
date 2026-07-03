"""Rule-based document type classification."""

from __future__ import annotations

import re

DocumentType = str

DOC_TYPES: tuple[DocumentType, ...] = ("contract", "spec", "invoice", "act")
AMBIGUITY_GAP_THRESHOLD = 0.18

KEYWORDS: dict[DocumentType, tuple[tuple[str, float], ...]] = {
    "contract": (
        ("договор", 2.2),
        ("стороны", 0.7),
        ("поставщик обязуется", 1.8),
        ("предмет договора", 1.8),
        ("сумма договора", 1.4),
        ("условиях настоящего договора", 1.2),
    ),
    "spec": (
        ("спецификация", 3.0),
        ("к договору", 0.9),
        ("номенклатура", 1.2),
        ("кол-во", 0.8),
        ("условия поставки", 1.0),
        ("итого с ндс", 1.0),
    ),
    "invoice": (
        ("счет на оплату", 3.0),
        ("счёт на оплату", 3.0),
        ("счет №", 2.0),
        ("счёт №", 2.0),
        ("срок оплаты", 1.4),
        ("оплата до", 1.2),
        ("банковские реквизиты", 0.9),
        ("руководитель", 0.7),
        ("главный бухгалтер", 0.7),
    ),
    "act": (
        ("акт выполненных работ", 3.0),
        ("универсальный передаточный документ", 3.0),
        ("упд", 2.5),
        ("работы выполнены", 1.5),
        ("товар передан", 1.4),
        ("товар получен", 1.4),
        ("принял следующие работы", 1.5),
        ("претензий по качеству", 1.0),
    ),
}


def classify(text: str) -> tuple[str, float]:
    """Classify a document into contract, spec, invoice, act or unknown.

    Confidence is the top score share among all type scores. If the absolute
    score gap between the two best classes is too small, the result is marked
    as ``unknown`` to avoid overconfident classification on noisy OCR texts.
    """

    normalized = _normalize_text(text)
    scores = {doc_type: _score_type(normalized, doc_type) for doc_type in DOC_TYPES}
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    top_type, top_score = ranked[0]
    second_score = ranked[1][1]

    if top_score <= 0:
        return "unknown", 0.0

    total = sum(scores.values())
    confidence = top_score / total if total else 0.0
    normalized_gap = (top_score - second_score) / max(top_score, 1.0)

    if normalized_gap < AMBIGUITY_GAP_THRESHOLD or confidence < 0.45:
        return "unknown", round(confidence, 3)

    return top_type, round(confidence, 3)


def _score_type(text: str, doc_type: DocumentType) -> float:
    score = 0.0
    for keyword, weight in KEYWORDS[doc_type]:
        score += weight * len(re.findall(re.escape(keyword), text))
    return score


def _normalize_text(text: str) -> str:
    lowered = text.lower().replace("ё", "е")
    return re.sub(r"\s+", " ", lowered)
