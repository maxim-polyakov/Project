"""Field extraction from Russian financial document text."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import re

ExtractedFields = dict[str, str | float | None]

AMOUNT_KEYWORDS: tuple[tuple[str, int], ...] = (
    ("итого с ндс", 100),
    ("итого к оплате", 100),
    ("итого стоимость", 95),
    ("общая стоимость", 90),
    ("на сумму", 85),
    ("сумма договора", 80),
    ("сумма:", 80),
    ("итого:", 75),
    ("стоимость услуг", 70),
    ("составляет", 65),
)

AMOUNT_RE = re.compile(
    r"(?<![\d/])("
    r"\d{1,3}(?:[ \u00a0]\d{3})+(?:[,.]\d{2})?"
    r"|\d{1,3}(?:,\d{3})+(?:\.\d{2})?"
    r"|\d{5,}(?:[,.]\d{2})?"
    r")(?![\d/])"
)
INN_RE = re.compile(r"\bИНН(?:/КПП)?\s*:?\s*(\d{10}|\d{12})\b", re.IGNORECASE)

MONTHS = {
    "января": 1,
    "февраля": 2,
    "марта": 3,
    "апреля": 4,
    "мая": 5,
    "июня": 6,
    "июля": 7,
    "августа": 8,
    "сентября": 9,
    "октября": 10,
    "ноября": 11,
    "декабря": 12,
}

UNITS = {
    "ноль": 0,
    "один": 1,
    "одна": 1,
    "два": 2,
    "две": 2,
    "три": 3,
    "четыре": 4,
    "пять": 5,
    "шесть": 6,
    "семь": 7,
    "восемь": 8,
    "девять": 9,
}
TEENS = {
    "десять": 10,
    "одиннадцать": 11,
    "двенадцать": 12,
    "тринадцать": 13,
    "четырнадцать": 14,
    "пятнадцать": 15,
    "шестнадцать": 16,
    "семнадцать": 17,
    "восемнадцать": 18,
    "девятнадцать": 19,
}
TENS = {
    "двадцать": 20,
    "тридцать": 30,
    "сорок": 40,
    "пятьдесят": 50,
    "шестьдесят": 60,
    "семьдесят": 70,
    "восемьдесят": 80,
    "девяносто": 90,
}
HUNDREDS = {
    "сто": 100,
    "двести": 200,
    "триста": 300,
    "четыреста": 400,
    "пятьсот": 500,
    "шестьсот": 600,
    "семьсот": 700,
    "восемьсот": 800,
    "девятьсот": 900,
}
SCALES = {
    "тысяча": 1_000,
    "тысячи": 1_000,
    "тысяч": 1_000,
    "миллион": 1_000_000,
    "миллиона": 1_000_000,
    "миллионов": 1_000_000,
}


@dataclass(frozen=True)
class AmountCandidate:
    """Amount candidate with confidence-like priority from local context."""

    value: float
    priority: int


def extract(text: str) -> ExtractedFields:
    """Extract key fields from a document text.

    Missing fields are returned as ``None``. The implementation is deterministic:
    it combines regular expressions for strongly formatted fields with small
    Russian-language parsers for written amounts and month names.
    """

    return {
        "amount": _extract_amount(text),
        "date": _extract_date(text),
        "inn": _extract_inn(text),
        "contractor": _extract_contractor(text),
        "subject": _extract_subject(text),
    }


def _extract_amount(text: str) -> float | None:
    candidates: list[AmountCandidate] = []

    for line in text.splitlines():
        lowered = line.lower()
        priority = max(
            (score for keyword, score in AMOUNT_KEYWORDS if keyword in lowered),
            default=20 if re.search(r"руб|₽|rub", lowered, re.IGNORECASE) else 0,
        )
        if priority == 0:
            continue

        for match in AMOUNT_RE.finditer(line):
            value = _parse_number(match.group(1))
            if value is not None and 100 <= value <= 1_000_000_000:
                candidates.append(AmountCandidate(value=value, priority=priority))

    if candidates:
        best_priority = max(candidate.priority for candidate in candidates)
        best_values = [candidate.value for candidate in candidates if candidate.priority == best_priority]
        return float(max(best_values))

    return _extract_written_amount(text)


def _parse_number(raw: str) -> float | None:
    normalized = raw.replace("\u00a0", " ").strip()
    if "," in normalized and "." in normalized:
        normalized = normalized.replace(",", "")
    elif "," in normalized:
        normalized = normalized.replace(" ", "").replace(",", ".")
    else:
        normalized = normalized.replace(" ", "")

    try:
        return float(normalized)
    except ValueError:
        return None


def _extract_written_amount(text: str) -> float | None:
    amount_phrase_re = re.compile(
        r"((?:[а-яё]+[\s-]+){1,8})(?:рубл(?:ей|я|ь)|руб\.)",
        re.IGNORECASE,
    )
    for match in amount_phrase_re.finditer(text):
        value = _parse_russian_number_words(match.group(1))
        if value:
            return float(value)
    return None


def _parse_russian_number_words(phrase: str) -> int | None:
    tokens = re.findall(r"[а-яё]+", phrase.lower().replace("ё", "е"))
    total = 0
    current = 0
    found = False

    for token in tokens:
        if token in UNITS:
            current += UNITS[token]
            found = True
        elif token in TEENS:
            current += TEENS[token]
            found = True
        elif token in TENS:
            current += TENS[token]
            found = True
        elif token in HUNDREDS:
            current += HUNDREDS[token]
            found = True
        elif token in SCALES:
            total += (current or 1) * SCALES[token]
            current = 0
            found = True

    value = total + current
    return value if found and value > 0 else None


def _extract_date(text: str) -> str | None:
    patterns = [
        r"(?:сч[её]т\s*(?:на оплату)?\s*№?\s*[\w/-]*\s*от\s*)(\d{1,2}[.]\d{1,2}[.]\d{2,4})",
        r"(?:оплата до:\s*)(\d{1,2}/\d{1,2}/\d{2,4})",
        r"(?:№\s*[\w/-]*\s*от\s*)(\d{1,2}\s+(?:января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)\s+\d{4})",
        r"(?:^|\n)\s*от\s*(\d{1,2}\s+(?:января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)\s+\d{4})",
        r"(\d{1,2}[.]\d{1,2}[.]\d{2,4})",
        r"(\d{1,2}/\d{1,2}/\d{2,4})",
        r"(\d{1,2}\s+(?:января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)\s+\d{4})",
    ]

    for pattern in patterns:
        match = _first_non_negated_match(pattern, text)
        if match:
            parsed = _parse_date(match.group(1))
            if parsed:
                return parsed.isoformat()
    return None


def _parse_date(raw: str) -> date | None:
    raw = raw.strip().lower()
    numeric = re.fullmatch(r"(\d{1,2})([./])(\d{1,2})\2(\d{2}|\d{4})", raw)
    if numeric:
        first, separator, second, year_raw = numeric.groups()
        year = int(year_raw) + 2000 if len(year_raw) == 2 else int(year_raw)
        left = int(first)
        right = int(second)
        if separator == "/" and left <= 12 and right <= 12:
            month, day = left, right
        else:
            day, month = left, right
        return _safe_date(year, month, day)

    textual = re.fullmatch(r"(\d{1,2})\s+([а-яё]+)\s+(\d{4})", raw)
    if textual:
        day_raw, month_raw, year_raw = textual.groups()
        return _safe_date(int(year_raw), MONTHS[month_raw], int(day_raw))

    return None


def _safe_date(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _first_non_negated_match(pattern: str, text: str) -> re.Match[str] | None:
    for match in re.finditer(pattern, text, re.IGNORECASE):
        prefix = text[max(0, match.start(1) - 4) : match.start(1)].lower()
        if not re.search(r"не\s*$", prefix):
            return match
    return None


def _extract_inn(text: str) -> str | None:
    match = INN_RE.search(text)
    return match.group(1) if match else None


def _extract_contractor(text: str) -> str | None:
    patterns = [
        r"^\s*((?:ООО|АО|ПАО|ИП)\s+[^,\n]+),\s*ИНН",
        r"(?:Поставщик|Исполнитель|Продавец):\s*([^,\n]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if match:
            return _clean_value(match.group(1))
    return None


def _extract_subject(text: str) -> str | None:
    subject_patterns = [
        r"Предмет:\s*(.+)",
        r"Поставщик обязуется передать[^.\n]*?([а-яё]+ные\s+[а-яё]+[^\n.]+)",
        r"\|\s*\d+\s*\|\s*([^|]+?)\s*\|",
        r"\d+\.\s*([^—\n]+)\s*—",
    ]
    for pattern in subject_patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if match:
            value = _clean_value(match.group(1))
            if len(value) > 3:
                return value
    return None


def _clean_value(value: str) -> str:
    cleaned = re.sub(r"\s+", " ", value).strip(" ,:;")
    cleaned = re.split(r"\s+(?:Покупатель|Заказчик):", cleaned, maxsplit=1)[0]
    return cleaned.strip(" ,:;")
