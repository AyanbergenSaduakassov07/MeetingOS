# Saidkeep design system: Quiet Intelligence

Calm surfaces, one strong colour, evidence always one click away. Source of truth: `web/src/index.css` (tokens) and `web/src/brand/Logo.tsx`.

## Colour: Evergreen & Porcelain

| Token | Hex | Use |
|---|---|---|
| Forest (`--primary`) | #172C26 | Primary buttons, logo tile, active text |
| Evergreen (`--link`, `--ring`) | #39765F | Links, focus ring, waveform progress |
| Sage (`--sage`) | #A9BFB0 | Quote rule, waveform |
| Leaf (`--leaf`) | #A4C639 | Wordmark dot only |
| Porcelain (`--background`) | #F7F7F3 | Page background |
| Paper (`--card`) | #FFFFFF | Cards, tables |
| Graphite (`--foreground`) | #202521 | Body text |
| Stone (`--muted-foreground`) | #5F6D66 | Secondary text |
| Mist (`--border`) | #DFE3DD | Borders, dividers |
| Soft Sage (`--accent`) | #E7EEE8 | Hover, selection |
| Sidebar (`--sidebar`) | a step darker than Porcelain | App shell |

Status: success #1D7049 (`--good`), warning #98610C (`--warn`), error #B42318 (`--destructive`), info #315EA8 (`--info`), each with a `-tint` background.

**Deviation:** the spec's Stone is #68756E. It measures 4.49:1 on Porcelain and 4.2:1 on the sidebar, under WCAG AA (4.5:1) for 14 px text. The token is #5F6D66: 5.06:1 on Porcelain, 4.73:1 on the sidebar, 5.43:1 on Paper. Same hue, darker.

Tokens are HSL triples consumed by Tailwind v4 `@theme` as `hsl(var(--x))`. Never hard-code hex in components.

## Type

- Inter 400/500/600/700 for UI, with `cv11` and `ss03` on; IBM Plex Mono for timestamps, durations and counts.
- Body 14 px. Page title 24 px semibold, tracking −0.018em. Metric value 28 px semibold, tabular.
- Group labels 11 px uppercase, tracking 0.06em. Table headers 12 px sentence case, muted.
- Fonts are self-hosted: `web/src/fonts.css` and `web/public/fonts/` (latin, latin-ext, cyrillic, cyrillic-ext subsets from @fontsource 5.3.2, OFL 1.1). No font request leaves the install.

## Shape and motion

Radius 6–10 px (`--radius` 0.5rem). Shadows only `shadow-xs` on the active nav row and popovers. Motion 120 ms (hover) and 180 ms (panels) on `cubic-bezier(0.2,0,0,1)`; respect `prefers-reduced-motion`.

## Components

- **Verification status:** one chip per claim: Verified / Low confidence / Unsupported / Not yet verified. AI check only. Human approval is a separate control and a separate label.
- **Evidence details:** `<details>` under the quote with extraction confidence and verifier score.
- **Quote:** italic, 2 px sage left rule, timestamp button seeks the player.
- **Stat tile:** dot + label, 28 px value, tile links to its register.
- **Kind label:** icon + muted text (Decision, Action, Commitment, Risk); colour is reserved for status.

## Logo

Final mark (approved 2026-12-14): two Forest ribbons fold into an S around a speech bubble that holds a closing quote. The S is the name; the bubble is what was said; the fold is it being kept. Works in one colour.

- **Wordmark:** lowercase `saidkeep.` in Inter 700, tracking −0.04em, Forest, with a Leaf (#A4C639) full stop. Leaf is for the dot only: too light for text.
- **On dark grounds:** ribbons and bubble in Porcelain, quote in the ground colour.
- **Lockups:** primary (Paper), inverted (Forest), editorial (Porcelain), soft (Soft Sage).
- **App icons:** Forest tile (primary), Porcelain tile (light), Evergreen tile (alternative); mark at ~62% of the tile.
- **Minimum size:** 16 px for the bare mark; below 24 px prefer the icon tile.

Files in `docs/brand/`: `saidkeep-symbol.svg`, `-symbol-on-dark.svg`, `-symbol-mono.svg`, `-icon.svg`, `-icon-light.svg`, `-icon-evergreen.svg`, `-lockup.svg`, `-lockup-on-dark.svg` (live Inter text: outline before print). README banner: `docs/assets/saidkeep-banner.svg`. Favicon: `web/public/favicon.svg`. Component: `web/src/brand/Logo.tsx`.

In running text the product is "Saidkeep".

Earlier concepts (P0 "kept quote" tile, bookmark ledger, evidence brackets) are retired.

## Copy rules

- "Evidence verification", never "accuracy".
- "Ask Saidkeep", "Actions & commitments", "Start live session", "Add recording".
- Empty state: a title ending in a period (under 14 words), one sentence, one action that mirrors the title.
- Meeting content (quotes, titles, names) is never translated; UI chrome is in en/ru/kk.
