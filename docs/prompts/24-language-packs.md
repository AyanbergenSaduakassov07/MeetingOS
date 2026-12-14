# 24 · Language packs: Arabic, Uzbek, Turkish, Chinese (C15)

**Do:** a language pack = UI locale + ASR model choice + translation pair + TTS voice + extraction few-shot examples + eval set. Add `ar` (RTL layout), `uz`, `tr`, `zh`. Publish WER and extraction precision per language using the harness from 14.

**Accept:** an RTL Playwright snapshot; per-language eval rows; no language enabled without an eval result.
