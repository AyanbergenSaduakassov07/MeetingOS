"""Speaker labels and ownership scoped to a meeting's organization."""

from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import config
from ..database import Evidence, Meeting, Speaker, TranscriptSegment, User


def transcript_segments(db: Session, meeting_id: str) -> list[TranscriptSegment] | None:
    meetings = db.query(Meeting).filter_by(id=meeting_id)
    if org_id := config.pinned_org_id():
        meetings = meetings.filter_by(org_id=org_id)
    meeting = meetings.first()
    if meeting is None:
        return None
    return (
        db.query(TranscriptSegment)
        .join(Meeting)
        .filter(TranscriptSegment.meeting_id == meeting.id, Meeting.org_id == meeting.org_id)
        .order_by(TranscriptSegment.sequence)
        .all()
    )


def rename_speaker(db: Session, *, org_id: str, meeting_id: str, speaker_id: str, display_label: str) -> Speaker | None:
    pinned_org = config.pinned_org_id()
    if pinned_org and pinned_org != org_id:
        return None
    speaker = (
        db.query(Speaker)
        .join(Meeting)
        .filter(Speaker.id == speaker_id, Speaker.meeting_id == meeting_id, Meeting.org_id == org_id)
        .first()
    )
    if speaker is None:
        return None
    speaker.display_label = display_label
    speaker.is_confirmed = True
    db.commit()
    return speaker


def find_owner_speaker(db: Session, meeting: Meeting, name: str | None) -> Speaker | None:
    if not name or not name.strip():
        return None
    matches = (
        db.query(Speaker)
        .join(Meeting)
        .filter(
            Speaker.meeting_id == meeting.id,
            Meeting.org_id == meeting.org_id,
            func.unicode_casefold(Speaker.display_label) == name.strip().casefold(),
        )
        .limit(2)
        .all()
    )
    return matches[0] if len(matches) == 1 else None


def owner_display_name(evidence: Evidence | None, user: User | None) -> str | None:
    if evidence is not None and evidence.owner_speaker is not None:
        return evidence.owner_speaker.display_label
    return user.full_name if user is not None else None
