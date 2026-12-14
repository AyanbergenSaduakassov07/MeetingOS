# Saidkeep: UI/UX audit (before the redesign)

Audited on 2026-12-14 against the scratch demo workspace at 1440 px and 390 px, every route in the sidebar. Severity: **P0** misleads or blocks, **P1** slows the main job, **P2** polish.

## Findings

| # | Sev | Where | Problem | Fix (status) |
|---|---|---|---|---|
| 1 | P0 | Meeting cards | Three separate numbers per claim (confidence, verifier score, status) read as three verdicts; "accuracy" wording implied a measured accuracy we do not have | One verification status chip; scores moved into an "Evidence details" disclosure; wording is "evidence verification" (done) |
| 2 | P0 | Overview | Register counts sat below the fold; the first thing on screen was secondary | Stat tiles first, primary action top-right (done) |
| 3 | P1 | Sidebar | Groups "Record" and "Tools" mixed governance pages with utilities; no search entry point visible | Workspace / Governance / Intelligence groups, "Create new" menu, search row with ⌘K (done) |
| 4 | P1 | Global | Brand lime + near-black looked like a dev tool, not a record system; low-contrast muted text | Evergreen & Porcelain tokens, Stone darkened to #5F6D66 for AA (done) |
| 5 | P1 | Registers | Monospace uppercase table headers hard to scan in Cyrillic | Sentence-case 12 px muted headers (done) |
| 6 | P1 | Actions & commitments | Raw i18n key `followups.kinds.poruchenie` on a filter tab | Added in en/ru/kk (done) |
| 7 | P1 | Meetings list | Cards for a list that is scanned, sorted and compared | Table with sticky header (planned, P1 of the redesign plan) |
| 8 | P1 | Registers | No toolbar: filter, search and count are scattered | Shared register toolbar (planned) |
| 9 | P2 | Overview tiles | "Approved / Pending / Reversed" lack the noun | "Approved decisions" etc. (planned) |
| 10 | P2 | Empty states | Inconsistent tone, some without an action | Title + one sentence + one action; filtered-to-zero shows "Clear filters" (planned) |
| 11 | P2 | Mobile | Sidebar collapses to an icon button with no label | Add visible "Menu" label (planned) |

## Reference patterns used

Collected from public product pages and docs of Linear, Attio, Stripe Dashboard, Granola, Fireflies and Otter (no Figma/Dribbble files copied):

- Sidebar a shade dimmer than content; active row is a raised card.
- Page header: breadcrumb, title, one line of metadata, one primary action top-right.
- Metric tile: small label, 24–28 px tabular value, whole tile is a link.
- Status: dot or tinted chip plus text, never colour alone.
- Tables: 36–40 px rows, 1 px dividers, sentence-case muted headers.
- Meeting page: content left, transcript right, timestamps seek the audio.

## What we do not copy

Fake "AI accuracy 98%" badges, testimonial carousels, usage counters, org switchers without orgs, analytics without data.
