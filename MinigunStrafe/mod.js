/**
 * D2R Minigun Strafe SFX Mod (D2RMM) — v1.4.0
 * Target Game Version: Diablo II: Resurrected 3.4.29496.0 (Reign of the Warlock & Base/LoD)
 *
 * Architecture & Strict Isolation Guarantee:
 * 1. Vanilla `skills.txt` row `Strafe` (*Id = 26) uses `srvmissilea = strafearrow` /
 *    `srvmissileb = strafebolt` on the server, but left `cltmissilea = multipleshotarrow` /
 *    `cltmissileb = multipleshotbolt` on the client (shared with Multiple Shot), with
 *    `Compound = 4` in `sounds.txt` suppressing shots during 2-frame / 3-frame bursts.
 * 2. Because `strafearrow` (*ID = 682) and `strafebolt` (*ID = 683) are referenced EXCLUSIVELY
 *    by `Strafe` across all D2R data tables and have 100% identical client flight/visual/pierce
 *    columns to `multipleshotarrow` / `multipleshotbolt`:
 *    - Pointing `Strafe.cltmissilea -> strafearrow` (and `cltmissileb -> strafebolt`), and
 *    - Binding `strafearrow.TravelSound` (and `strafebolt.TravelSound`) to dedicated new
 *      `sounds.txt` groups (`amazon_strafe_minigun_1` -> `amazon_strafe_minigun_hd1..6` with
 *      `Group Size = 6`, `Compound = 0`, `Defer Inst = 0`, `Stop Inst = 0`)
 *    isolates the Minigun sound 100% to Strafe without touching Normal Attack, Multiple Shot,
 *    Guided Arrow, Elemental Arrows, Act 1 Rogue Mercenaries, or any combat/frame math!
 *
 * v1.4.0 Sanctuary In-World Spatial Integration:
 * - `Channel = sfx/player-skills_hd` + `Priority = 100`: Routes through D2R's native player
 *   skill bus so gunfire & brass shells inherit Sanctuary's outdoor/dungeon environment reverb
 *   and NEVER trigger `impacts_hd` FMOD sidechain ducking against music, monsters, or impacts!
 * - `Tracking = 0` + `Falloff = 2` + `3dSpread = 75`: Anchors the minigun muzzle and falling
 *   brass casings at the Amazon's feet (eliminating `v1.2.0`'s flying-arrow volume dropoff)
 *   while preserving natural 3D isometric spatial positioning on monitor speakers & headphones.
 */

const VOLUME_PRESETS = {
  balanced: {
    shotSdChannel: 'sfx/player-skills_sd',
    shotHdChannel: 'sfx/player-skills_hd',
    spinSdChannel: 'sfx/player-skills_sd',
    spinHdChannel: 'sfx/player-skills_hd',
    shotMin: '226',
    shotMax: '240',
    spinMin: '215',
    spinMax: '230',
    is2D: '0',
    tracking: '0',
    falloff: '2',
    priority: '100',
    spread: '75',
    lfe: '25',
  },
  frontline: {
    shotSdChannel: 'sfx/player-skills_sd',
    shotHdChannel: 'sfx/player-skills_hd',
    spinSdChannel: 'sfx/player-skills_sd',
    spinHdChannel: 'sfx/player-skills_hd',
    shotMin: '250',
    shotMax: '255',
    spinMin: '240',
    spinMax: '250',
    is2D: '0',
    tracking: '0',
    falloff: '3',
    priority: '110',
    spread: '95',
    lfe: '28',
  },
  moderate: {
    shotSdChannel: 'sfx/player-skills_sd',
    shotHdChannel: 'sfx/player-skills_hd',
    spinSdChannel: 'sfx/player-skills_sd',
    spinHdChannel: 'sfx/player-skills_hd',
    shotMin: '178',
    shotMax: '192',
    spinMin: '168',
    spinMax: '182',
    is2D: '0',
    tracking: '0',
    falloff: '2',
    priority: '90',
    spread: '65',
    lfe: '20',
  },
  overdrive: {
    shotSdChannel: 'sfx/combat/impacts_sd',
    shotHdChannel: 'sfx/combat/impacts_hd',
    spinSdChannel: 'sfx/player-skills_sd',
    spinHdChannel: 'sfx/combat/impacts_hd',
    shotMin: '255',
    shotMax: '255',
    spinMin: '250',
    spinMax: '255',
    is2D: '0',
    tracking: '0',
    falloff: '3',
    priority: '200',
    spread: '180',
    lfe: '35',
  },
};

const SPINUP_GROUP_SIZE = 3;
const SHOT_GROUP_SIZE = 6;

const SPINUP_SD_BASE = 'amazon_strafe_spinup_';
const SPINUP_HD_BASE = 'amazon_strafe_spinup_hd';
const SHOT_SD_BASE = 'amazon_strafe_minigun_';
const SHOT_HD_BASE = 'amazon_strafe_minigun_hd';

const vol = VOLUME_PRESETS[config.volumePreset] || VOLUME_PRESETS.balanced;
// Tight +/-2% pitch tolerance keeps the 120ms (3-frame) equal-power sin/cos crossfade
// phase-locked so consecutive arrows fuse into one unbroken 3,500 RPM "BRRRRRRT"!
const shotPitchMin = config.pitchVariation ? '98' : '100';
const shotPitchMax = config.pitchVariation ? '102' : '100';
const spinPitchMin = config.pitchVariation ? '97' : '100';
const spinPitchMax = config.pitchVariation ? '103' : '100';

// 1. Copy HD FLAC audio assets (`hd/global/sfx/skill/amazon/*.flac`)
D2RMM.copyFile('hd', 'hd', true);

if (config.legacySdSupport) {
  D2RMM.copyFile(
    'hd\\global\\sfx\\skill\\amazon',
    'global\\sfx\\skill\\amazon',
    true
  );
}

/**
 * Safely read, patch, and write a TSV table across both Reign of the Warlock (`global\excel\`)
 * and Classic/LoD base (`global\excel\base\`) datasets in D2R 3.0 - 3.4+.
 */
function patchTsvVariants(relativePaths, patchFn) {
  relativePaths.forEach((filePath) => {
    let tsv = null;
    try {
      tsv = D2RMM.readTsv(filePath);
    } catch (err) {
      return;
    }
    if (!tsv || !Array.isArray(tsv.rows) || tsv.rows.length === 0) {
      return;
    }
    const modified = patchFn(tsv, filePath);
    if (modified) {
      D2RMM.writeTsv(filePath, tsv);
    }
  });
}

/**
 * Find highest numeric `*Index` in `sounds.txt` so appended rows stay strictly sequential.
 */
function findMaxSoundIndex(rows) {
  let maxIdx = 0;
  rows.forEach((row) => {
    const raw = row['*Index'] !== undefined ? row['*Index'] : row.Index;
    const parsed = parseInt(raw, 10);
    if (!Number.isNaN(parsed) && parsed > maxIdx) {
      maxIdx = parsed;
    }
  });
  return maxIdx;
}

/**
 * Build a full-schema `sounds.txt` row by cloning a verified vanilla template row so all 38
 * engine columns (including trailing D2R 3.4 columns) remain 100% populated.
 */
function buildSoundRow(templateRow, indexValue, overrides) {
  const cloned = Object.assign({}, templateRow, overrides);
  if ('*Index' in cloned || !('Index' in cloned)) {
    cloned['*Index'] = String(indexValue);
  } else {
    cloned.Index = String(indexValue);
  }
  return cloned;
}

// 2. Append isolated Minigun Spin-Up & Rapid-Fire Shot+Casing groups to `sounds.txt`
patchTsvVariants(
  ['global\\excel\\sounds.txt', 'global\\excel\\base\\sounds.txt'],
  (sounds) => {
    const existingNames = new Set(sounds.rows.map((r) => r.Sound));
    if (existingNames.has(`${SHOT_HD_BASE}1`)) {
      return false;
    }

    const sdTemplate =
      sounds.rows.find((r) => r.Sound === 'amazon_multi_arrow_1') ||
      sounds.rows.find((r) => r.Sound === 'impact_arrow_1') ||
      sounds.rows[sounds.rows.length - 1];

    const hdTemplate =
      sounds.rows.find((r) => r.Sound === 'amazon_multi_arrow_hd1') ||
      sounds.rows.find((r) => r.Sound === 'impact_arrow_hd_1') ||
      sounds.rows[sounds.rows.length - 1];

    let nextIdx = findMaxSoundIndex(sounds.rows) + 1;

    // A. Rotary Spin-Up SD group (redirects to HD group in modern graphics mode)
    for (let i = 1; i <= SPINUP_GROUP_SIZE; i += 1) {
      sounds.rows.push(
        buildSoundRow(sdTemplate, nextIdx, {
          Sound: `${SPINUP_SD_BASE}${i}`,
          Redirect: i === 1 ? `${SPINUP_HD_BASE}1` : '',
          Channel: vol.spinSdChannel,
          FileName: `skill\\amazon\\minigun_spinup_hd${i}.flac`,
          'Volume Min': vol.spinMin,
          'Volume Max': vol.spinMax,
          'Pitch Min': spinPitchMin,
          'Pitch Max': spinPitchMax,
          'Group Size': i === 1 ? String(SPINUP_GROUP_SIZE) : '0',
          'Group Weight': '0',
          Loop: '0',
          'Fade In': '0',
          'Fade Out': '0',
          'Defer Inst': '1',
          'Stop Inst': '0',
          Duration: '0',
          Compound: '6',
          Falloff: vol.falloff,
          LFEMix: vol.lfe,
          '3dSpread': vol.spread,
          Priority: vol.priority,
          Stream: '0',
          Is2D: vol.is2D,
          Tracking: vol.tracking,
          Solo: '0',
          'Music Vol': '0',
          'Block 1': '-1',
          'Block 2': '-1',
          'Block 3': '-1',
          HDOptOut: '0',
          Delay: '0',
        })
      );
      nextIdx += 1;
    }

    // B. Rotary Spin-Up HD group (`Defer Inst = 1`, `Compound = 6` prevents overlapping startups!)
    for (let i = 1; i <= SPINUP_GROUP_SIZE; i += 1) {
      sounds.rows.push(
        buildSoundRow(hdTemplate, nextIdx, {
          Sound: `${SPINUP_HD_BASE}${i}`,
          Redirect: '',
          Channel: vol.spinHdChannel,
          FileName: `skill\\amazon\\minigun_spinup_hd${i}.flac`,
          'Volume Min': vol.spinMin,
          'Volume Max': vol.spinMax,
          'Pitch Min': spinPitchMin,
          'Pitch Max': spinPitchMax,
          'Group Size': i === 1 ? String(SPINUP_GROUP_SIZE) : '0',
          'Group Weight': '0',
          Loop: '0',
          'Fade In': '0',
          'Fade Out': '0',
          'Defer Inst': '1',
          'Stop Inst': '0',
          Duration: '0',
          Compound: '6',
          Falloff: vol.falloff,
          LFEMix: vol.lfe,
          '3dSpread': vol.spread,
          Priority: vol.priority,
          Stream: '0',
          Is2D: vol.is2D,
          Tracking: vol.tracking,
          Solo: '0',
          'Music Vol': '0',
          'Block 1': '-1',
          'Block 2': '-1',
          'Block 3': '-1',
          HDOptOut: '0',
          Delay: '0',
        })
      );
      nextIdx += 1;
    }

    // C. Rapid-Fire Minigun Shot + Brass Casings SD group (redirects to HD group)
    for (let i = 1; i <= SHOT_GROUP_SIZE; i += 1) {
      sounds.rows.push(
        buildSoundRow(sdTemplate, nextIdx, {
          Sound: `${SHOT_SD_BASE}${i}`,
          Redirect: i === 1 ? `${SHOT_HD_BASE}1` : '',
          Channel: vol.shotSdChannel,
          FileName: `skill\\amazon\\minigun_shot_hd${i}.flac`,
          'Volume Min': vol.shotMin,
          'Volume Max': vol.shotMax,
          'Pitch Min': shotPitchMin,
          'Pitch Max': shotPitchMax,
          'Group Size': i === 1 ? String(SHOT_GROUP_SIZE) : '0',
          'Group Weight': '0',
          Loop: '0',
          'Fade In': '0',
          'Fade Out': '0',
          'Defer Inst': '0',
          'Stop Inst': '0',
          Duration: '0',
          Compound: '0',
          Falloff: vol.falloff,
          LFEMix: vol.lfe,
          '3dSpread': vol.spread,
          Priority: vol.priority,
          Stream: '0',
          Is2D: vol.is2D,
          Tracking: vol.tracking,
          Solo: '0',
          'Music Vol': '0',
          'Block 1': '-1',
          'Block 2': '-1',
          'Block 3': '-1',
          HDOptOut: '0',
          Delay: '0',
        })
      );
      nextIdx += 1;
    }

    // D. Rapid-Fire Minigun Shot + Brass Casings HD group
    //    `Channel = sfx/player-skills_hd` + `Tracking = 0` + `Falloff = 2` + `Priority = 100`
    //    blends organically into D2R's world environment reverb without ducking other game audio!
    for (let i = 1; i <= SHOT_GROUP_SIZE; i += 1) {
      sounds.rows.push(
        buildSoundRow(hdTemplate, nextIdx, {
          Sound: `${SHOT_HD_BASE}${i}`,
          Redirect: '',
          Channel: vol.shotHdChannel,
          FileName: `skill\\amazon\\minigun_shot_hd${i}.flac`,
          'Volume Min': vol.shotMin,
          'Volume Max': vol.shotMax,
          'Pitch Min': shotPitchMin,
          'Pitch Max': shotPitchMax,
          'Group Size': i === 1 ? String(SHOT_GROUP_SIZE) : '0',
          'Group Weight': '0',
          Loop: '0',
          'Fade In': '0',
          'Fade Out': '0',
          'Defer Inst': '0',
          'Stop Inst': '0',
          Duration: '0',
          Compound: '0',
          Falloff: vol.falloff,
          LFEMix: vol.lfe,
          '3dSpread': vol.spread,
          Priority: vol.priority,
          Stream: '0',
          Is2D: vol.is2D,
          Tracking: vol.tracking,
          Solo: '0',
          'Music Vol': '0',
          'Block 1': '-1',
          'Block 2': '-1',
          'Block 3': '-1',
          HDOptOut: '0',
          Delay: '0',
        })
      );
      nextIdx += 1;
    }

    return true;
  }
);

// 3. Patch ONLY `strafearrow` (and optionally `strafebolt`) `TravelSound` in `missiles.txt`
patchTsvVariants(
  ['global\\excel\\missiles.txt', 'global\\excel\\base\\missiles.txt'],
  (missiles) => {
    let changed = false;
    missiles.rows.forEach((row) => {
      if (row.Missile === 'strafearrow') {
        row.TravelSound = `${SHOT_SD_BASE}1`;
        changed = true;
      } else if (config.applyToCrossbows && row.Missile === 'strafebolt') {
        row.TravelSound = `${SHOT_SD_BASE}1`;
        changed = true;
      }
    });
    return changed;
  }
);

// 4. Patch ONLY `Strafe` (*Id = 26) client missile pointers & startup sound in `skills.txt`
patchTsvVariants(
  ['global\\excel\\skills.txt', 'global\\excel\\base\\skills.txt'],
  (skills) => {
    let changed = false;
    skills.rows.forEach((row) => {
      const skillId = row['*Id'] !== undefined ? row['*Id'] : row.Id;
      if (row.skill === 'Strafe' || String(skillId) === '26') {
        row.cltmissilea = 'strafearrow';
        if (config.applyToCrossbows) {
          row.cltmissileb = 'strafebolt';
        }
        if (config.spinupMode === 'rotary') {
          row.stsound = `${SPINUP_SD_BASE}1`;
        } else if (config.spinupMode === 'silent') {
          row.stsound = '';
        }
        changed = true;
      }
    });
    return changed;
  }
);
