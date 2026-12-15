# Changelog

> 🌐 **Language / 语言**：[🇨🇳 简体中文](CHANGELOG.md) | [🇹🇼 繁體中文](CHANGELOG.zh-TW.md) | **🇺🇸 English**

This project adheres to Semantic Versioning.

---

## [v1.4.0] - 2026-12-15 — Sanctuary In-World Spatial Mix & Monitor-Speaker Calibration

### 🎛️ Mixing & Acoustic Refinements
- **Restored Native Skill Bus Spatial Reverb & Eliminated FMOD Sidechain Ducking (`MinigunStrafe/mod.js`)**:
  - Routed the default `Sanctuary Native` preset back from the bone-dry `sfx/combat/impacts_hd` (`Priority = 200`) bus onto D2R's native **`sfx/player-skills_hd`** bus (`Priority = 100, Volume = 226–240, Falloff = 2, 3dSpread = 75`), inheriting outdoor/dungeon world reverb and eliminating FMOD sidechain ducking against music, monster cries, Frost Nova procs, and arrow impacts.
  - Preserved the **`Tracking = 0`** caster-anchored emitter fix so sustained bursts and trailing brass casings never fade off-screen with flying arrows.
  - Added a **`Frontline Heavy (115%)`** preset and preserved the high-priority override mode as **`Overdrive Meme (150%)`**.
- **Blizzard-Matched Dynamic Crest & Monitor-Speaker Anti-Glare EQ (`tools/build_audio.py`)**:
  - Replaced brickwall limiting with natural open console dynamics (`mean = -15.2 dB`, matching vanilla D2R HD skills) so surrounding combat audio breathes cleanly between transient peaks.
  - Softened the `1.8kHz–4kHz` monitor-speaker resonance band by **`-6.8 dB`** to match Blizzard's vanilla HD spectral slope, reinforced warm `115Hz–800Hz` barrel body, and added subtle 8-meter isometric ground early reflections (`11ms / 21ms / 34ms`).
- **Tri-Language Docs & Automated Releases**: Added Simplified Chinese, Traditional Chinese, and English documentation plus a tag-triggered (`v*`) GitHub Actions validation & release workflow.

---

## [v1.3.0] - 2026-12-15 — Fixed Flying-Arrow 3D Distance Attenuation & Combat Masking

### 🔧 Engine & Loudness Fixes
- Identified that `Falloff = 0` in D2R `sounds.txt` selects the short-range ambient torch curve rather than disabling falloff, causing `Tracking = 1` missile emitters to rapidly attenuate as `strafearrow` flew downrange; anchored emitters at the caster via `Tracking = 0` with wide falloff presets.
- Unlocked full-scale mastering headroom and boosted upper-mid presence.

---

## [v1.2.0] - 2026-12-15 — Seamless 3,500 RPM M134 Rotary `"BRRRRRRT"` Architecture

### 🔥 Core Acoustic Redesign
- Solved D2R Bow Strafe's `3-frame (120ms = 500 RPM)` single-shot submachine-gun cadence without altering game frames by packing **7 rapid `17.14ms` (`3,500 RPM`)** real CC0 heavy-caliber gunpowder pulses into every `120ms` arrow slice.
- Applied pre-window analog saturation followed by an equal-power `sin² + cos² ≡ 1` crossfade window and `±2%` phase-locked pitch variation so 2-frame (`80ms`) and 3-frame (`120ms`) volleys stitch into one unbroken `"BRRRRRRRRRRT"`.

---

## [v1.1.0] - 2026-12-15 — Vanilla Reference Peak Calibration & Multi-Step Volume Presets

- Raised `.flac` peak ceiling to `-0.3 dBFS` matching vanilla HD assets and added 4 selectable volume presets in D2RMM.

---

## [v1.0.0] - 2026-12-15 — Initial Release

- Achieved 100% isolation to Amazon `Strafe` across both `global\excel\` (*Reign of the Warlock* 3.4) and `global\excel\base\` datasets via `strafearrow` / `strafebolt` client missile routing without affecting Normal Attack, Multiple Shot, Guided Arrow, or Act 1 Rogue Mercenaries.
- Built 3 rotary spin-up and 6 shot + staggered brass shell casing `.flac` assets from CC0 studio recordings along with automated D2RMM verification scripts.
