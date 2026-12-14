# Saidkeep: product strategy

**Saidkeep keeps the decisions, commitments and risks from your meetings, each linked to the moment it was said.**
Tagline: *What matters, stays.* Supporting lines: *Meetings end. Knowledge stays.* · *Every decision. On record.*

Saidkeep was called MeetingOS until December 2026. The strategy itself is the one set on 2026-12-13 (decision and commitment OS, ledger core first, see `docs/strategy/`); this file records what the rename changes and what it does not.

## Why rename

- "MeetingOS" names the input (meetings) and claims a category (OS) the product does not yet fill. Buyers file it next to notetakers.
- "Saidkeep" names the job: keep what was said, with proof. It reads the same in English, Russian and Kazakh sales calls and has no conflicting meaning in either.
- The product's differentiator is evidence: every record links to the second it was said, an AI check classifies whether the quote supports the claim, and a person approves it. The name points there.

## Who it is for

| Buyer | Job | Screen that answers it |
|---|---|---|
| Chief of staff, PMO, corporate secretary | Know what was decided and who owes what | Overview, Decisions, Actions & commitments |
| Executive | Check that a decision is real before acting on it | Meeting record with quote, timestamp and evidence status |
| Compliance / internal audit | Show where a record came from | Evidence review, approval trail |
| Team lead | Prepare for the next meeting | Prepare (brief) |

Markets: Kazakhstan first (kk/ru/en meetings, data residency matters), then CIS and English-speaking teams.

## Positioning

| Notetakers (Otter, Fireflies, tl;dv) | Saidkeep |
|---|---|
| Summaries of one meeting | A register across meetings: decisions, commitments, risks |
| AI output is final | AI drafts, a person approves; AI verification and human approval are shown separately |
| "Accuracy" claims | Evidence status per claim, with the quote and timestamp |
| English first | Kazakh, Russian, English as equals |

We never claim accuracy figures, customer logos, testimonials or usage numbers we do not have.

## Information architecture

- **Workspace:** Overview, Meetings, Prepare, Live sessions
- **Governance:** Decisions, Actions & commitments, Risks, Evidence review
- **Intelligence:** Ask Saidkeep, Knowledge
- **Administration:** Settings (privacy, providers), language

No Inbox, org switcher or Analytics page until the backend can fill them with real data.

## What stays named MeetingOS (on purpose)

Environment variables (`MEETINGOS_*`), storage keys (`meetingos:*`), database file name, API paths, Python packages, the MCP server name `meetingos` and the GitHub repository. Renaming them would break existing installs and agent configs for no user-visible gain. They can move behind aliases in a later major version.

## Next product bets (from the roadmap, unchanged)

1. Ledger core: one record model for decisions, poruchenie, commitments, risks (P1).
2. Approval flow for minutes and records (P1).
3. Telegram and MCP v2 delivery (P2).
4. Kazakh voice output for live sessions, the gap against Sayo (P3).
