# ruff: noqa: RUF001
"""Consent engine: per-jurisdiction notice text, consent log, and off-the-record gaps."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..database import ConsentRecord, OffRecordGap, TranscriptSegment

JURISDICTIONS = ("KZ", "RU", "EU", "US", "default")
LANGS = ("en", "ru", "kk")
NOTICE_VERSION = "v1"

_NOTICES: dict[str, dict[str, str]] = {
    "KZ": {
        "en": "This meeting is recorded and transcribed. Under the Law of Kazakhstan on Personal Data, your voice is processed only with your consent.",
        "ru": "Эта встреча записывается и расшифровывается. По закону Республики Казахстан о персональных данных ваш голос обрабатывается только с вашего согласия.",
        "kk": "Бұл кездесу жазылады және мәтінге айналдырылады. Қазақстанның дербес деректер туралы заңына сәйкес даусыңыз тек сіздің келісіміңізбен өңделеді.",
    },
    "RU": {
        "en": "This meeting is recorded and transcribed. Under Russian Federal Law 152-FZ, your voice is processed only with your written or explicit consent.",
        "ru": "Эта встреча записывается и расшифровывается. В соответствии с ФЗ-152 ваш голос обрабатывается только с вашего явного согласия.",
        "kk": "Бұл кездесу жазылады және мәтінге айналдырылады. РФ-тың 152-ФЗ заңына сәйкес даусыңыз тек сіздің нақты келісіміңізбен өңделеді.",
    },
    "EU": {
        "en": "This meeting is recorded and transcribed. Under the GDPR we process your voice on the basis of your consent, which you may withdraw at any time.",
        "ru": "Эта встреча записывается и расшифровывается. Согласно GDPR мы обрабатываем ваш голос на основании вашего согласия, которое можно отозвать в любой момент.",
        "kk": "Бұл кездесу жазылады және мәтінге айналдырылады. GDPR бойынша даусыңыз сіздің келісіміңіз негізінде өңделеді, оны кез келген уақытта қайтарып алуға болады.",
    },
    "US": {
        "en": "This meeting is recorded and transcribed. Some US states require every participant to consent to recording; by staying you agree.",
        "ru": "Эта встреча записывается и расшифровывается. В ряде штатов США требуется согласие всех участников на запись; оставаясь, вы соглашаетесь.",
        "kk": "Бұл кездесу жазылады және мәтінге айналдырылады. АҚШ-тың кейбір штаттарында жазуға барлық қатысушылардың келісімі қажет; қалсаңыз, келісесіз.",
    },
    "default": {
        "en": "This meeting is recorded and transcribed. By taking part you consent to this.",
        "ru": "Эта встреча записывается и расшифровывается. Участвуя, вы соглашаетесь с этим.",
        "kk": "Бұл кездесу жазылады және мәтінге айналдырылады. Қатысу арқылы сіз осымен келісесіз.",
    },
}

_OFF_RECORD = {
    "en": ("off the record", "stop recording", "don't record"),
    "ru": ("не записывать", "не записывай", "без записи", "стоп запись"),
    "kk": ("жазбаңыз", "жазба жоқ", "жазуды тоқтат", "жазба болмасын"),
}


class ConsentError(ValueError):
    """The request is not a valid consent record or gap."""


def notice_text(jurisdiction: str | None, lang: str | None) -> dict[str, str]:
    """Notice for a jurisdiction (unknown falls back to default) in lang (unknown falls back to en)."""
    key = (jurisdiction or "").upper() if (jurisdiction or "").upper() in _NOTICES else "default"
    code = lang if lang in LANGS else "en"
    return {"jurisdiction": key, "lang": code, "version": f"{NOTICE_VERSION}-{key}", "text": _NOTICES[key][code]}


def record_consent(
    db: Session,
    *,
    org_id: str,
    meeting_id: str,
    notice_version: str,
    granted: bool,
    user_id: str | None = None,
    participant_name: str | None = None,
    participant_email: str | None = None,
) -> ConsentRecord:
    if not (user_id or (participant_name or "").strip() or (participant_email or "").strip()):
        raise ConsentError("Name, email or user is required to record consent")
    row = ConsentRecord(
        org_id=org_id,
        meeting_id=meeting_id,
        user_id=user_id,
        participant_name=(participant_name or "").strip() or None,
        participant_email=(participant_email or "").strip() or None,
        notice_version=notice_version,
        granted=granted,
    )
    db.add(row)
    db.commit()
    return row


def list_consents(db: Session, meeting_id: str, org_id: str) -> list[ConsentRecord]:
    return (
        db.query(ConsentRecord).filter_by(meeting_id=meeting_id, org_id=org_id).order_by(ConsentRecord.created_at).all()
    )


def add_gap(
    db: Session,
    *,
    org_id: str,
    meeting_id: str,
    start_s: float,
    end_s: float,
    reason: str | None,
    created_by: str | None,
) -> OffRecordGap:
    if start_s < 0 or end_s <= start_s:
        raise ConsentError("A gap needs 0 <= start_s < end_s")
    row = OffRecordGap(
        org_id=org_id, meeting_id=meeting_id, start_s=start_s, end_s=end_s, reason=reason, created_by=created_by
    )
    db.add(row)
    db.commit()
    return row


def list_gaps(db: Session, meeting_id: str, org_id: str) -> list[OffRecordGap]:
    return db.query(OffRecordGap).filter_by(meeting_id=meeting_id, org_id=org_id).order_by(OffRecordGap.start_s).all()


def in_gap(db: Session, meeting_id: str, t: float) -> bool:
    """True when second ``t`` falls inside an off-the-record gap of the meeting."""
    return (
        db.query(OffRecordGap)
        .filter(OffRecordGap.meeting_id == meeting_id, OffRecordGap.start_s <= t, OffRecordGap.end_s > t)
        .first()
        is not None
    )


def drop_gapped(db: Session, meeting_id: str, segments: list[TranscriptSegment]) -> list[TranscriptSegment]:
    """Segments that do not overlap any off-the-record gap."""
    gaps = db.query(OffRecordGap).filter_by(meeting_id=meeting_id).all()
    return [s for s in segments if not any(s.start_ms < g.end_s * 1000 and s.end_ms > g.start_s * 1000 for g in gaps)]


def is_off_record_command(text: str, lang: str | None = None) -> bool:
    """Whether an utterance asks to stop recording; checks lang's phrases, or all when lang is unknown."""
    lowered = " ".join(text.casefold().split())
    phrases = _OFF_RECORD.get(lang or "") or [p for group in _OFF_RECORD.values() for p in group]
    return any(p in lowered for p in phrases)
