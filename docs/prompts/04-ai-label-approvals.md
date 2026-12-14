# 04 · AI label, approvals and minutes editor, KK state-language version (P6 U5 G5)

**Goal:** every generated artifact (minutes, letter, report) is labelled "AI-drafted, not approved" until a named person approves it. This is required by Kazakhstan AI Law 230-VIII and EU AI Act transparency rules.

**Do:**
1. `approvals` table: artifact type/id, version, state `draft → in_review → approved → signed`, approver(s), comment, hash of the approved text.
2. Minutes editor: edit the generated minutes with tracked changes (diff vs AI draft kept), "send for review" to named reviewers, approve. Approved text is frozen; edits create a new version.
3. Visible AI label on drafts in UI, Markdown/PDF export and API payloads; removed only on approval (label then says "AI-assisted, approved by X on date").
4. Translation agent (G5): one click produces the Kazakh (or chosen) version, marked as a translation of version N and approved separately.

**Accept:** tests for state transitions and hash freeze; Playwright: draft → review → approve shows the label change; export contains the label; en/ru/kk strings.
