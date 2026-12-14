#!/usr/bin/env node
/**
 * End-to-end automated verification suite for `MinigunStrafe` D2RMM Mod
 * against extracted Diablo II: Resurrected 3.4.29496.0 game data.
 */

const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const PROJECT_ROOT = path.resolve(__dirname, '..');
const MOD_DIR = path.join(PROJECT_ROOT, 'MinigunStrafe');
const WORK_DATA_DIR =
  process.argv[2] || '/Users/justinchen/Downloads/Work/data/data';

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
      const norm = relPath.split('\\').join(path.sep);
      if (writtenTsvs.has(relPath)) {
        return parseTsv(writtenTsvs.get(relPath));
      }
      const full = path.join(WORK_DATA_DIR, norm);
      if (!fs.existsSync(full)) {
        throw new Error(`File not found in CASC extraction: ${full}`);
      }
      return parseTsv(fs.readFileSync(full, 'utf8'));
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

console.log('=== [1/4] Validating mod.json schema & FLAC audio headers ===');
const modJson = JSON.parse(
  fs.readFileSync(path.join(MOD_DIR, 'mod.json'), 'utf8')
);
assert.equal(typeof modJson.name, 'string');
assert.equal(modJson.version, '1.3.0');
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
console.log(`  Verified all ${expectedFlacs.length} FLAC files (44.1kHz, 16-bit, Stereo).`);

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
  const origRaw = fs.readFileSync(
    path.join(WORK_DATA_DIR, rel.split('\\').join(path.sep)),
    'utf8'
  );
  const orig = parseTsv(origRaw);
  const patched = parseTsv(sim.writtenTsvs.get(rel));

  assert.deepEqual(patched.headers, orig.headers);
  assert.equal(patched.rows.length, orig.rows.length);

  patched.rows.forEach((row, idx) => {
    const origRow = orig.rows[idx];
    if (row.skill === 'Strafe') {
      assert.equal(row.cltmissilea, 'strafearrow');
      assert.equal(row.cltmissileb, 'strafebolt');
      assert.equal(row.stsound, 'amazon_strafe_spinup_1');
      // Every other column (damage, synergies, frame rollback, attack rate, mana) MUST be untouched!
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
      // Attack, Multiple Shot, Guided Arrow, Magic Arrow, Dodge, Warlock skills: 100% bit-identical!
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
  const orig = parseTsv(
    fs.readFileSync(
      path.join(WORK_DATA_DIR, rel.split('\\').join(path.sep)),
      'utf8'
    )
  );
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
      // arrow (Normal Attack & A1 Rogue), bolt, multipleshotarrow, guidedarrow: 100% bit-identical!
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
  const orig = parseTsv(
    fs.readFileSync(
      path.join(WORK_DATA_DIR, rel.split('\\').join(path.sep)),
      'utf8'
    )
  );
  const patched = parseTsv(sim.writtenTsvs.get(rel));

  assert.deepEqual(patched.headers, orig.headers);
  assert.equal(
    patched.rows.length,
    orig.rows.length + 18,
    'Expected 18 appended sound rows (3 SD spinup + 3 HD spinup + 6 SD shot + 6 HD shot)'
  );

  const origLastIdx = parseInt(orig.rows[orig.rows.length - 1]['*Index'], 10);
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
  assert.equal(hdShotHead.Falloff, '3');
  assert.equal(hdShotHead.Priority, '200');
  assert.equal(hdShotHead['3dSpread'], '180');
  assert.equal(hdShotHead.Channel, 'sfx/combat/impacts_hd');
  assert.equal(hdShotHead['Volume Min'], '255');
  assert.equal(hdShotHead['Volume Max'], '255');
  assert.equal(hdShotHead['Pitch Min'], '98');
  assert.equal(hdShotHead['Pitch Max'], '102');

  const hdSpinHead = appended.find((r) => r.Sound === 'amazon_strafe_spinup_hd1');
  assert.equal(hdSpinHead['Group Size'], '3');
  assert.equal(hdSpinHead['Defer Inst'], '1');
  assert.equal(hdSpinHead.Compound, '6');
});
console.log('  Verified sounds.txt & base/sounds.txt: sequential *Index, Group Size, Compound=0, and FLAC paths.');

console.log('=== [3/4] Testing D2RMM Option Matrix (Crossbow toggle, Spin-up modes, Presets) ===');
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
console.log('  Verified all configuration toggles behave deterministically.');

console.log('=== [4/4] ALL VERIFICATION CHECKS PASSED! ===');
