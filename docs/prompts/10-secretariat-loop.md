# 10 · Secretariat loop: протокол → поручения → контроль исполнения → справка (A1 G2 G3 G4 I5 I7 G8)

**Goal:** the Kazakhstan wedge, end to end, for a corporate secretary.

**Do:**
1. Протокол templates (`MeetingTemplate`): правление, совещание, комитет; KK and RU; numbered поручения with responsible person, co-executors, deadline and control officer.
2. Vague-commitment detector (I5): flags "проработать", "рассмотреть" and "we'll look into it" with no owner or date; the chair confirms before approval.
3. Chaser agent (G2): schedule (T-2d, due, overdue +1/+3) via Telegram/Bitrix/email; collects status replies; escalates to the control officer then the chair.
4. Agenda agent (G3): next meeting agenda from open/overdue items.
5. Report agent (G4): weekly execution report and a semi-annual "справка об исполнении поручений" in the corporate format, as DOCX/PDF, AI-labelled until approved.
6. Executive digest (I7) weekly.
7. `agent_runs` table: every agent action links to the trigger record and the approving human (G8).
8. Pilot metrics page: % of поручения with an owner and deadline within 24 h, overdue %, median time to signed протокол.

**Accept:** an end-to-end test on a seeded RU meeting; scheduler unit tests with a frozen clock; metrics computed from `record_events`; en/ru/kk.
