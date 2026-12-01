# Upstream audit — media, ASR, distribution (2026-11-26)

Shallow clones in this directory; nothing installed or executed. Facts from code at the pinned SHA; "unverified" where not checked.

| Repo | SHA (date) | License | Verdict |
|---|---|---|---|
| wquguru/cicada | be9785d (2026-11-25), 3.4k★ | Apache-2.0 | REFERENCE ONLY |
| QuentinFuxa/WhisperLiveKit | edcbaef (2026-11-22), 11.3k★ | Apache-2.0 | USE AS SERVICE (optional) |
| livekit/livekit | 8179b3a (v1.13.11), 22.4k★ | Apache-2.0 (Go) | USE AS SERVICE — later, for translated audio |
| livekit-examples/live-translated-captioning | 10da3a9 (2026-10-29) | **no LICENSE** | REFERENCE ONLY (cannot copy) |
| livekit-examples/gemini-live-translate | 4fe4eac (2026-10-22) | MIT | VENDOR AND ADAPT (router pattern, later) |

## Cicada
- All claimed components exist as files in `Sources/Cicada/` (macOS only): ListenEngine, SpeakEngine, Translator, AudioRouter, VirtualMic, Ling (LingClient), SpeakerID, SessionStore. Class names inside not individually confirmed.
- Separate native apps per OS: macOS Swift (≥14.4; Package.swift has only executableTargets — **no library product**), Linux Python/GTK, Windows C#, plus Android/iOS.
- macOS capture: CoreAudio process tap, `SystemAudioTap.swift`.
- Virtual mic: BlackHole 2ch (**GPL-3.0**) downloaded at install from existential.audio, not bundled (`VirtualMic.swift:42`). Windows: VB-Cable (proprietary) downloaded on demand. Linux: PulseAudio null-sink, no driver.
- Speaker-ID weights: WeSpeaker ResNet34-LM, CC BY 4.0, trained on VoxCeleb (commercial terms of training data unverified).
- Reuse: at most `SystemAudioTap.swift` and the Linux null-sink recipe as reference (Apache-2.0 permits vendoring with notice). Never bundle BlackHole or VB-Cable.

## WhisperLiveKit
- PyPI `whisperlivekit` 0.2.28, Python >=3.11,<3.14, CLI `wlk`. Base deps pull torch + faster-whisper. Apple Silicon extras: mlx-whisper, voxtral-mlx, nemotron-mlx.
- WebSocket `/asr`: binary audio (WebM, or PCM s16le with `--pcm-input`). Also `/v1/listen` Deepgram-compatible.
- Messages: first `{"type":"config"}`; then state `{status, lines:[{speaker,text,start,end,translation?}], buffer_transcription, ...}`. Partial = `buffer_transcription`; final = `lines` (resent whole each update). `?mode=diff` gives snapshot/diff. Terminal: `ready_to_stop`, `error`.
- VAD Silero; diarization Sortformer (NVIDIA NeMo, default) or Diart (pyannote, Python <3.13).
- ~28 pytest files. Auth off by default (`--api-token`).
- Optional model red flags: NLLB weights CC-BY-NC (upstream), pyannote gated, Sortformer NVIDIA license (unverified), FunASR own MODEL_LICENSE.
- Use: separate venv, pinned, `--pcm-input --api-token --cors-origins --max-concurrent-sessions`; small/base or mlx-whisper on the Air; no diarization/NLLB.

## LiveKit
- Server and SDKs Apache-2.0: livekit-api 2.0.1, livekit-agents 1.9.0, livekit-client 2.25.0. Self-hostable; Cloud optional. TURN/Redis needs unverified.
- Not needed for a caption MVP (browser getUserMedia + AudioWorklet → FastAPI WebSocket → cloud ASR → per-language translation → WS/SSE text fan-out). Worth it for translated audio to many listeners (SFU, per-language track subscription), participant-to-participant media with TURN, or many publishers. Mint tokens in FastAPI with livekit-api.

## live-translated-captioning
- No LICENSE (GitHub API null). Pattern: participant attribute `captions_language`; one LLM Translator per language (`server/main.py`); publishes `rtc.Transcription`. Unpinned reqs, old agents 0.x API, no tests.

## gemini-live-translate
- MIT. Participant attribute `lang`; `router.py` reconciles (speaker, target_lang) pairs, one Gemini Live WS each; `session.py` publishes tracks `tx:<speaker>:<lang>` and captions on `lk.translation` text stream; frontend `useTranslationRouting.ts` `setSubscribed` picks native vs translated. Pins livekit-agents~=1.5; has `test_router.py`. Gemini key server-side but in `?key=` URL param. Model `gemini-3.5-live-translate-preview` is preview.
