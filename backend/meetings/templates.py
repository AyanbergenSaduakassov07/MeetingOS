# ruff: noqa: RUF001
"""Seed and list an organization's protocol templates."""

from sqlalchemy import literal, select
from sqlalchemy.orm import Session

from ..database import MeetingTemplate

SEED = {
    "Заседание правления": {
        "ru": [
            "Открытие заседания и проверка кворума",
            "Утверждение повестки дня",
            "Доклады членов правления",
            "Решения, сроки исполнения и ответственные",
            "Разное",
        ],
        "kk": [
            "Отырысты ашу және кворумды тексеру",
            "Күн тәртібін бекіту",
            "Басқарма мүшелерінің баяндамалары",
            "Шешімдер, орындалу мерзімдері және жауаптылар",
            "Өзге мәселелер",
        ],
        "en": [
            "Opening and quorum check",
            "Approval of the agenda",
            "Reports from board members",
            "Decisions, deadlines, and owners",
            "Any other business",
        ],
    },
    "Совещание": {
        "ru": [
            "Открытие совещания и проверка кворума при необходимости",
            "Обсуждение вопросов повестки дня",
            "Доклады о ходе работ",
            "Решения, сроки исполнения и ответственные",
            "Разное",
        ],
        "kk": [
            "Кеңесті ашу және қажет болса кворумды тексеру",
            "Күн тәртібіндегі мәселелерді талқылау",
            "Жұмыс барысы туралы баяндамалар",
            "Шешімдер, орындалу мерзімдері және жауаптылар",
            "Өзге мәселелер",
        ],
        "en": [
            "Opening and quorum check if required",
            "Discussion of agenda items",
            "Progress reports",
            "Decisions, deadlines, and owners",
            "Any other business",
        ],
    },
    "Заседание комитета": {
        "ru": [
            "Открытие заседания и проверка кворума",
            "Рассмотрение вопросов повестки дня",
            "Доклады членов комитета",
            "Решения комитета, сроки исполнения и ответственные",
            "Разное",
        ],
        "kk": [
            "Отырысты ашу және кворумды тексеру",
            "Күн тәртібіндегі мәселелерді қарау",
            "Комитет мүшелерінің баяндамалары",
            "Комитет шешімдері, орындалу мерзімдері және жауаптылар",
            "Өзге мәселелер",
        ],
        "en": [
            "Opening and quorum check",
            "Review of agenda items",
            "Reports from committee members",
            "Committee decisions, deadlines, and owners",
            "Any other business",
        ],
    },
}


def ensure_templates(db: Session, org_id: str) -> int:
    table = MeetingTemplate.__table__
    org_names = select(table.c.name).where(table.c.org_id == org_id)
    existing = set(db.scalars(org_names))
    created = 0
    for name, translations in SEED.items():
        if name in existing:
            continue
        agenda = [dict(zip(translations, items, strict=True)) for items in zip(*translations.values(), strict=True)]
        # Recheck inside the SQLite write so concurrent requests cannot both insert the same name.
        values = select(literal(org_id), literal(name), literal(agenda, table.c.agenda.type)).where(
            ~org_names.where(table.c.name == name).exists()
        )
        insert = table.insert().from_select(["org_id", "name", "agenda"], values)
        created += db.execute(insert).rowcount
    if created:
        db.commit()
    return created


def list_templates(db: Session, org_id: str, language: str) -> list[dict]:
    templates = db.scalars(
        select(MeetingTemplate)
        .where(MeetingTemplate.org_id == org_id)
        .order_by(MeetingTemplate.name, MeetingTemplate.id)
    )
    return [
        {
            "id": template.id,
            "name": template.name,
            "agenda": [item.get(language, item) if isinstance(item, dict) else item for item in template.agenda or []],
        }
        for template in templates
    ]
