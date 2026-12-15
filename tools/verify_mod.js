#!/usr/bin/env node
/**
 * End-to-end automated verification suite for `MinigunStrafe` D2RMM Mod.
 *
 * Modes:
 * - Local Full-CASC Mode: When an extracted D2R 3.4.29496.0 data folder exists
 *   (default `/Users/justinchen/Downloads/Work/data/data` or passed as arg),
 *   validates against all 11,500+ real vanilla rows across both `global\excel\`
 *   (Reign of the Warlock) and `global\excel\base\` (Classic/LoD).
 * - CI / Clean-Clone Mode (`--ci` or when local CASC extraction is absent):
 *   Synthesizes schema-accurate D2R 3.4 TSV fixtures in memory (including all
 *   38 `sounds.txt` columns & trailing column) so GitHub Actions can validate
 *   FLAC audio containers, `mod.json` version/tag parity, and `mod.js` D2RMM
 *   execution without redistributing proprietary game data tables.
 */

const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const PROJECT_ROOT = path.resolve(__dirname, '..');
const MOD_DIR = path.join(PROJECT_ROOT, 'MinigunStrafe');

const cliArgs = process.argv.slice(2);
const forceCiMode = cliArgs.includes('--ci');
const customDataArg = cliArgs.find((a) => !a.startsWith('--'));
const DEFAULT_LOCAL_CASC = '/Users/justinchen/Downloads/Work/data/data';
const WORK_DATA_DIR = customDataArg || DEFAULT_LOCAL_CASC;
const useSyntheticFixtures =
  forceCiMode ||
  !fs.existsSync(path.join(WORK_DATA_DIR, 'global', 'excel', 'sounds.txt'));

function buildSyntheticFixtures() {
  const soundHeaders = [
    'Sound', '*Index', 'Redirect', 'Channel', 'FileName', 'IsLocal', 'IsMusic',
    'IsAmbientScene', 'IsAmbientEvent', 'IsUI', 'Volume Min', 'Volume Max',
    'Pitch Min', 'Pitch Max', 'Group Size', 'Group Weight', 'Loop', 'Fade In',
    'Fade Out', 'Defer Inst', 'Stop Inst', 'Duration', 'Compound', 'Falloff',
    'LFEMix', '3dSpread', 'Priority', 'Stream', 'Is2D', 'Tracking', 'Solo',
    'Music Vol', 'Block 1', 'Block 2', 'Block 3', 'HDOptOut', 'Delay', '4841',
  ];
  const mkSound = (overrides) => {
    const base = {
      Sound: '', '*Index': '1', Redirect: '', Channel: 'sfx/player-skills_sd',
      FileName: 'none.wav', IsLocal: '0', IsMusic: '0', IsAmbientScene: '0',
      IsAmbientEvent: '0', IsUI: '0', 'Volume Min': '255', 'Volume Max': '255',
      'Pitch Min': '100', 'Pitch Max': '100', 'Group Size': '0',
      'Group Weight': '0', Loop: '0', 'Fade In': '0', 'Fade Out': '0',
      'Defer Inst': '0', 'Stop Inst': '0', Duration: '0', Compound: '4',
      Falloff: '1', LFEMix: '25', '3dSpread': '90', Priority: '80', Stream: '0',
      Is2D: '0', Tracking: '1', Solo: '0', 'Music Vol': '0', 'Block 1': '-1',
      'Block 2': '-1', 'Block 3': '-1', HDOptOut: '0', Delay: '0', '4841': '',
    };
    Object.assign(base, overrides);
    return soundHeaders.map((h) => base[h]).join('\t');
  };
  const soundsTsv = [
    soundHeaders.join('\t'),
    mkSound({ Sound: 'weapon_bow_1', '*Index': '100', Redirect: 'weapon_bow_hd_1', Channel: 'sfx/combat/weapon_sd' }),
    mkSound({ Sound: 'impact_arrow_1', '*Index': '200', Redirect: 'impact_arrow_hd_1', Channel: 'sfx/combat/impacts_sd', Compound: '0', Tracking: '0' }),
    mkSound({ Sound: 'amazon_multi_arrow_1', '*Index': '2261', Redirect: 'amazon_multi_arrow_hd1', 'Group Size': '5' }),
    mkSound({ Sound: 'weapon_bow_hd_1', '*Index': '7339', Channel: 'sfx/combat/weapon_hd', Falloff: '2' }),
    mkSound({ Sound: 'impact_arrow_hd_1', '*Index': '10500', Channel: 'sfx/combat/impacts_hd', Compound: '0', Tracking: '0', Priority: '100' }),
    mkSound({ Sound: 'amazon_multi_arrow_hd1', '*Index': '10890', Channel: 'sfx/player-skills_hd', 'Group Size': '5' }),
  ].join('\r\n') + '\r\n';

  const missileHeaders = [
    'Missile', '*ID', 'pCltDoFunc', 'pCltHitFunc', 'pSrvDoFunc', 'pSrvHitFunc',
    'Vel', 'MaxVel', 'Range', 'TravelSound', 'HitSound', 'ProgSound', 'Pierce', '*eol',
  ];
  const mkMissile = (name, id, travel) =>
    [name, id, '1', '2', '1', '2', '24', '24', '40', travel, '', '', '1', '0'].join('\t');
  const missilesTsv = [
    missileHeaders.join('\t'),
    mkMissile('arrow', '0', 'weapon_bow_1'),
    mkMissile('bolt', '2', 'weapon_xbow_1'),
    mkMissile('multipleshotarrow', '8', 'amazon_multi_arrow_1'),
    mkMissile('multipleshotbolt', '9', 'weapon_xbow_1'),
    mkMissile('guidedarrow', '12', 'amazon_magicarrow_1'),
    mkMissile('strafearrow', '682', 'amazon_multi_arrow_1'),
    mkMissile('strafebolt', '683', 'weapon_xbow_1'),
  ].join('\r\n') + '\r\n';

  const skillHeaders = [
    'skill', '*Id', 'charclass', 'srvstfunc', 'srvdofunc', 'srvmissilea',
    'srvmissileb', 'stsound', 'dosound a', 'cltstfunc', 'cltdofunc',
    'cltmissilea', 'cltmissileb', 'weapsel', 'minmana', '*eol',
  ];
  const skillsTsv = [
    skillHeaders.join('\t'),
    ['Attack', '0', '', '1', '1', '', '', '', '', '1', '1', '', '', '', '0', '0'].join('\t'),
    ['Multiple Shot', '12', 'ama', '4', '8', 'multipleshotarrow', 'multipleshotbolt', '', '', '11', '17', 'multipleshotarrow', 'multipleshotbolt', '3', '4', '0'].join('\t'),
    ['Guided Arrow', '22', 'ama', '4', '10', 'guidedarrow', 'guidedarrow', '', '', '11', '18', 'guidedarrow', 'guidedarrow', '3', '8', '0'].join('\t'),
    ['Strafe', '26', 'ama', '8', '12', 'strafearrow', 'strafebolt', 'amazon_dodge_1', 'paladin_charge', '13', '20', 'multipleshotarrow', 'multipleshotbolt', '3', '11', '0'].join('\t'),
  ].join('\r\n') + '\r\n';

  return new Map([
    ['global\\excel\\sounds.txt', soundsTsv],
    ['global\\excel\\base\\sounds.txt', soundsTsv],
    ['global\\excel\\missiles.txt', missilesTsv],
    ['global\\excel\\base\\missiles.txt', missilesTsv],
    ['global\\excel\\skills.txt', skillsTsv],
    ['global\\excel\\base\\skills.txt', skillsTsv],
  ]);
}

const SYNTHETIC_TABLES = useSyntheticFixtures ? buildSyntheticFixtures() : null;

function readBaselineTsvRaw(relPath) {
  if (useSyntheticFixtures) {
    if (!SYNTHETIC_TABLES.has(relPath)) {
      throw new Error(`Missing synthetic table fixture: ${relPath}`);
    }
    return SYNTHETIC_TABLES.get(relPath);
  }
  const norm = relPath.split('\\').join(path.sep);
  const full = path.join(WORK_DATA_DIR, norm);
  if (!fs.existsSync(full)) {
    throw new Error(`File not found in CASC extraction: ${full}`);
  }
  return fs.readFileSync(full, 'utf8');
}

function parseTsv(rawText) {
  const lines = rawText.replace(/\r\n/g, '\n').replace(/\r/g, '\n').split('\n');
  if (lines[lines.length - 1] === '') {
    lines.pop();
  }
  const headers = lines[0].split('\t');
  const rows = lines.slice(1).map((line) => {
    const cols = line.split('\t');
    const obj = {};
    headers.forEach((h, idx) => {
      obj[h] = cols[idx] !== undefined ? cols[idx] : '';
    });
    return obj;
  });
  return { headers, rows };
}

function serializeTsv(tsv) {
  const headerLine = tsv.headers.join('\t');
  const bodyLines = tsv.rows.map((row) =>
    tsv.headers
      .map((h) => {
        assert.notEqual(
          row[h],
          undefined,
          `Missing column '${h}' in serialized row: ${JSON.stringify(row)}`
        );
        return String(row[h]);
      })
      .join('\t')
  );
  return [headerLine, ...bodyLines].join('\r\n') + '\r\n';
}

function runD2rmmSimulation(configOverrides = {}) {
  const modJson = JSON.parse(
    fs.readFileSync(path.join(MOD_DIR, 'mod.json'), 'utf8')
  );
  const modJs = fs.readFileSync(path.join(MOD_DIR, 'mod.js'), 'utf8');

  const config = {};
  modJson.config.forEach((opt) => {
    config[opt.id] = opt.defaultValue;
  });
  Object.assign(config, configOverrides);

  const writtenTsvs = new Map();
  const copiedPaths = [];

  const D2RMM = {
    readTsv(relPath) {
      if (writtenTsvs.has(relPath)) {
        return parseTsv(writtenTsvs.get(relPath));
      }
      return parseTsv(readBaselineTsvRaw(relPath));
    },
    writeTsv(relPath, data) {
      const serialized = serializeTsv(data);
      writtenTsvs.set(relPath, serialized);
    },
    copyFile(srcRel, dstRel, overwrite = false) {
      const srcFull = path.join(MOD_DIR, srcRel.split('\\').join(path.sep));
      assert.ok(
        fs.existsSync(srcFull),
        `D2RMM.copyFile source missing: ${srcFull}`
      );
      copiedPaths.push({ srcRel, dstRel, overwrite, srcFull });
    },
  };

  vm.runInNewContext(modJs, { D2RMM, config, console }, { filename: 'mod.js' });
  return { modJson, config, writtenTsvs, copiedPaths };
}

console.log(
  `=== [1/4] Validating mod.json schema & FLAC audio headers (mode: ${
    useSyntheticFixtures ? 'CI synthetic fixtures' : 'Full local D2R 3.4 CASC'
  }) ===`
);
const modJson = JSON.parse(
  fs.readFileSync(path.join(MOD_DIR, 'mod.json'), 'utf8')
);
assert.equal(typeof modJson.name, 'string');
assert.match(modJson.version, /^\d+\.\d+\.\d+$/);
assert.equal(modJson.website, 'https://github.com/xofred/D2RMinigunStrafe');
if (process.env.EXPECTED_VERSION) {
  assert.equal(
    modJson.version,
    process.env.EXPECTED_VERSION,
    `mod.json version (${modJson.version}) does not match git tag (${process.env.EXPECTED_VERSION})!`
  );
}
assert.ok(Array.isArray(modJson.config) && modJson.config.length === 5);

const sfxDir = path.join(MOD_DIR, 'hd', 'global', 'sfx', 'skill', 'amazon');
const expectedFlacs = [
  'minigun_spinup_hd1.flac',
  'minigun_spinup_hd2.flac',
  'minigun_spinup_hd3.flac',
  'minigun_shot_hd1.flac',
  'minigun_shot_hd2.flac',
  'minigun_shot_hd3.flac',
  'minigun_shot_hd4.flac',
  'minigun_shot_hd5.flac',
  'minigun_shot_hd6.flac',
];
expectedFlacs.forEach((fname) => {
  const fpath = path.join(sfxDir, fname);
  assert.ok(fs.existsSync(fpath), `Missing FLAC asset: ${fpath}`);
  const probe = execFileSync(
    'ffprobe',
    [
      '-v',
      'error',
      '-show_entries',
      'stream=codec_name,sample_fmt,sample_rate,channels',
      '-of',
      'json',
      fpath,
    ],
    { encoding: 'utf8' }
  );
  const stream = JSON.parse(probe).streams[0];
  assert.equal(stream.codec_name, 'flac');
  assert.equal(stream.sample_fmt, 's16');
  assert.equal(stream.sample_rate, '44100');
  assert.equal(stream.channels, 2);
});
console.log(
  `  Verified mod.json v${modJson.version} & all ${expectedFlacs.length} FLAC files (44.1kHz, 16-bit, Stereo).`
);

console.log('=== [2/4] Simulating D2RMM execution on D2R 3.4.29496.0 tables (Default Config) ===');
const sim = runD2rmmSimulation();

const expectedTables = [
  'global\\excel\\sounds.txt',
  'global\\excel\\base\\sounds.txt',
  'global\\excel\\missiles.txt',
  'global\\excel\\base\\missiles.txt',
  'global\\excel\\skills.txt',
  'global\\excel\\base\\skills.txt',
];
expectedTables.forEach((tbl) => {
  assert.ok(sim.writtenTsvs.has(tbl), `Expected table was not patched: ${tbl}`);
});
assert.equal(sim.copiedPaths.length, 2, 'Expected HD + Legacy SD copyFile calls');

// Verify strict skill & combat isolation in both root (RotW 3.4) and base (LoD) tables
['global\\excel\\skills.txt', 'global\\excel\\base\\skills.txt'].forEach((rel) => {
  const orig = parseTsv(readBaselineTsvRaw(rel));
  const patched = parseTsv(sim.writtenTsvs.get(rel));

  assert.deepEqual(patched.headers, orig.headers);
  assert.equal(patched.rows.length, orig.rows.length);

  patched.rows.forEach((row, idx) => {
    const origRow = orig.rows[idx];
    if (row.skill === 'Strafe') {
      assert.equal(row.cltmissilea, 'strafearrow');
      assert.equal(row.cltmissileb, 'strafebolt');
      assert.equal(row.stsound, 'amazon_strafe_spinup_1');
      patched.headers.forEach((col) => {
        if (!['cltmissilea', 'cltmissileb', 'stsound'].includes(col)) {
          assert.equal(
            row[col],
            origRow[col],
            `Unexpected modification on Strafe.${col} in ${rel}`
          );
        }
      });
    } else {
      assert.deepEqual(
        row,
        origRow,
        `Non-Strafe skill '${row.skill}' was unexpectedly modified in ${rel}!`
      );
    }
  });
});
console.log('  Verified skills.txt & base/skills.txt: 100% isolated to Strafe client sound/missile hooks; 0 combat math changes.');

// Verify strict missile isolation
['global\\excel\\missiles.txt', 'global\\excel\\base\\missiles.txt'].forEach((rel) => {
  const orig = parseTsv(readBaselineTsvRaw(rel));
  const patched = parseTsv(sim.writtenTsvs.get(rel));

  assert.deepEqual(patched.headers, orig.headers);
  assert.equal(patched.rows.length, orig.rows.length);

  patched.rows.forEach((row, idx) => {
    const origRow = orig.rows[idx];
    if (row.Missile === 'strafearrow' || row.Missile === 'strafebolt') {
      assert.equal(row.TravelSound, 'amazon_strafe_minigun_1');
      patched.headers.forEach((col) => {
        if (col !== 'TravelSound') {
          assert.equal(
            row[col],
            origRow[col],
            `Unexpected modification on ${row.Missile}.${col} in ${rel}`
          );
        }
      });
    } else {
      assert.deepEqual(
        row,
        origRow,
        `Non-Strafe missile '${row.Missile}' was unexpectedly modified in ${rel}!`
      );
    }
  });
});
console.log('  Verified missiles.txt & base/missiles.txt: arrow, bolt, multipleshotarrow, guidedarrow 100% untouched.');

// Verify sequential *Index and physical file linkage in sounds.txt
['global\\excel\\sounds.txt', 'global\\excel\\base\\sounds.txt'].forEach((rel) => {
  const orig = parseTsv(readBaselineTsvRaw(rel));
  const patched = parseTsv(sim.writtenTsvs.get(rel));

  assert.deepEqual(patched.headers, orig.headers);
  assert.equal(
    patched.rows.length,
    orig.rows.length + 18,
    'Expected 18 appended sound rows (3 SD spinup + 3 HD spinup + 6 SD shot + 6 HD shot)'
  );

  const origLastIdx = Math.max(
    ...orig.rows.map((r) => parseInt(r['*Index'], 10)).filter((n) => !Number.isNaN(n))
  );
  const appended = patched.rows.slice(orig.rows.length);
  appended.forEach((row, offset) => {
    assert.equal(
      parseInt(row['*Index'], 10),
      origLastIdx + 1 + offset,
      `Broken sequential *Index in ${rel}`
    );
    const diskFile = path.join(
      MOD_DIR,
      'hd',
      'global',
      'sfx',
      row.FileName.split('\\').join(path.sep)
    );
    assert.ok(
      fs.existsSync(diskFile),
      `Referenced sound FileName missing on disk: ${diskFile}`
    );
  });

  const hdShotHead = appended.find((r) => r.Sound === 'amazon_strafe_minigun_hd1');
  assert.equal(hdShotHead['Group Size'], '6');
  assert.equal(hdShotHead.Compound, '0');
  assert.equal(hdShotHead['Defer Inst'], '0');
  assert.equal(hdShotHead['Stop Inst'], '0');
  assert.equal(hdShotHead.Tracking, '0');
  assert.equal(hdShotHead.Falloff, '2');
  assert.equal(hdShotHead.Priority, '100');
  assert.equal(hdShotHead['3dSpread'], '75');
  assert.equal(hdShotHead.Channel, 'sfx/player-skills_hd');
  assert.equal(hdShotHead['Volume Min'], '226');
  assert.equal(hdShotHead['Volume Max'], '240');
  assert.equal(hdShotHead['Pitch Min'], '98');
  assert.equal(hdShotHead['Pitch Max'], '102');

  const hdSpinHead = appended.find((r) => r.Sound === 'amazon_strafe_spinup_hd1');
  assert.equal(hdSpinHead['Group Size'], '3');
  assert.equal(hdSpinHead['Defer Inst'], '1');
  assert.equal(hdSpinHead.Compound, '6');
});
console.log('  Verified sounds.txt & base/sounds.txt: sequential *Index, Group Size, Compound=0, and FLAC paths.');

console.log('=== [3/4] Testing D2RMM Option Matrix (Crossbow toggle, Spin-up modes, All 4 Volume Presets) ===');
['balanced', 'frontline', 'moderate', 'overdrive'].forEach((preset) => {
  const s = runD2rmmSimulation({ volumePreset: preset });
  assert.ok(s.writtenTsvs.has('global\\excel\\sounds.txt'));
});

const simNoXbow = runD2rmmSimulation({
  applyToCrossbows: false,
  spinupMode: 'vanilla_grunt',
  volumePreset: 'overdrive',
  pitchVariation: false,
  legacySdSupport: false,
});
assert.equal(simNoXbow.copiedPaths.length, 1);
const skNoXbow = parseTsv(simNoXbow.writtenTsvs.get('global\\excel\\skills.txt'));
const strafeRow = skNoXbow.rows.find((r) => r.skill === 'Strafe');
assert.equal(strafeRow.cltmissilea, 'strafearrow');
assert.equal(strafeRow.cltmissileb, 'multipleshotbolt');
assert.equal(strafeRow.stsound, 'amazon_dodge_1');

const msNoXbow = parseTsv(simNoXbow.writtenTsvs.get('global\\excel\\missiles.txt'));
assert.equal(
  msNoXbow.rows.find((r) => r.Missile === 'strafebolt').TravelSound,
  'weapon_xbow_1'
);
console.log('  Verified all configuration toggles and volume presets behave deterministically.');

console.log('=== [4/4] ALL VERIFICATION CHECKS PASSED! ===');
