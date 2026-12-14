# 16 · Global capture: Zoom RTMS, Teams transcripts, Meet, email/Telegram ingest, Slack/Teams bot (C7 C8 C9 C13 X10)

**Do (each as a connector on the SDK from 08):**
1. Zoom RTMS: receive live audio/transcript streams into the existing live pipeline (docs: developers.zoom.us/docs/rtms). Marketplace app config documented.
2. Teams: Graph `getAllTranscripts` with delta/change notifications → import meetings + transcripts (organizer consent; respect `GraphAccessToTranscriptsDisabled`).
3. Google Meet: `conferenceRecords.transcripts.entries` ingest within 30 days.
4. Email (forward-to address, IMAP) and Telegram thread forwarding → written agreements become records.
5. Slack and Teams chat bot mirroring the Telegram bot commands.

**Accept:** recorded-fixture tests per connector; the update to ROADMAP "Not planned" is respected (RTMS is a stream, not a visible bot; consent per C16).
