# Provider samples and language coverage (2026-11-26)

Web-verified by a research agent; "unv" = unverified. Confirm per-language streaming lists against vendor docs before committing.

## Sample repos
- openai-cookbook `examples/voice_solutions/realtime_translation_guide` — exists, cookbook SHA dfd760b, MIT. REFERENCE ONLY. `gpt-realtime-translate` speech-to-speech at `/v1/realtime/translations` (WebRTC browser / WS server, 24 kHz PCM16). Output targets only es, pt, fr, ja, ru, zh, de, ko, hi, id, vi, it, en — no kk/uz/ky/tg/tk/mn/ar/tr/fa. Hand-adapt `browser-translation-demo/src/session.js`, `src/server.js` (ephemeral client-secret minting).
- Azure-Samples/realtime-translation — exists, SHA 53161c2, MIT. REFERENCE ONLY. Azure OpenAI gpt-4o-realtime + ACS + Cosmos + Bicep; stale README. Only generic `src/frontend/utils/{websocket,micro,wav,mse}.ts` worth copying (with attribution).

## Priority languages (S = streaming STT, T = translation, V = TTS)
| Lang | S | T | V |
|---|---|---|---|
| kk | Azure, Google Chirp 3, ElevenLabs | Azure Translator, Google | Azure, Gemini 3.8 TTS |
| ru | all | all | all |
| uz | Azure, Google (unv per-language) | Azure, Google | Azure, Gemini 3.8 |
| ky | Google Chirp 3, ElevenLabs (Realtime unv) | Azure, Google | Gemini 3.8, ElevenLabs v4 (unv) |
| tg | Google Chirp 3, ElevenLabs (unv) | Azure, Google | Gemini 3.8 Flash only, ElevenLabs |
| tk | **none verified** | Azure, Google | **none verified** |
| mn | Azure, Google | Azure, Google | Azure, Gemini 3.8 |
| fa | Azure, Google (unv) | Azure, Google | Azure, Gemini 3.8 |
| en zh de tr ja ko hi ar | all major | all | Azure, Google, ElevenLabs |

Soniox lacks uz/ky/tg/tk/mn. Speechmatics kk/uz/ky/tg not seen; no realtime LID on Enhanced/Standard. Deepgram code-switching only in its small multilingual set.

## Provider notes
- Azure Speech: continuous LID ≤10 candidates (at-start ≤4); speech translation 2 targets/call, more via Translator (156 languages, covers all 16 priority).
- Google Chirp 3: `language_codes=["auto"]` dominant-language detection; regional endpoints only.
- Gemini 3.8 Flash TTS: 132 languages incl. kk, ky, uz (Northern), mn (Halh), fa, tg; Flash-Lite lacks tg; no tk. Source: docs.cloud.google.com/gemini-enterprise-agent-platform/models/text-to-speech/overview
- ElevenLabs: Scribe v2 Realtime (90+ langs, auto LID); Eleven v3/v4 TTS.
- OpenAI S2S: 13 targets — too narrow for the priority set.

## Pricing (Google official pages; others unverified)
- STT v2 standard/chirp: $0.016/min first 500k min (~$0.96/h), tiering to $0.004/min.
- Translation NMT: $20 / 1M chars (first 500k free). LLM translation: $10 in + $10 out / 1M chars.
- Chirp 3 HD TTS: $30 / 1M chars.

## Recommendation
Google Cloud primary (Chirp 3 STT + Cloud Translation + Gemini Flash TTS); Azure Speech + Translator secondary/residency; local Whisper optional (Turkmen STT). Gaps: Turkmen streaming STT and TTS; Tajik TTS only Gemini Flash / ElevenLabs.

Not verified: Chirp 3 per-language streaming list and price, Azure prices, OpenAI input languages / ZDR, Azure Live Interpreter coverage, ElevenLabs Realtime ky/tg/tk, Gemini TTS price, residency/no-train terms per vendor.
