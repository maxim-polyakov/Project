"""Subject compliance checks for subsidized agricultural loans."""

from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Category:
    """Allowed agricultural expense category."""

    name: str
    keywords: tuple[str, ...]
    reason: str


ALLOWED_CATEGORIES: tuple[Category, ...] = (
    Category(
        "агрохимия",
        ("удобр", "карбамид", "кас-32", "агрохим", "гербицид", "фунгицид", "средств защиты растений"),
        "агрохимия и средства защиты растений используются в сельхозпроизводстве",
    ),
    Category(
        "семена",
        ("семян", "семена", "посев", "подсолнечник", "посевная партия"),
        "семена относятся к прямым сельхоз-нуждам",
    ),
    Category(
        "техника и запчасти",
        ("трактор", "комбайн", "сельскохозяйственной техники", "запасных частей", "мтз", "john deere"),
        "сельхозтехника и запчасти нужны для производства и уборки урожая",
    ),
    Category(
        "топливо",
        ("дизель", "топлив", "гсм"),
        "топливо используется для работы сельхозтехники",
    ),
    Category(
        "полевые работы",
        ("работ на пол", "внесение", "обработка почвы", "агроном", "урожая", "уборки урожая"),
        "работы на полях и агрономическое сопровождение связаны с сельхоз-деятельностью",
    ),
    Category(
        "страхование урожая",
        ("страхование урожая", "погодных условий"),
        "страхование урожая защищает сельхозпроизводственный риск",
    ),
    Category(
        "логистика сельхозтоваров",
        ("доставка удобр", "транспортные услуги по доставке удобр", "перевозка урожая"),
        "логистика сельхозтоваров допустима как сопутствующая сельхоз-операция",
    ),
)

DENY_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("офис", "офисные расходы не относятся к сельхоз-деятельности"),
    ("канцеляр", "канцелярские товары не относятся к сельхоз-деятельности"),
    ("мебел", "офисная мебель не относится к сельхоз-деятельности"),
    ("юридическ", "юридические услуги не являются целевыми сельхоз-нуждами"),
    ("консультацион", "общие консультационные услуги не являются целевыми сельхоз-нуждами"),
    ("сайт", "разработка сайта не относится к сельхоз-деятельности"),
    ("seo", "SEO-продвижение не относится к сельхоз-деятельности"),
    ("клининг", "клининг административного здания не относится к сельхоз-деятельности"),
    ("административ", "административные расходы не относятся к сельхоз-деятельности"),
    ("обучение", "обучение персонала не относится к прямым целевым расходам программы"),
)


def check_subject(subject: str) -> tuple[bool, float, str]:
    """Check whether a payment subject matches agricultural loan purposes."""

    normalized = _normalize(subject)
    if not normalized:
        return False, 0.0, "предмет оплаты пустой"

    deny_matches = [(keyword, reason) for keyword, reason in DENY_KEYWORDS if keyword in normalized]
    category, positive_hits = _best_allowed_category(normalized)

    if deny_matches and not _has_specific_agricultural_context(normalized):
        reason = deny_matches[0][1]
        return False, 0.91, reason

    if category and positive_hits:
        confidence = min(0.95, 0.58 + 0.11 * len(positive_hits))
        if deny_matches:
            confidence = min(confidence, 0.68)
        matched_words = ", ".join(sorted(set(positive_hits))[:3])
        explanation = f"{matched_words} относятся к категории '{category.name}': {category.reason}"
        return True, round(confidence, 2), explanation

    if deny_matches:
        return False, 0.91, deny_matches[0][1]

    return False, 0.55, "не найдено признаков разрешённых сельхоз-категорий"


def _best_allowed_category(text: str) -> tuple[Category | None, list[str]]:
    best_category: Category | None = None
    best_hits: list[str] = []
    for category in ALLOWED_CATEGORIES:
        hits = [keyword for keyword in category.keywords if keyword in text]
        if len(hits) > len(best_hits):
            best_category = category
            best_hits = hits
    return best_category, best_hits


def _has_specific_agricultural_context(text: str) -> bool:
    return bool(
        re.search(
            r"сельхоз|сельскохозяйствен|удобр|урожа|трактор|комбайн|агроном",
            text,
        )
    )


def _normalize(value: str) -> str:
    lowered = value.lower().replace("ё", "е")
    return re.sub(r"\s+", " ", lowered)
