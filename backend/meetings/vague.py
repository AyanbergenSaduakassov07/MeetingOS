"""Vague-commitment detector: a поручение the chair should sharpen before approving it.

Pure text rules for Russian, Kazakh and English. A vague verb ("проработать", "look into") is only a problem when
no owner or no date backs it up, so a firm "рассмотреть заявку до 5 января" with a named owner passes.
"""

from __future__ import annotations

import re

VAGUE_KINDS = frozenset({"action_item", "poruchenie", "commitment"})

_VERB = re.compile(
    r"\b(проработ|рассмотр|изуч|проанализир|обсуд|продума|ознаком|подума"  # ru
    r"|қарастыр|зертте|пысықта|талқыла"  # kk
    r"|look(?:ing)?\s+into|consider|explore|investigate|think\s+about|try\s+to|work\s+on)",
    re.IGNORECASE,
)
_TIME = re.compile(
    r"(по\s+возможности|при\s+возможности|по\s+мере\s+(?:необходимости|возможности)|в\s+ближайшее\s+время"
    r"|в\s+кратчайшие\s+сроки|своевременно|мүмкіндігінше|жақын\s+арада"
    r"|as\s+soon\s+as\s+possible|\basap\b|when\s+possible|at\s+some\s+point|in\s+due\s+course)",
    re.IGNORECASE,
)


def vague_flags(text: str, *, has_owner: bool, has_due: bool) -> list[str]:
    """Reason codes, empty when the commitment is sharp: no_owner, no_deadline, vague_verb, vague_time."""
    flags = []
    if not has_owner:
        flags.append("no_owner")
    if not has_due:
        flags.append("no_deadline")
    if (not has_owner or not has_due) and _VERB.search(text):
        flags.append("vague_verb")
    if not has_due and _TIME.search(text):
        flags.append("vague_time")
    return flags
