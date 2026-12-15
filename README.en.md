# 🔥 D2R Minigun Strafe (M134 Vulcan Rotary Cannon SFX Mod for D2RMM)

> 🌐 **Language / 语言**：[🇨🇳 简体中文](README.md) | [🇹🇼 繁體中文](README.zh-TW.md) | **🇺🇸 English**

Replaces the Amazon's **Strafe (Skill ID 26)** firing sound in ***Diablo II: Resurrected*** (compatible with Patch `3.4.29496.0` *Reign of the Warlock* DLC & Classic/LoD datasets) with a Sanctuary-integrated **6-barrel rotary mechanical spin-up, heavy 3,500 RPM continuous `"BRRRRRRT"` gunfire, mechanical rotor spin-down, and staggered 7.62mm brass shell casings hitting the ground**.

> [!WARNING]
> **⚠️ Offline Single-Player Only**
> This mod operates strictly via D2R's official offline `-mod D2RMM -txt` data tables and `.flac` audio assets. **It does NOT modify `D2R.exe`, inject DLLs, or alter any combat mechanics (zero changes to damage, IAS breakpoints/frames, velocity, pierce, mana, or ammo consumption).** Use exclusively in Offline Single-Player; do not force `-mod` launch flags on Battle.net.

---

## ✨ Key Features & Engine Architecture

1. **🎯 100% Strict Isolation to Strafe (Zero Collateral Changes)**:
   - In vanilla `skills.txt` (across both `global\excel\` *Reign of the Warlock* and `global\excel\base\` base datasets), `Strafe` already uses dedicated server missiles (`srvmissilea = strafearrow` / `srvmissileb = strafebolt`), **but left client missile pointers `cltmissilea = multipleshotarrow` / `cltmissileb = multipleshotbolt`** shared with Multiple Shot.
   - Full cross-table verification confirms `strafearrow` (`*ID = 682`) and `strafebolt` (`*ID = 683`) are referenced **exclusively** by the Amazon's `Strafe` across the entire game and share 100% identical client flight, pierce, and visual parameters with `multipleshotarrow` / `multipleshotbolt`.
   - By pointing `Strafe.cltmissilea -> strafearrow` (`cltmissileb -> strafebolt`) and binding dedicated `TravelSound` groups (`amazon_strafe_minigun_1` ➔ `amazon_strafe_minigun_hd1..6`):
     - **Normal Attack & Act 1 Rogue Mercenaries** (`arrow` / `bolt`): **100% untouched**
     - **Multiple Shot** (`multipleshotarrow` / `multipleshotbolt`): **100% untouched**
     - **Guided Arrow / Magic Arrow / Elemental Arrows**: **100% untouched**
   - 💡 **Note on Dry-Firing Strafe (0 Monsters Nearby)**: In D2R's hardcoded Strafe targeting routine (`srvstfunc=8 / cltstfunc=13`), when zero valid targets exist within a 35-yard radius, Strafe aborts the multi-shot rollback sequence and fires a single standard `arrow`. Because `arrow` is shared with Normal Attack and Act 1 Rogue Mercenaries, dry-firing a single arrow plays the vanilla bow sound—confirming strict skill isolation is working as intended.

2. **⚡ Unlocks Rapid-Fire Polyphony & Blends Naturally into Sanctuary's Spatial Mix**:
   - **No Dropped Shots (`Compound = 4` ➔ `0`)**: Vanilla bow sounds carry a 4-frame (`160ms`) `Compound = 4` cooldown in `sounds.txt`, muting half of all arrows during 2-frame (`80ms`) or 3-frame (`120ms`) Strafe bursts. Our dedicated 6-variation sound group sets `Compound = 0, Defer Inst = 0, Stop Inst = 0` so every arrow fires cleanly.
   - **Caster-Anchored Emitter (`Tracking = 0, Falloff = 2`)**: Prevents FMOD's 3D emitter from riding the projectile off-screen into distance attenuation, keeping both the muzzle burst and trailing brass shell drops anchored at the Amazon's firing position.
   - **In-World Reverb & Monitor-Speaker Calibration**: Routed through D2R's native `sfx/player-skills_hd` bus (`Priority = 100, 3dSpread = 75`) so gunfire automatically inherits outdoor snowfield or dungeon stone reverb **without triggering FMOD sidechain ducking** against background music, monster cries, Frost Nova procs, or arrow impacts. Mastered against Blizzard's vanilla HD spectral slope (`~9–11 dB` dynamic crest, gentle `-6.8 dB` anti-glare contour across the `1.8kHz–4kHz` monitor-speaker resonance band, warm `115Hz–800Hz` barrel body, and subtle 8m isometric ground early reflections).

3. **🔊 Four-Stage 3,500 RPM Rotary Cannon Sound Design (100% Real CC0 Recordings)**:
   - **Mechanical Spin-Up (`stsound`)**: 3 variations (`~0.23s`) of accelerating 6-barrel steel cam engagement (`Defer Inst = 1, Compound = 6` prevents overlapping startups during continuous volleys).
   - **Seamless 3,500 RPM `"BRRRRRRRRRRT"` Burst**: D2R Bow Strafe fires 1 arrow every `3 frames (120ms = 500 RPM)`—playing just 1 gunshot per arrow sounds like a slow WWII submachine gun. Without altering any game frames, each `120ms` arrow slice fires **7 rapid `17.14ms` (`58.33 Hz = 3,500 RPM` M134 Minigun cadence)** `96kHz` live-fire gunpowder pulses wrapped in an equal-power `sin² + cos² ≡ 1` crossfade window (`±2%` phase-locked pitch variation), fusing consecutive arrows into one unbroken `"BRRRRRRRRRRT"`.
   - **Rotor Spin-Down & Brass Casing Cascade (`180..680ms`)**: 6 staggered `192kHz` multi-bounce brass shell drops and decelerating steel cam clicks—naturally masked while firing, then ringing out cleanly for `~0.45s` after the final shot of every volley.

---

## 🚀 Installation Guide (via D2RMM)

### 1. Prerequisites
1. Download and install **[D2RMM (Diablo II: Resurrected Mod Manager)](https://www.nexusmods.com/diablo2resurrected/mods/169)** (`v1.7+ / v1.8+` recommended for Patch `3.4` *Reign of the Warlock* support).
2. **Save File Backup & Migration Tip**:
   - Back up your vanilla single-player saves before modding: `C:\Users\<YourUsername>\Saved Games\Diablo II Resurrected`.
   - When launching with `-mod D2RMM`, D2R reads saves from `Saved Games\Diablo II Resurrected\mods\D2RMM\`. Enable D2RMM's save-copying option or copy your existing offline character files (`.d2s`, `.d2i`, etc.) into `mods\D2RMM\`.

### 2. Install & Configure
1. Download the latest `MinigunStrafe-D2RMM-v*.zip` from GitHub [**Releases**](../../releases).
2. Extract the **`MinigunStrafe`** folder into your `D2RMM\mods\` directory:
   ```text
   D2RMM/
   └── mods/
       └── MinigunStrafe/
           ├── mod.json
           ├── mod.js
           ├── LICENSE-CC0.txt
           └── hd/global/sfx/skill/amazon/*.flac
   ```
3. Launch D2RMM and enable **`Minigun Strafe SFX`**.
4. Optional settings (click the gear/settings icon on the mod in D2RMM):
   - **Volume & Mix Preset**:
     - `Sanctuary Native (100% Recommended Default · In-world blend · Monitor-speaker friendly)`
     - `Frontline Heavy (115% Slightly more forward gunfire while preserving spatial blend)`
     - `Soft Blend (80% Relaxed loudness for late-night farming)`
     - `Overdrive Meme (150% High-priority combat bus override)`
   - **Startup Sound**: `Rotary Spin-Up (Default)` / `Vanilla Amazon Vocal` / `None`
   - **Apply to Crossbows (`strafebolt`)**: Enabled by default
   - **Organic Pitch Variation (`±2%`)**: Enabled by default
   - **Legacy Graphics (`G`) Audio Support**: Enabled by default
5. Click **`Install Mods`** and launch via **`Run D2R`** (or add `-mod D2RMM -txt` to your offline shortcut). Works seamlessly with both mouse/keyboard and controllers.

### 3. Load Order with Other Audio Mods (e.g., Nexus `#423`)
- If you also use Nexus Mods **`#423 Enhanced Effects and Sounds`**, place **`Minigun Strafe SFX` below `#423`** in D2RMM's load order so Multiple Shot keeps `#423`'s audio while Strafe uses the Minigun SFX.

### 4. Clean Uninstallation
- Uncheck **`Minigun Strafe SFX`** in D2RMM and click `Install Mods` (or launch vanilla D2R without `-mod D2RMM -txt`). Your character save files remain 100% clean and unaffected.

---

## 🎧 Audio Preview & Building from Source

- **Instant Audio Preview**: Listen to [preview_10shot_strafe.wav](preview_10shot_strafe.wav) in the repository root to hear the complete `Rotary Spin-Up + 10-Arrow 3-Frame Strafe "BRRRRRRT" + Spin-Down & Brass Casings` sequence.
- **Build & Automated Verification Scripts**:
  - `tools/build_audio.py`: Python 3 + `ffmpeg` DSP mastering pipeline that slices, EQs, adds isometric ground early reflections, and renders all 9 D2R-native `44.1kHz 16-bit Stereo` `.flac` files from CC0 `96kHz / 192kHz 24-bit` raw recordings.
  - `tools/verify_mod.js`: Node.js + `ffprobe` test suite simulating D2RMM execution across both `global\excel\` and `global\excel\base\` tables to verify strict column-level isolation and zero gameplay math mutations (supports full CASC extraction paths as well as `--ci` synthetic table regression checks).
- **Release History**: See [CHANGELOG.en.md](CHANGELOG.en.md).

---

## 📜 License & Attribution

Code and remixed audio assets are released into the public domain under **[CC0 1.0 Universal (Public Domain)](MinigunStrafe/LICENSE-CC0.txt)**. Source firearm, bolt cycling, and brass shell recordings originate from **The Free Firearm Sound Library** by Ben Jaszczak et al. (**CC0 1.0 Public Domain**).
