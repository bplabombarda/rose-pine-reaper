---
title: Rose Pine REAPER 7 Theme - Plan
type: feat
date: 2026-12-16
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Rose Pine REAPER 7 Theme - Plan

## Goal Capsule

- **Objective:** A REAPER 7 user can install a Rosé Pine, Rosé Pine Moon, or Rosé Pine Dawn theme and see the whole window (panels, buttons, track and mixer strips, arrange view) in that palette, with REAPER's layout and theme adjuster working as they do in the stock theme.
- **Means:** a generator script that derives all three themes from REAPER's own `Default_7.0` theme by remapping its colour keys and recolouring its images through one palette mapping (KTD1, KTD3).
- **Authority:** this plan's Requirements, then KTDs, then units. Rosé Pine palette values come from bloom (see Sources).
- **Execution profile:** one PR; repo has no remote yet, so delivery may end as local commits.
- **Stop conditions:** stop if the Default 7 theme zip cannot be found or its layout differs from what KTD4 and KTD7 assume (no `.ReaperTheme` plus image folder with `rtconfig.txt`).

---

## Product Contract

### Summary

Ship three installable `.ReaperThemeZip` files, one per Rosé Pine variant, generated from REAPER's stock Default 7 theme by a single Python script. Colour keys, theme images (including 150% and 200% hidpi sets), and the few hardcoded colours in `rtconfig.txt` are remapped to the Rosé Pine palette; layout is untouched. The repo follows Rosé Pine's port template (README, MIT LICENSE, `dist/`).

### Problem Frame

REAPER 7 has no Rosé Pine theme. A colour-only `.ReaperTheme` would leave most of the UI grey, because Default 7 draws panels, buttons, and strips from pre-rendered grey PNGs; the user chose to recolour the images too. Default 7 is the base because it is installed with every REAPER 7, its WALTER layout and theme adjuster are maintained by Cockos, and it is LGPL-licensed so derived images can be redistributed with attribution.

### Requirements

**Theme output**
- R1. The build produces `Default_7.0_rose-pine.ReaperThemeZip`, `Default_7.0_rose-pine-moon.ReaperThemeZip`, and `Default_7.0_rose-pine-dawn.ReaperThemeZip` in `dist/`, each loadable by REAPER 7 as a theme.
- R2. Each theme keeps Default 7's layout, fonts, and `adjuster_script`, so the Default 7 theme adjuster still works.
- R3. Every colour key in the `[color theme]` section is mapped to the variant's palette; non-colour keys (draw modes, flags, booleans) keep their stock values.
- R4. Every theme image at every scale is recoloured to the variant's palette, except the functional MIDI colour maps (KTD5).
- R5. WALTER stretch markers (exact magenta `255,0,255` and yellow `255,255,0` pixels) and pixel alpha are preserved exactly.
- R6. Semantic UI roles follow Rosé Pine usage guidance: selection uses highlight colours and record/errors/destructive use `love`; the semantic overrides are listed in KTD6, and other roles follow the KTD3 mapping.

**Port conventions**
- R7. Palette values for all three variants match bloom's palette exactly.
- R8. The repo has a README in Rosé Pine template format (usage steps, gallery headings per variant, thanks, contributing/build command), an MIT `LICENSE`, and an attribution notice for the LGPL Default 7 assets.

**Build**
- R9. `python build.py` regenerates all three themes from the locally installed Default 7 zip; an optional positional path argument overrides auto-detection.

### Scope Boundaries

- No new WALTER layout or `rtconfig.txt` logic changes; only colour values change (KTD7).
- WALTER inline debug-overlay colours (`visSections` etc.) stay stock: they only show while editing the theme.
- Non-goal, considered: per-image hand-tuned overrides. The shared mapping is the whole recolour; revisit only if REAPER screenshots show a specific image reading wrong.
- Non-goal, considered: bundling Default 7 assets in the repo source. The generator reads the user's installed copy; only `dist/` output contains derived images.

#### Deferred to Follow-Up Work

- Gallery screenshots in the README (needs REAPER running with each theme; placeholders until then).
- Submitting to rosepinetheme.com / transferring to the `rose-pine` org.

---

## Planning Contract

### Key Technical Decisions

- KTD1. **Generate from Default 7, don't hand-author.** One script reads `Default_7.0.ReaperThemeZip`, rewrites colours, and zips each variant. Hand-authoring ~380 keys and 1,435 PNGs (559 at 100%, 431 at 150%, 445 at 200%) three times would drift; Default 7 ships with REAPER, so the input is always present. (session-settled: user-approved — chosen over a colours-only `.ReaperTheme`: user asked to recolour the images too.)
- KTD2. **Python + Pillow, palette inlined from bloom.** bloom substitutes text templates and cannot recolour images, so it is cited as the palette source instead of used as the build tool. Pillow is the only dependency (`requirements.txt`).
- KTD3. **One mapping for keys and pixels.** A colour is classified as neutral (low chroma) or chromatic. Neutrals map by source luminance onto a per-variant neutral ramp of palette roles, darkest-to-lightest for Main/Moon and reversed for Dawn so Dawn reads as a light theme. Chromatic colours take the hue-nearest accent (`love`, `gold`, `rose`, `pine`, `foam`, `iris`), keeping the source's lightness relative to its neutral counterpart. Exact ramp stops and the chroma threshold are tuned during implementation against the measured Default 7 distribution.
- KTD4. **Theme file encoding.** `.ReaperTheme` colours are signed 32-bit decimal ints whose low 24 bits are `0xBBGGRR`; higher bits are flags, are preserved, and values are written back in signed form (stock has negatives such as `col_main_bg=-2135838293`). `rtconfig.txt` hex colours are `AABBGGRR`; alpha is preserved. In the output, `ui_img=` names the variant's image folder (`Default_7.0_rose-pine`, etc.), and the zip holds `<name>.ReaperTheme` plus that folder, mirroring Default 7's zip.
- KTD5. **Skip `midi_note_colormap.png` and `midi_score_colormap.png`.** They encode velocity/pitch colours functionally; remapping their hues to six accents would collapse information.
- KTD6. **Semantic overrides on top of the mapping.** A short table of key → palette role overrides the generic mapping where meaning matters: selected track/item backgrounds → `highlightMed`/`highlightHigh`, time selection → `highlightMed`, play cursor → `rose`, edit cursor → `text`, record arm/record and error/destructive indicators → `love`, markers → `gold`, regions → `iris`, selected text/foreground → `text`. Time selection is drawn through `col_tl_bgsel`/`col_tl_bgsel2` with a stock blend `timesel_drawmode`; drawmodes stay stock and Dawn's time selection and fades get an explicit visual check. Exact key names are confirmed against Default 7's key list during implementation.
- KTD8. **Theme names carry the `Default_7.0_` prefix.** The Default 7 adjuster script shows its full pages only for theme names starting with `Default_7.0`. (session-settled: user-directed — chosen over `rose-pine*.ReaperThemeZip` names: keeps the full theme adjuster working.)
- KTD7. **`rtconfig.txt` changes colour values only.** Default 7 paints TCP, MCP, master, envelope and transport backgrounds from `define_parameter *BgColR/G/B` and `transStatusColR/G/B` defaults, and labels from RGB literals in `set *.color` lines, so the remap covers:
  1. the seven `*_zeroline` hex colours (KTD4 alpha rule);
  2. each `*BgCol`/`*StatusCol` R/G/B default triplet, mapped as one colour through KTD3 (Dawn-reversed, so panels turn light);
  3. non-zero RGB literal triplets in `set *.color` statements: neutrals map by absolute luminance to the darkest/lightest text-capable roles without Dawn reversal, because WALTER already picks light or dark text from background brightness; chromatic literals (e.g. record-arm red) take the hue-nearest accent.
  Alpha/opacity components, alpha-only black shades (`[0 0 0 0 0 0 0 x]`) and `visSections` debug colours stay stock.

### High-Level Technical Design

```mermaid
flowchart TB
  Z[Default_7.0.ReaperThemeZip] --> T[.ReaperTheme keys]
  Z --> I[PNG images 100/150/200]
  Z --> C[rtconfig.txt]
  P[bloom palette x3 variants] --> M[colour mapping KTD3 + overrides KTD6]
  T --> M
  I --> M
  C --> M
  M --> O[per-variant .ReaperTheme + image folder + rtconfig]
  O --> D[dist/variant.ReaperThemeZip]
```

### Output Structure

```text
build.py
test_build.py
requirements.txt
README.md
LICENSE
.gitignore
dist/
  Default_7.0_rose-pine.ReaperThemeZip
  Default_7.0_rose-pine-moon.ReaperThemeZip
  Default_7.0_rose-pine-dawn.ReaperThemeZip
```

### Risks

- The luminance ramp can flatten contrast where Default 7 relies on subtle grey steps (button bevels). Mitigation: ramp stops tuned against the measured distribution; a contact-sheet preview of recoloured images is part of verification.
- Dawn inverts lightness; images that encode shading as "darker = shadow" will read as highlights. Accepted for this pass; per-image fixes are a named non-goal.

---

## Implementation Units

### U1. Palette and colour mapping core

- **Goal:** palette data and the pure functions that map any RGB(A) colour to a variant colour.
- **Requirements:** R5, R7; KTD2, KTD3.
- **Dependencies:** none.
- **Files:** `build.py`, `test_build.py`, `requirements.txt`.
- **Approach:** inline the three bloom palettes as RGB tuples; implement classification, the neutral ramp per variant, and accent selection by hue distance.
- **Test scenarios:**
  - Palette values equal bloom's for every role in all three variants (spot-check `base`, `text`, `love` per variant).
  - Neutral mapping is monotonic in source luminance for Main and Moon, and reversed for Dawn.
  - Pure black and pure white map to the variant's ramp endpoints.
  - A pure red source maps to `love`; a mid blue source maps to `pine` or `foam` (the hue-nearest).
  - Magenta `255,0,255` and yellow `255,255,0` are returned unchanged.
- **Verification:** unit tests pass.

### U2. Theme file and rtconfig remap

- **Goal:** produce each variant's `.ReaperTheme` text and `rtconfig.txt`.
- **Requirements:** R2, R3, R6; KTD4, KTD6, KTD7, KTD8.
- **Dependencies:** U1.
- **Files:** `build.py`, `test_build.py`.
- **Approach:** parse line-wise (no INI library, to keep the file byte-identical outside changed values); identify non-colour keys by name pattern and value; apply overrides, then generic mapping; rewrite `ui_img`.
- **Test scenarios:**
  - An int with flag bits set keeps the flag bits after remap; only the low 24 bits change.
  - BGR decode/encode round-trips (`0x0000FF` decodes as red).
  - `*_drawmode` and boolean keys are unchanged.
  - An override key (play cursor) gets its KTD6 role colour exactly.
  - `ui_img=` points at the variant folder; `[REAPER]` font lines are unchanged.
  - `col_main_bg=-2135838293` remaps only its low 24 bits and is written back as a negative int with the same high byte.
  - `rtconfig.txt` output differs from input only on zero-line, background-parameter default, and `.color` literal lines; alpha/opacity components are unchanged.
  - `tcpBgColR/G/B` defaults (129/137/137) map to a palette colour in each variant; a `[200 200 200]` label literal maps to a light role in all three variants (no Dawn reversal).
  - Main text, secondary text and label colour keys reach at least 4.5:1 WCAG contrast against their background keys in each variant.
- **Verification:** unit tests pass; diff of generated `rtconfig.txt` against stock touches only the colour lines listed in KTD7.

### U3. Image recolour, packaging, CLI

- **Goal:** recolour every PNG and write the three zips to `dist/`.
- **Requirements:** R1, R4, R5, R9; KTD1, KTD5.
- **Dependencies:** U1, U2.
- **Files:** `build.py`, `test_build.py`.
- **Approach:** auto-detect the Default 7 zip in REAPER's install and resource paths for Linux, macOS, and Windows, with the R9 positional path override; recolour images in every scale folder preserving mode and alpha; write zips mirroring the stock layout.
- **Test scenarios:**
  - Integration (skipped when no Default 7 zip is found): each output zip contains one `.ReaperTheme`, a folder whose name matches `ui_img`, `rtconfig.txt`, and the same PNG file set as stock, including `150/` and `200/`.
  - Recoloured PNG keeps size, mode, alpha channel, and every marker pixel position of its source.
  - The two MIDI colour maps are byte-identical to stock.
  - Missing input zip produces a clear error naming the searched paths and the positional path argument.
- **Verification:** `python build.py` writes three zips; a contact sheet per variant (including on/off/hover states of a button and a toggle, and Dawn's time selection) looks like Rosé Pine with each state still distinct.

### U4. Port docs and committed output

- **Goal:** Rosé Pine template conformance and installable artefacts in the repo.
- **Requirements:** R8, R1.
- **Dependencies:** U3.
- **Files:** `README.md`, `LICENSE`, `.gitignore`, `dist/*.ReaperThemeZip`.
- **Approach:** follow the `rose-pine-template` README layout; install steps are "Options > Themes > Load theme…" or copying into the ColorThemes folder; build section cites `python build.py`; an attribution section names Cockos's Default 7 assets under LGPL v2+.
- **Test expectation:** none -- documentation and generated artefacts; U3's integration test covers the zips.
- **Verification:** README sections match the template headings; `dist/` holds three fresh zips.

---

## Verification Contract

| Gate | Command / check | Applies to |
|---|---|---|
| Unit + integration tests | `python -m unittest test_build` | U1–U3 |
| Build | `python build.py` produces three zips in `dist/` | U3, U4 |
| Visual | contact-sheet preview per variant reviewed | U3 |
| Manual (user) | load each theme in REAPER 7 | R1, R2 |

## Definition of Done

- All tests pass and `dist/` holds three zips built from the current script.
- README, LICENSE, and LGPL attribution are present.
- No dead-end or experimental code remains in the diff.

## Sources

- Palette: `rose-pine/rose-pine-bloom` `color/palette.go` (Main, Moon, Dawn RGB values).
- Port template: `rose-pine/rose-pine-template` `README.md`, `TODO.md`, `LICENSE`.
- REAPER theme structure and colour formats: https://www.reaper.fm/sdk/walter/images.php, https://www.reaper.fm/sdk/walter/walter.php.
- Base theme: `Default_7.0.ReaperThemeZip` shipped with REAPER 7 (e.g. `/usr/lib/REAPER/InstallData/ColorThemes/` on Linux); 559 PNGs at 100% plus `150/` and `200/` sets; about 380 colour keys.
