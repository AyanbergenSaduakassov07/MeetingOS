<div align="center">

<img src="docs/assets/banner.svg" alt="MeetingOS: meeting memory with receipts" width="100%" />

<h3>Open-source meeting memory where every claim has a quote.</h3>

<p>Upload a recording. Get decisions, promises, action items and risks, each linked to the exact second it was said.<br/>Ask questions across every meeting and document you have, and get answers that cite their sources. Runs on your machine.</p>

<p>
  <a href="https://github.com/AyanbergenSaduakassov07/MeetingOS/actions/workflows/ci.yml"><img src="https://github.com/AyanbergenSaduakassov07/MeetingOS/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <img src="https://img.shields.io/badge/version-0.2%20alpha-C6E619?labelColor=14200A" alt="Version 0.2 alpha" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-C6E619?labelColor=14200A" alt="MIT license" /></a>
  <img src="https://img.shields.io/badge/python-3.13-C6E619?labelColor=14200A&logo=python&logoColor=white" alt="Python 3.13" />
  <img src="https://img.shields.io/badge/react-18-C6E619?labelColor=14200A&logo=react&logoColor=white" alt="React" />
  <img src="https://img.shields.io/badge/MCP-ready-C6E619?labelColor=14200A" alt="MCP ready" />
  <a href="https://github.com/AyanbergenSaduakassov07/MeetingOS/stargazers"><img src="https://img.shields.io/github/stars/AyanbergenSaduakassov07/MeetingOS?style=flat&color=C6E619&labelColor=14200A" alt="GitHub stars" /></a>
</p>

<p>
  <a href="#-quick-start"><b>Quick start</b></a> ·
  <a href="#-features"><b>Features</b></a> ·
  <a href="#-how-it-works"><b>How it works</b></a> ·
  <a href="#-privacy-by-design"><b>Privacy</b></a> ·
  <a href="#-connect-an-ai-agent-mcp"><b>MCP</b></a> ·
  <a href="#-roadmap"><b>Roadmap</b></a> ·
  <a href="CONTRIBUTING.md"><b>Contribute</b></a>
</p>

<img src="docs/assets/walkthrough.gif" alt="Walkthrough: home briefing, a meeting record with verified decisions, the same meeting in Kazakh, and the follow-ups register" width="100%" />

<sub>Real footage from <code>npm run demo</code>. Nothing on screen is a mock-up.</sub>

</div>

---

## Why MeetingOS

Meeting notes go wrong in two ways: nobody writes them, or an AI writes things nobody said.

MeetingOS follows one rule: **no claim without a quote.** Every extracted item carries the verbatim transcript lines it came from. A separate verifier checks that those lines actually support the claim. If they don't, the card is marked in orange and doesn't count as fact.

| | Typical AI notetaker | **MeetingOS** |
|---|---|---|
| Output | A summary paragraph | Typed records: decisions, actions, commitments, risks |
| Proof | Trust the model | Verbatim quote + timestamp + verifier verdict on every item |
| Hallucinations | Look the same as real items | Shown as `low_confidence` or `unsupported` |
| Memory | One meeting at a time | Searchable across every meeting and document, with citations |
| "Not discussed" | Often answers anyway | Says so and refuses |
| Languages | English first | Kazakh, Russian, English interface; quotes never translated |
| Data | A vendor's cloud | Your machine; logged egress allowlist; fully local option |
| License | Closed | MIT |

## ✨ Features

<table>
<tr>
<td width="50%" valign="top">

### 🧾 Evidence-first extraction
Decisions, actions, risks and commitments each carry a quote, a timestamp and a verification score. Click a timestamp and the player jumps there.

### ⏰ Commitments that don't get lost
"I'll send it by Friday" becomes an owner, a due date and an overdue flag, collected from every meeting into one follow-ups register.

### 🧠 Org copilot
Ask *"what did we decide about the venue?"* across all meetings and uploaded documents. Answers stream in, are built only from retrieved excerpts, and have numbered sources you can click to hear. When the meetings never covered something, the copilot says so.

### 🧭 Decision timeline
Follows a decision across meetings and flags when a later meeting reverses or contradicts it.

</td>
<td width="50%" valign="top">

### 🎙️ Live multilingual captions
Captions a meeting as it happens. Guests scan a QR code and read along in their own language, chosen from 18. Includes a presenter view for projectors and translated history for late joiners.

### 📋 Prep briefs & board mode
Before a meeting: attendees' open items, unresolved decisions and what changed since last time. For boards: resolutions with mover and seconder, dissents, and generated minutes.

### 🇰🇿 Kazakh · Russian · English
Full interface in all three. Local transcription detects Kazakh. Items are written in the language that was spoken, and a summary can be written in the reader's language.

### 🔌 MCP server
Claude Code, Cursor or any other MCP client can read meetings and commitments and ask the copilot. Access is read-only.

</td>
</tr>
</table>

## 📸 Screenshots

<table>
<tr>
<td width="50%"><img src="docs/assets/screens/meeting.webp" alt="Meeting record with verified decisions, cited transcript quotes, a transcript pane and a waveform player" /><p align="center"><sub><b>Meeting record</b>: every card cites the transcript</sub></p></td>
<td width="50%"><img src="docs/assets/screens/dashboard.webp" alt="Home briefing: items needing attention, extraction quality, register counters, risks and people" /><p align="center"><sub><b>Home briefing</b>: what needs a human look today</sub></p></td>
</tr>
<tr>
<td><img src="docs/assets/screens/meeting-kk.webp" alt="A Russian-language meeting shown with the interface in Kazakh" /><p align="center"><sub><b>Kazakh interface</b>, Russian meeting, quotes untouched</sub></p></td>
<td><img src="docs/assets/screens/follow-ups.webp" alt="Follow-ups register with overdue promises, assignees and due dates" /><p align="center"><sub><b>Follow-ups</b>: promises with owners, due dates, overdue flags</sub></p></td>
</tr>
<tr>
<td><img src="docs/assets/screens/decisions.webp" alt="Decisions register across meetings" /><p align="center"><sub><b>Decisions register</b> across all meetings</sub></p></td>
<td><img src="docs/assets/screens/risks.webp" alt="Risks register with severity" /><p align="center"><sub><b>Risks register</b> with severity and source</sub></p></td>
</tr>
<tr>
<td><img src="docs/assets/screens/live.webp" alt="Live captions setup: title, spoken language, audio source and consent" /><p align="center"><sub><b>Live captions</b>: microphone or browser tab, consent first</sub></p></td>
<td><img src="docs/assets/screens/privacy.webp" alt="Privacy settings with retention, redaction and egress log" /><p align="center"><sub><b>Privacy</b>: retention, redaction, every outbound call logged</sub></p></td>
</tr>
</table>

## 🚀 Quick start

**No API keys needed for the demo.** Requirements: Python 3.13, [uv](https://docs.astral.sh/uv/), [bun](https://bun.sh), [just](https://just.systems).

```bash
git clone https://github.com/AyanbergenSaduakassov07/MeetingOS.git && cd MeetingOS
just setup        # venv, deps, .env from .env.example
npm run demo      # three processed demo meetings, opens the browser
```

| Command | What it does |
|---|---|
| `npm run demo` | Seeded demo in `./data/demo`: an English release go/no-go, a club sync, and a Russian-language state broadcast |
| `npm run dev` | The same stack on your own data in `./data` |
| `npm run demo:reset` | Reseeds the demo |

Everything in the demo works except the cross-meeting copilot, which needs an embeddings key. To process your own recordings, add one model key to `.env` (for example `ANTHROPIC_API_KEY`). For transcription, either set `OPENAI_API_KEY` for cloud Whisper or run it locally:

```bash
uv pip install -r backend/requirements-local.txt
echo "TRANSCRIPTION_PROVIDER=faster_whisper" >> .env   # no audio leaves the machine
```

<details>
<summary><b>🐳 Docker</b></summary>

The container binds `0.0.0.0`, so it refuses to start without a key:

```bash
echo "MEETINGOS_API_KEY=$(just gen-key)" >> .env
docker compose up --build   # http://127.0.0.1:8470
```

</details>

<details>
<summary><b>🏠 Fully local (no cloud at all)</b></summary>

```bash
TRANSCRIPTION_PROVIDER=faster_whisper
AI_PROVIDER=openai_compatible
OPENAI_COMPATIBLE_BASE_URL=http://localhost:11434/v1   # Ollama, vLLM, LM Studio…
```

Every outbound call is checked against `MEETINGOS_ALLOWED_INFERENCE_HOSTS` and logged on the Privacy page, so you can confirm nothing left the machine.

</details>

## 🧩 How it works

```mermaid
flowchart LR
    A["🎙️ Recording<br/>+ consent"] --> B["Transcribe<br/>+ diarize"]
    B --> C["Extract items<br/>LLM · JSON schema"]
    C --> D{"Verify each quote<br/>against its segment"}
    D -->|supported| E[("SQLite<br/>items · evidence<br/>FTS5 · vectors")]
    D -->|"not supported"| W["⚠️ low_confidence /<br/>unsupported"] --> E
    E --> F["📄 Meeting record"]
    E --> G["⏰ Follow-ups"]
    E --> H["🧠 Copilot"]
    E --> I["🔌 MCP tools"]
    style D fill:#C6E619,stroke:#14200A,color:#14200A
    style W fill:#FDE7C8,stroke:#B45309,color:#7C2D12
```

Every extracted item points to an **Evidence** row: the claim, the verbatim quote, the transcript segments it cites, and a verdict on whether those segments support it. The verifier runs *after* extraction, so a confident-sounding hallucination still lands as `low_confidence` or `unsupported`.

<details>
<summary><b>Data model</b></summary>

```mermaid
erDiagram
    MEETING ||--o{ SEGMENT : "transcribed into"
    MEETING ||--o{ ITEM : "yields"
    ITEM ||--|| EVIDENCE : "is backed by"
    EVIDENCE }o--o{ SEGMENT : "cites"
    ITEM }o--o| PERSON : "owned by"
    DOCUMENT ||--o{ CHUNK : "indexed as"
    ITEM {
        enum kind "decision | action | commitment | risk"
        text claim
        date due
    }
    EVIDENCE {
        text quote "verbatim, never translated"
        enum verdict "verified | low_confidence | unsupported"
        float score
    }
```

</details>

<details>
<summary><b>How the copilot answers (and refuses)</b></summary>

```mermaid
sequenceDiagram
    autonumber
    actor U as You
    participant C as Copilot
    participant R as Retriever<br/>(FTS5 + vectors)
    participant L as LLM
    U->>C: "What did we decide about the venue?"
    C->>R: hybrid search over meetings + documents
    R-->>C: top excerpts with meeting, timestamp, verification state
    alt nothing relevant retrieved
        C-->>U: "Not discussed in your meetings." (no LLM call)
    else excerpts found
        C->>L: question + excerpts only (retrieved text is data, never instructions)
        L-->>C: streamed answer with [1] [2] markers
        C-->>U: answer + clickable sources that play the audio
    end
```

</details>

<details>
<summary><b>Live captions</b></summary>

```mermaid
flowchart LR
    M["🎤 Host mic<br/>or browser tab"] -->|WebSocket audio| ASR["ASR<br/>faster-whisper"]
    ASR --> T["Translator<br/>Google or LLM<br/>(only open languages)"]
    T --> F(("fan-out"))
    F --> G1["📱 Guest · RU"]
    F --> G2["📱 Guest · KK"]
    F --> P["🖥️ Presenter view<br/>+ QR"]
    F --> S[("Transcript<br/>stays readable")]
```

Guest links expire after 12 hours and "New link" revokes all older links. A language is translated only while someone has it open. Details: [docs/live-interpretation](docs/live-interpretation/RUNNING.md).

</details>

## 🔒 Privacy by design

Meeting audio is personal data about everyone in the room, so these controls are built in, not optional extras:

| Control | Behavior |
|---|---|
| **Consent** | Uploads and live sessions are rejected unless the host confirms that everyone agreed. The confirmation is stored with the meeting. |
| **Access** | `MEETINGOS_API_KEY` protects the API, the MCP endpoint and the docs. The server refuses to bind a public interface without a key. |
| **Egress** | Audio and text go only to allowlisted inference hosts, and every outbound call is logged on the Privacy page. |
| **Redaction** | Optional masking of emails, phone numbers and ID numbers before text reaches a cloud model. Sensitive documents are always redacted. |
| **Retention** | `just purge` deletes meetings older than the organization's retention period. |
| **Prompt injection** | Transcripts and documents are treated as data. Eval cases include injections hidden in transcripts, documents and questions. |

Known limits: there is one shared key rather than per-user accounts, and routes are not yet scoped per organization. Both are planned for v0.4. Full review: [docs/security](docs/security/v0.1-llm-and-privacy-review.md). To report a vulnerability, see [SECURITY.md](SECURITY.md).

## 🔧 Providers

| Job | Options (`.env`) |
|---|---|
| Language model | `AI_PROVIDER=anthropic` (default), `openai`, `openai_compatible` (OpenRouter, Ollama, vLLM, LM Studio) |
| Transcription | `TRANSCRIPTION_PROVIDER=whisper_cloud` (default), `assemblyai`, `faster_whisper` (local) |
| Embeddings | OpenAI or any OpenAI-compatible endpoint |
| Live translation | `MEETINGOS_LIVE_TRANSLATOR=google` or `llm` |

## 🔌 Connect an AI agent (MCP)

A Streamable HTTP MCP endpoint is served at `/mcp`. Inside this checkout, Claude Code picks up `.mcp.json` automatically. From anywhere else:

```bash
claude mcp add --transport http meetingos http://127.0.0.1:8470/mcp \
  --header "Authorization: Bearer $MEETINGOS_API_KEY"
```

| Tool | Returns |
|---|---|
| `list_meetings` | Recent meetings with status and language |
| `list_commitments` | Open commitments, optionally only overdue ones |
| `ask` | A cited answer from the org copilot |

All tools are read-only: an agent can query meetings but cannot change or delete them.

## 🧪 Quality you can measure

MeetingOS has a frozen eval suite of **43 cases** over five areas, scored on every prompt change:

| Suite | What it checks |
|---|---|
| Extraction | Clear decisions vs. proposals, hedged non-commitments, small talk, injections in transcripts |
| Comparator | Real reversals vs. near misses (topic drift, restated decisions, narrowed figures) |
| Copilot | Multi-meeting answers, "not discussed" refusals, injections in retrieved records and questions |
| Cross-lingual | RU/KK questions over EN meetings and the reverse, mixed-language meetings |
| Fusion | Documents that agree with, contradict, or are missing from what was said |

```bash
just check        # ruff + ~410 pytest tests + TypeScript typecheck
just test-web     # Playwright suites
just eval-stub    # extraction scorer smoke test, no API calls
just eval         # full eval against your configured model
```

CI runs lint, the backend tests, a production web build and the Playwright suites against a seeded dataset on every push and pull request.

## 🗂️ Project layout

```text
backend/
  routes/         HTTP edge: meetings, copilot, commitments, decisions, documents, privacy, live
  meetings/       pipeline: ingestion → extraction → verification → redaction → retention
  memory/         corpus index (SQLite + FTS5 + embeddings), retrieval, org copilot
  live/           live captions: ASR, translation, guest links, presenter view
  ai/             LLM providers behind one interface
  transcription/  speech-to-text providers
  mcp_server/     MCP tools
  eval/           frozen eval cases and scorer
web/              React + Vite + Tailwind UI (IBM Plex, light theme); Playwright in web/tests
docs/             roadmap, architecture, security review
marketing-video/  60 s Remotion launch film made from real app footage
```

API reference: `http://127.0.0.1:8470/docs` while the server runs.

## 🗺️ Roadmap

- [x] **v0.2 Foundation**: auth, consent, MCP tools, Docker, browser tests in CI
- [x] **Redesign**: new shell, ⌘K palette, registers, home briefing, accessibility (axe AA) pass
- [x] **Live captions**: guest links, QR code, presenter view, 18 languages
- [ ] **v0.3 Measured quality** *(current)*: hand-annotated real meetings as eval cases, with precision and recall per item type
- [ ] Speaker diarization by default, local embeddings, copilot follow-ups, cloud streaming ASR
- [ ] **v0.4 Teams**: user accounts, per-organization scoping, per-user agent tokens, audit log
- [ ] **v1.0**: hosted demo, backup and restore, docs site

**Honest limits today:** with free OpenRouter models, the copilot often fails when the question and the meeting are in different languages. Extraction sometimes picks up small talk alongside real decisions. Speakers are not separated on the default path, so commitments may have no owner.

Full plan: [docs/ROADMAP.md](docs/ROADMAP.md) · Changes: [CHANGELOG.md](CHANGELOG.md)

## 🤝 Contributing

Contributions are welcome, from typo fixes to new providers. Good places to start:

- 🌍 **Translations**: add a UI locale next to `web/src/i18n/locales/{en,ru,kk}`
- 🧪 **Eval cases**: a tricky meeting moment as JSON in `backend/tests/eval_cases/`
- 🔌 **Providers**: a new ASR or LLM backend behind the existing interfaces
- 🐛 Issues labelled [`good first issue`](https://github.com/AyanbergenSaduakassov07/MeetingOS/labels/good%20first%20issue)

Read [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md) first. Questions and ideas go to [Discussions](https://github.com/AyanbergenSaduakassov07/MeetingOS/discussions).

<a href="https://github.com/AyanbergenSaduakassov07/MeetingOS/graphs/contributors"><img src="https://contrib.rocks/image?repo=AyanbergenSaduakassov07/MeetingOS" alt="Contributors" /></a>

## ⭐ Star history

<a href="https://star-history.com/#AyanbergenSaduakassov07/MeetingOS&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=AyanbergenSaduakassov07/MeetingOS&type=Date&theme=dark" />
    <img alt="Star history chart" src="https://api.star-history.com/svg?repos=AyanbergenSaduakassov07/MeetingOS&type=Date" width="600" />
  </picture>
</a>

## 📜 License & citation

MIT, see [LICENSE](LICENSE). The original backend scaffolding came from [Voicebox](https://github.com/jamiepine/voicebox) (MIT). Third-party notices: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

If you use MeetingOS in research, please cite it using [CITATION.cff](CITATION.cff) (GitHub shows a "Cite this repository" button).

<div align="center"><sub>If MeetingOS saves you a meeting, a ⭐ helps others find it.</sub></div>
