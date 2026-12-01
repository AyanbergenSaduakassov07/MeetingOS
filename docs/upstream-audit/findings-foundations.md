# Upstream audit — translation foundations (2026-11-26)

Shallow clones in `foundations/`; nothing installed or executed. "unverified" where not checked.

| Repo | SHA (date) | License | ★ | Verdict |
|---|---|---|---|---|
| Sebzdead/livetranslate | a9ba615 (2026-06-28) | MIT | 3 | VENDOR AND ADAPT 3 modules |
| kizuna-ai-lab/sokuji-bridge | 8c92ee3 (2025-10-27) | **no LICENSE file** (pyproject says MIT), archived | 1 | REJECT |
| kizuna-ai-lab/sokuji | b8f1260 | AGPL-3.0 | 1526 | REFERENCE ONLY |
| pipecat-ai/pipecat | d214403 (2026-11-26) | BSD-2-Clause | 17455 | optional dependency, later |
| JacobLinCool/open-realtime-translate | 3bbf77c (2026-05-20) | **no LICENSE** | 6 | REFERENCE ONLY |
| Leapfreak/EveryTongue | 3bc8789 (2026-11-09) | GPL-3.0 | 2 | REFERENCE ONLY |
| didi/meetdot | — | 404 | — | EXCLUDED (only stale fork ishine/MeetDot, Apache-2.0, 2021) |

## livetranslate
- Single process, threads + `queue`, sync `requests`/`websocket-client`. Audio from operator's local mic (`sounddevice`). Audience pages via stdlib `http.server` + SSE `/events?lang=`; control panel on 127.0.0.1. One session, fixed source (en/de), N targets, JSONL persistence. No auth/org/participant model. 29 test files, no telemetry, Python >=3.11, no GPU.
- ASR adapters (WSS): Speechmatics, ElevenLabs, AssemblyAI — `src/livetranslate/asr/*.py`. Translation: `openai_chat` (default config → DeepSeek) or `anthropic` — `translate.py`.
- Lift (port to async): `asr/base.py` ResilientASR (reconnect, 2 s ring-buffer replay, one-way failover); `segmenter.py` (partial/final → gapless sentences); `translate.py` (glossary prompt, retry, fallback, numbered-batch catch-up); wire formats + `docs/vendor-notes.md`.
- Don't lift: `pipeline.py`, `display/`, `control/`, `audio.py`.

## sokuji-bridge
- Async 3-stage pipeline `src/core/pipeline.py`, provider ABCs `src/providers/base.py` — reasonable. Only local models (faster-whisper, SimulStreaming, NLLB-200, Piper); no cloud. `src/api`, `src/cli`, `src/monolith` empty stubs. 1 test file. 993-line gRPC gateway. NLLB-200 CC-BY-NC. GPU. Vendored SimulStreaming license unverified.

## sokuji (AGPL — copy nothing)
- Electron/React client; calls providers directly with the user's key. Providers `src/providers/*`: openai, openai_live, gemini, soniox, palabraai, qwen_livetranslate, volcengine_ast2, local. Tab capture/worklets `src/lib/modern-audio/*`, `src/lib/audio/worklets/pcm-tap-processor.js`. PostHog analytics (off unless key set). Bundled AGPL Mimic 3 voice. ~1171 test files.
- Permissive deps usable directly: `@ricky0123/vad-web` (ISC), `onnxruntime-web` (MIT), `electron-audio-loopback` (MIT), `openai` (Apache-2.0), `@google/genai` (Apache-2.0), `mediabunny` (MPL-2.0). AudioWorklet/tab capture are plain Web APIs.

## pipecat
- Frame-based async pipeline; ~76 service dirs (STT/LLM/TTS/S2S); transports FastAPI WS, SmallWebRTC, Daily, LiveKit. 450 test files. Models one conversation — no N-language/N-viewer fan-out. Example `examples/features/features-live-translation.py` (Deepgram → LLM → Cartesia). Heavy deps, fast-moving API. Makes sokuji-bridge redundant; not foundational for captions; revisit for TTS/WebRTC voice.

## open-realtime-translate
- FastAPI, OpenAI-Realtime-Translation-compatible WS + WebRTC, local models only, Python >=3.12,<3.13 (conflicts with 3.13), single target per session, 7 tests, no auth. Gemma / OpenRAIL-M weight conditions.

## EveryTongue
- VB.NET desktop + Python Docker "Lite" server (`live-server/engines`: Azure, Deepgram, Gladia, Google, Speechmatics). NLLB CC-BY-NC; GPL components. Default admin PIN 1234; `curl | sh` installer.

## Head-to-head
Neither as runtime backbone. Mine LiveTranslate's MIT logic into a thin async in-house layer (~600–900 lines): one async WS client per ASR vendor (100–150 lines each), segmenter port (~160), async translator over existing OpenAI-compatible/Anthropic clients with glossary + batching, fan-out over MeetingOS WS/SSE into the existing transcript model.
