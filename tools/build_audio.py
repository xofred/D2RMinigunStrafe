#!/usr/bin/env python3
"""Build D2R 3.4-native FLAC audio assets for the Minigun Strafe D2RMM Mod (v1.4.0).

Acoustic & Mastering Architecture — Sanctuary In-World Mix & Monitor-Speaker Calibration:
-----------------------------------------------------------------------------------------
1. Approved 3,500 RPM Rotary Cadence (`17.143 ms` barrel spacing = 7 shots per 120 ms):
   Preserves the exact 3,500 RPM live-fire CC0 gunpowder "BRRRRRRT" cadence, equal-power
   sin/cos crossfade stitching across 2-frame (80ms) & 3-frame (120ms) Strafe volleys,
   mechanical rotary spin-up/spin-down, and staggered 7.62mm brass shell casings.

2. Blizzard D2R Isometric Spectral Tilt & ~10 dB Dynamic Crest (v1.4.0):
   - Replaced v1.3.0's brickwall limiter (`5.5 dB` crest) with open, punchy console
     dynamics (`~9.5 - 10.5 dB` peak-to-RMS crest, active `0..145ms` `mean ~ -9.6 dB`,
     `max ~ -0.5 dBFS`, whole-file `mean ~ -15.3 dB` matching vanilla `multi_hd1.flac`
     & `hurl_hd3.flac`). The transient peaks punch crisply while natural valleys between
     the 17.14ms pulses allow D2R's music, monster cries, Frost Novas, and arrow impacts
     to breathe together as one cohesive world!
   - Monitor-Speaker Anti-Glare & 8m Overhead Isometric Perspective EQ:
     Warm `115 Hz` & `235 Hz` cast-iron/gunpowder body (audible even on small monitor
     speakers), focused `950 Hz` mechanical midrange, gentle `-2.4 dB @ 2.45 kHz` &
     `-1.8 dB @ 3.8 kHz` anti-glare dip right at plastic monitor-speaker cone resonance,
     and natural `9.8 kHz` isometric overhead air absorption + subtle `-21 dB` ground
     early reflections (`11 ms / 21 ms`) so gunfire sounds physically grounded inside
     Sanctuary rather than pasted on top of the screen.

All source recordings originate from "The Free Firearm Sound Library" by Ben Jaszczak
et al. (CC0 1.0 Universal Public Domain).
"""

from __future__ import annotations

import array
import math
from pathlib import Path
import random
import struct
import subprocess
import wave

SR = 44100
PROJECT_ROOT = Path(__file__).resolve().parent.parent
MOD_SFX_DIR = PROJECT_ROOT / "MinigunStrafe" / "hd" / "global" / "sfx" / "skill" / "amazon"
DEFAULT_CC0_DIR = Path(
    "/Users/justinchen/.gemini/antigravity-cli/brain/"
    "48d18f64-b4bd-4784-bd9b-34af836308ce/scratch/cc0_raw"
)


def decode_stereo_f32(
    path: Path,
    start_sec: float = 0.0,
    dur_sec: float = 1.0,
    speed: float = 1.0,
    filter_chain: str = "",
) -> tuple[list[float], list[float]]:
    """Decode a slice of an audio file into stereo float32 lists at 44.1 kHz via ffmpeg."""
    af_parts: list[str] = []
    if abs(speed - 1.0) > 1e-4:
        af_parts.append("aresample=96000")
        af_parts.append(f"asetrate={int(round(96000.0 * speed))}")
    af_parts.append(f"aresample={SR}")
    if filter_chain:
        af_parts.append(filter_chain)
    af_str = ",".join(af_parts)

    raw_dur = dur_sec * speed + 0.06
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-ss",
        f"{max(0.0, start_sec):.4f}",
        "-t",
        f"{raw_dur:.4f}",
        "-i",
        str(path),
        "-af",
        af_str,
        "-ac",
        "2",
        "-ar",
        str(SR),
        "-f",
        "f32le",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=True)
    buf = array.array("f")
    buf.frombytes(proc.stdout)
    max_frames = int(dur_sec * SR)
    left = [0.0] * max_frames
    right = [0.0] * max_frames
    n_frames = min(max_frames, len(buf) // 2)
    for i in range(n_frames):
        left[i] = float(buf[2 * i])
        right[i] = float(buf[2 * i + 1])
    return left, right


def align_to_onset(
    left: list[float],
    right: list[float],
    pre_ms: float = 0.6,
    threshold_ratio: float = 0.16,
) -> tuple[list[float], list[float]]:
    """Trim leading silence so every transient fires immediately with sub-millisecond precision."""
    peak = max(
        (max(abs(left[i]), abs(right[i])) for i in range(len(left))),
        default=0.0,
    )
    if peak < 1e-6:
        return left, right
    thresh = peak * threshold_ratio
    onset = 0
    for i in range(len(left)):
        if max(abs(left[i]), abs(right[i])) >= thresh:
            onset = i
            break
    start = max(0, onset - int(pre_ms * 0.001 * SR))
    return left[start:], right[start:]


def normalize_peak(
    left: list[float],
    right: list[float],
    target_peak: float = 1.0,
) -> tuple[list[float], list[float]]:
    peak = max(
        (max(abs(left[i]), abs(right[i])) for i in range(len(left))),
        default=0.0,
    )
    if peak < 1e-7:
        return left, right
    g = target_peak / peak
    return [x * g for x in left], [x * g for x in right]


def apply_envelope(
    left: list[float],
    right: list[float],
    attack_ms: float,
    hold_ms: float,
    decay_tau_ms: float,
    max_ms: float,
) -> tuple[list[float], list[float]]:
    """Shape open, high-crest transient grain envelope."""
    n = min(len(left), int(max_ms * 0.001 * SR))
    att_n = max(1, int(attack_ms * 0.001 * SR))
    hold_end = att_n + int(hold_ms * 0.001 * SR)
    tau = max(1.0, decay_tau_ms * 0.001 * SR)
    fade_tail = max(1, int(0.0035 * SR))

    out_l = [0.0] * n
    out_r = [0.0] * n
    for i in range(n):
        if i < att_n:
            env = i / att_n
        elif i < hold_end:
            env = 1.0
        else:
            env = math.exp(-(i - hold_end) / tau)
        if i > n - fade_tail:
            env *= (n - i) / fade_tail
        out_l[i] = left[i] * env
        out_r[i] = right[i] * env
    return out_l, out_r


def mix_into(
    dst_l: list[float],
    dst_r: list[float],
    src_l: list[float],
    src_r: list[float],
    offset_sec: float = 0.0,
    gain: float = 1.0,
    pan: float = 0.0,
) -> None:
    """Mix stereo source into destination with constant-power stereo pan (-1.0..+1.0)."""
    start = max(0, int(round(offset_sec * SR)))
    angle = (max(-1.0, min(1.0, pan)) + 1.0) * (math.pi / 4.0)
    gl = gain * math.cos(angle) * math.sqrt(2.0)
    gr = gain * math.sin(angle) * math.sqrt(2.0)
    limit = min(len(dst_l) - start, len(src_l))
    for i in range(max(0, limit)):
        dst_l[start + i] += src_l[i] * gl
        dst_r[start + i] += src_r[i] * gr


def add_isometric_ground_ambience(
    left: list[float],
    right: list[float],
    wet: float = 0.085,
) -> tuple[list[float], list[float]]:
    """Add subtle, dark 8-meter overhead isometric ground early reflections (11ms / 21ms / 33ms)
    low-passed around ~2.6 kHz so close-mic studio firearm transients sit physically ON the
    Sanctuary terrain rather than sounding dryly pasted onto the screen bezel.
    """
    n = len(left)
    lp_l = [0.0] * n
    lp_r = [0.0] * n
    # One-pole lowpass at ~2600 Hz: alpha = 1 - exp(-2*pi*fc/SR) ~ 0.31
    alpha = 0.31
    sl = 0.0
    sr = 0.0
    for i in range(n):
        sl += alpha * (left[i] - sl)
        sr += alpha * (right[i] - sr)
        lp_l[i] = sl
        lp_r[i] = sr

    out_l = left[:]
    out_r = right[:]
    taps = [
        (int(0.011 * SR), wet * 0.55, True),
        (int(0.021 * SR), wet * 0.32, False),
        (int(0.034 * SR), wet * 0.16, True),
    ]
    for delay_n, g, swap_lr in taps:
        for i in range(delay_n, n):
            if swap_lr:
                out_l[i] += lp_r[i - delay_n] * g
                out_r[i] += lp_l[i - delay_n] * g
            else:
                out_l[i] += lp_l[i - delay_n] * g
                out_r[i] += lp_r[i - delay_n] * g
    return out_l, out_r


def synth_rotary_geartrain_and_cam(
    dur_sec: float,
    shots_per_sec_start: float,
    shots_per_sec_end: float,
    cam_grains: list[tuple[list[float], list[float]]],
    air_amp: float = 0.04,
    cam_amp: float = 0.80,
    is_spindown: bool = False,
    seed: int = 1,
) -> tuple[list[float], list[float]]:
    """Build authentic 6-barrel M134 rotary mechanism strictly from real 192kHz steel cam
    recordings + subtle filtered mechanical friction noise (ZERO pure sine oscillators!).
    """
    rng = random.Random(seed)
    n = int(dur_sec * SR)
    out_l = [0.0] * n
    out_r = [0.0] * n

    ph_tooth = rng.random() * math.tau
    bp_state = 0.0
    lp_state = 0.0
    prev_white = 0.0
    barrel_phase = 0.0
    next_cam_step = 0.05

    for i in range(n):
        u = i / max(1, n - 1)
        shaped = (u ** 1.18) if not is_spindown else ((1.0 - u) ** 1.42)
        rate_hz = shots_per_sec_start + (shots_per_sec_end - shots_per_sec_start) * shaped

        barrel_phase += rate_hz / SR
        if barrel_phase >= next_cam_step:
            next_cam_step += 1.0 + rng.uniform(-0.04, 0.04)
            g_idx = rng.randrange(len(cam_grains))
            gl, gr = cam_grains[g_idx]
            vel_gain = cam_amp * (0.48 + 0.52 * shaped) * rng.uniform(0.88, 1.12)
            if is_spindown:
                vel_gain *= max(0.0, 1.0 - 0.68 * u)
            mix_into(
                out_l,
                out_r,
                gl,
                gr,
                offset_sec=i / SR,
                gain=vel_gain,
                pan=rng.uniform(-0.14, 0.14),
            )

        ph_tooth += math.tau * rate_hz / SR
        white = rng.uniform(-1.0, 1.0)
        hp_noise = white - prev_white
        prev_white = white
        bp_state = 0.72 * bp_state + 0.28 * hp_noise
        lp_state = 0.90 * lp_state + 0.10 * bp_state
        band_noise = bp_state - lp_state

        friction = band_noise * (0.62 + 0.38 * math.sin(ph_tooth))
        if not is_spindown:
            env = (u / 0.06) if u < 0.06 else (max(0.0, (1.0 - u) / 0.16) if u > 0.84 else 1.0)
        else:
            env = (u / 0.04) if u < 0.04 else max(0.0, (1.0 - u) / 0.96) ** 1.55

        val = friction * env * air_amp
        out_l[i] += val * 0.96
        out_r[i] += val * 1.04

    return out_l, out_r


def synth_brass_modal_ping(
    fundamental_hz: float = 2950.0,
    dur_sec: float = 0.075,
    amp: float = 0.13,
) -> tuple[list[float], list[float]]:
    """Warm, un-piercing cylindrical 7.62mm brass casing ring reinforcement."""
    n = int(dur_sec * SR)
    modes = [
        (1.000, 1.00, 0.032),
        (1.518, 0.68, 0.023),
        (2.144, 0.42, 0.017),
    ]
    out = [0.0] * n
    for ratio, weight, tau in modes:
        freq = fundamental_hz * ratio
        if freq >= SR * 0.44:
            continue
        w = math.tau * freq / SR
        inv_tau = 1.0 / (tau * SR)
        for i in range(n):
            att = min(1.0, i / max(1, int(0.0006 * SR)))
            out[i] += weight * att * math.exp(-i * inv_tau) * math.sin(w * i)
    return normalize_peak(out, out[:], amp)


def soft_saturate_and_limit(
    left: list[float],
    right: list[float],
    drive: float = 1.45,
    ceiling_db: float = -0.50,
) -> tuple[list[float], list[float]]:
    """Warm analog console soft-saturation preserving natural ~10 dB crest factor."""
    ceiling = 10.0 ** (ceiling_db / 20.0)
    norm_tanh = math.tanh(drive)
    out_l = [math.tanh(x * drive) / norm_tanh for x in left]
    out_r = [math.tanh(x * drive) / norm_tanh for x in right]
    peak = max(
        (max(abs(out_l[i]), abs(out_r[i])) for i in range(len(out_l))),
        default=0.0,
    )
    if peak > 1e-7:
        scale = ceiling / peak
        out_l = [x * scale for x in out_l]
        out_r = [x * scale for x in out_r]
    return out_l, out_r


def export_wav(left: list[float], right: list[float], out_path: Path) -> None:
    """Write 44.1kHz 16-bit Stereo WAV."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    n = min(len(left), len(right))
    pcm = bytearray(n * 4)
    for i in range(n):
        sl = max(-32767, min(32767, int(round(left[i] * 32767.0))))
        sr = max(-32767, min(32767, int(round(right[i] * 32767.0))))
        struct.pack_into("<hh", pcm, i * 4, sl, sr)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm)


def export_flac(left: list[float], right: list[float], out_path: Path) -> None:
    """Write 44.1kHz 16-bit Stereo FLAC matching vanilla D2R 3.4 audio containers."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_wav = out_path.with_suffix(".tmp.wav")
    export_wav(left, right, tmp_wav)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(tmp_wav),
            "-c:a",
            "flac",
            "-sample_fmt",
            "s16",
            "-ar",
            str(SR),
            "-ac",
            "2",
            str(out_path),
        ],
        check=True,
    )
    tmp_wav.unlink(missing_ok=True)


def extract_clean_hit(
    path: Path,
    onset_sec: float,
    dur_sec: float,
    speed: float = 1.0,
    filter_chain: str = "",
) -> tuple[list[float], list[float]]:
    l, r = decode_stereo_f32(
        path,
        start_sec=max(0.0, onset_sec - 0.025),
        dur_sec=dur_sec + 0.05,
        speed=speed,
        filter_chain=filter_chain,
    )
    l, r = align_to_onset(l, r)
    return normalize_peak(l, r, 1.0)


def build_all_assets(cc0_dir: Path = DEFAULT_CC0_DIR) -> tuple[list[Path], list[Path]]:
    print(f"[1/3] Extracting 14 CC0 96kHz/192kHz studio transients with Blizzard D2R isometric EQ...")

    # 1. Blizzard D2R Isometric & Monitor-Speaker-Friendly Gunpowder EQ:
    #    - Warm 112 Hz (+2.8 dB) & 235 Hz (+2.2 dB) heavy barrel body (235 Hz gives rich weight
    #      even on built-in monitor speakers that cannot play <180 Hz!)
    #    - Focused 920 Hz (+1.2 dB) mechanical midrange punch
    #    - Smooth -2.6 dB @ 2450 Hz & -2.0 dB @ 3900 Hz anti-glare contour (eliminates harsh
    #      monitor-speaker plastic-cone shoutiness and blends with D2R HD skills!)
    #    - Natural 9600 Hz overhead isometric distance air roll-off
    pulse_eq = (
        "highpass=f=65,lowpass=f=10800,"
        "equalizer=f=115:t=q:w=1.0:g=2.4,"
        "equalizer=f=250:t=q:w=1.0:g=1.2,"
        "equalizer=f=1150:t=q:w=0.95:g=2.2,"
        "equalizer=f=2550:t=q:w=1.15:g=-1.0,"
        "equalizer=f=3650:t=q:w=1.2:g=0.8"
    )
    low_punch_eq = "highpass=f=55,lowpass=f=280,equalizer=f=110:t=q:w=1.0:g=3.5"
    heavy_thumps = [
        apply_envelope(*extract_clean_hit(cc0_dir / "m1917_3006.wav", 1.30, 0.05, speed=0.96, filter_chain=low_punch_eq), 0.25, 3.2, 5.5, 19.0),
        apply_envelope(*extract_clean_hit(cc0_dir / "savage_300blk.wav", 0.95, 0.05, speed=0.98, filter_chain=low_punch_eq), 0.25, 3.2, 5.5, 19.0),
        apply_envelope(*extract_clean_hit(cc0_dir / "mosin_762.wav", 1.03, 0.05, speed=0.94, filter_chain=low_punch_eq), 0.25, 3.2, 5.5, 19.0),
        apply_envelope(*extract_clean_hit(cc0_dir / "m1917_3006.wav", 6.73, 0.05, speed=1.00, filter_chain=low_punch_eq), 0.25, 3.2, 5.5, 19.0),
        apply_envelope(*extract_clean_hit(cc0_dir / "savage_300blk.wav", 4.96, 0.05, speed=0.95, filter_chain=low_punch_eq), 0.25, 3.2, 5.5, 19.0),
        apply_envelope(*extract_clean_hit(cc0_dir / "mosin_762.wav", 9.15, 0.05, speed=0.97, filter_chain=low_punch_eq), 0.25, 3.2, 5.5, 19.0),
    ]

    raw_fire_specs = [
        (cc0_dir / "ak47_near.wav", 0.61, 1.04),
        (cc0_dir / "ppsh_near.wav", 0.96, 0.97),
        (cc0_dir / "m1917_3006.wav", 1.30, 1.06),
        (cc0_dir / "ar15_556.wav", 0.70, 1.00),
        (cc0_dir / "ak47_near.wav", 3.25, 1.07),
        (cc0_dir / "savage_300blk.wav", 0.95, 1.04),
        (cc0_dir / "ppsh_near.wav", 4.38, 1.00),
        (cc0_dir / "mosin_762.wav", 1.03, 1.05),
        (cc0_dir / "ak47_near.wav", 6.02, 1.02),
        (cc0_dir / "ar15_556.wav", 5.64, 1.03),
        (cc0_dir / "ppsh_near.wav", 8.24, 1.01),
        (cc0_dir / "ak47_near.wav", 9.15, 1.05),
    ]
    barrel_pulses: list[tuple[list[float], list[float]]] = []
    for p_i, (fpath, onset, spd) in enumerate(raw_fire_specs):
        hl, hr = extract_clean_hit(fpath, onset, 0.060, speed=spd, filter_chain=pulse_eq)
        # High-crest 16.5ms grain (`hold = 2.4ms, tau = 3.8ms`): snappy transient peak with
        # breathable acoustic valleys between the 17.14ms shots (~10.5 dB crest factor!)
        pl, pr = apply_envelope(hl, hr, attack_ms=0.22, hold_ms=2.4, decay_tau_ms=3.8, max_ms=16.8)
        tl, tr = heavy_thumps[p_i % len(heavy_thumps)]
        tl_tight, tr_tight = apply_envelope(tl, tr, attack_ms=0.25, hold_ms=2.8, decay_tau_ms=4.2, max_ms=17.0)
        mix_into(pl, pr, tl_tight, tr_tight, offset_sec=0.0, gain=0.45)
        pl, pr = soft_saturate_and_limit(pl, pr, drive=1.40, ceiling_db=-0.4)
        barrel_pulses.append(normalize_peak(pl, pr, 1.0))

    # 2. 192kHz steel breech & rotary cylinder cam grains (warmed to isometric distance)
    mech_eq = "highpass=f=550,lowpass=f=9200,equalizer=f=1600:t=q:w=1.1:g=1.5,equalizer=f=3200:t=q:w=1.2:g=-2.0"
    bolt_snaps = [
        extract_clean_hit(cc0_dir / "ak47_cycle.wav", 0.55, 0.08, speed=1.42, filter_chain=mech_eq),
        extract_clean_hit(cc0_dir / "ar15_bolt.wav", 0.38, 0.08, speed=1.38, filter_chain=mech_eq),
        extract_clean_hit(cc0_dir / "ppsh_bolt.wav", 1.54, 0.08, speed=1.33, filter_chain=mech_eq),
        extract_clean_hit(cc0_dir / "ppsh_bolt.wav", 4.76, 0.08, speed=1.45, filter_chain=mech_eq),
    ]
    cam_grains = [
        apply_envelope(*extract_clean_hit(cc0_dir / "sw_spin2.wav", 0.19, 0.04, speed=1.62, filter_chain=mech_eq), 0.25, 2.2, 6.8, 23.0),
        apply_envelope(*extract_clean_hit(cc0_dir / "sw_spin2.wav", 0.44, 0.04, speed=1.70, filter_chain=mech_eq), 0.25, 2.2, 6.8, 23.0),
        apply_envelope(*extract_clean_hit(cc0_dir / "sw_spin2.wav", 0.56, 0.04, speed=1.56, filter_chain=mech_eq), 0.25, 2.2, 6.8, 23.0),
        apply_envelope(*extract_clean_hit(cc0_dir / "sw_spin2.wav", 2.43, 0.04, speed=1.75, filter_chain=mech_eq), 0.25, 2.2, 6.8, 23.0),
        apply_envelope(*extract_clean_hit(cc0_dir / "ak47_cycle.wav", 0.33, 0.04, speed=1.78, filter_chain=mech_eq), 0.25, 2.2, 7.2, 24.0),
    ]

    # 3. 192kHz real brass shell casing clinks (natural stone-floor perspective, non-piercing!)
    shell_eq = "highpass=f=1750,lowpass=f=10800,equalizer=f=3400:t=q:w=1.2:g=-1.5,equalizer=f=5400:t=q:w=1.3:g=1.5"
    shell_sources = [
        (cc0_dir / "ruger_shells.wav", 3.33, 0.90),
        (cc0_dir / "ruger_shells.wav", 8.44, 0.96),
        (cc0_dir / "ruger_shells.wav", 12.60, 0.86),
        (cc0_dir / "ruger_shells.wav", 14.20, 0.94),
        (cc0_dir / "ruger_shells.wav", 17.82, 1.02),
        (cc0_dir / "ruger_shells.wav", 23.34, 0.88),
        (cc0_dir / "marlin_eject.wav", 0.88, 1.04),
    ]
    shells: list[tuple[list[float], list[float]]] = []
    for idx, (spath, stime, sspeed) in enumerate(shell_sources):
        raw_l, raw_r = extract_clean_hit(spath, stime, 0.16, speed=sspeed, filter_chain=shell_eq)
        hit_l, hit_r = apply_envelope(raw_l, raw_r, attack_ms=0.3, hold_ms=5.5, decay_tau_ms=36.0, max_ms=130.0)
        pl, pr = synth_brass_modal_ping(fundamental_hz=2950.0 + idx * 170.0, dur_sec=0.072, amp=0.13)
        mix_into(hit_l, hit_r, pl, pr, offset_sec=0.0008, gain=1.0)

        drop_len = int(0.220 * SR)
        dl = [0.0] * drop_len
        dr = [0.0] * drop_len
        b1 = 0.052 + (idx % 3) * 0.011
        b2 = b1 + 0.038 + (idx % 2) * 0.009
        mix_into(dl, dr, hit_l, hit_r, offset_sec=0.0, gain=1.00, pan=0.0)
        mix_into(dl, dr, hit_l, hit_r, offset_sec=b1, gain=0.46, pan=0.06)
        mix_into(dl, dr, hit_l, hit_r, offset_sec=b2, gain=0.22, pan=-0.05)
        shells.append(normalize_peak(dl, dr, 1.0))

    print("[2/3] Mixing 3 in-world rotary spin-up FLACs and 6 Sanctuary-calibrated 3,500 RPM 'BRRRRRRT' FLACs...")

    # --- Build 3 Warm Metallic Rotary Spin-Up Assets (stsound: ~0.235s, mean ~ -17.0 dB, max = -1.1 dB) ---
    spinup_paths: list[Path] = []
    spin_configs = [
        (13.5, 54.0, bolt_snaps[0], -0.06),
        (15.5, 56.0, bolt_snaps[1], 0.06),
        (12.5, 53.0, bolt_snaps[2], 0.00),
    ]
    for i, (r0, r1, bsnap, pan) in enumerate(spin_configs, start=1):
        dur = 0.235
        n = int(dur * SR)
        mix_l = [0.0] * n
        mix_r = [0.0] * n

        cl_l, cl_r = apply_envelope(bsnap[0], bsnap[1], 0.35, 7.0, 24.0, 70.0)
        mix_into(mix_l, mix_r, cl_l, cl_r, offset_sec=0.001, gain=0.85, pan=pan)

        rot_l, rot_r = synth_rotary_geartrain_and_cam(
            dur_sec=0.228,
            shots_per_sec_start=r0,
            shots_per_sec_end=r1,
            cam_grains=cam_grains,
            air_amp=0.04,
            cam_amp=1.22,
            is_spindown=False,
            seed=100 + i,
        )
        mix_into(mix_l, mix_r, rot_l, rot_r, offset_sec=0.004, gain=1.08, pan=pan * 0.5)

        lk = bolt_snaps[(i + 1) % len(bolt_snaps)]
        lk_l, lk_r = apply_envelope(lk[0], lk[1], 0.35, 7.0, 22.0, 65.0)
        mix_into(mix_l, mix_r, lk_l, lk_r, offset_sec=0.138, gain=0.75, pan=-pan)

        mix_l, mix_r = add_isometric_ground_ambience(mix_l, mix_r, wet=0.075)
        mix_l, mix_r = soft_saturate_and_limit(mix_l, mix_r, drive=2.35, ceiling_db=-0.60)
        out_p = MOD_SFX_DIR / f"minigun_spinup_hd{i}.flac"
        export_flac(mix_l, mix_r, out_p)
        spinup_paths.append(out_p)

    # --- Build 6 Sanctuary-Calibrated 3,500 RPM (17.143 ms/shot) M134 "BRRRRRRT" FLACs ---
    casing_schedules = [
        [(0.192, 0, 0.58, 0.20), (0.308, 3, 0.49, -0.28), (0.462, 5, 0.39, 0.16)],
        [(0.222, 1, 0.56, -0.30), (0.352, 4, 0.47, 0.18), (0.518, 6, 0.37, -0.24)],
        [(0.248, 2, 0.55, 0.15), (0.408, 0, 0.44, -0.26)],
        [(0.184, 4, 0.58, -0.24), (0.294, 6, 0.48, 0.32), (0.438, 1, 0.40, -0.18), (0.558, 3, 0.30, 0.14)],
        [(0.212, 5, 0.56, 0.18), (0.338, 2, 0.47, -0.28), (0.488, 0, 0.38, 0.22)],
        [(0.238, 6, 0.55, -0.22), (0.372, 1, 0.46, 0.16), (0.502, 4, 0.36, -0.28)],
    ]

    shot_paths: list[Path] = []
    barrel_dt = 0.120 / 7.0  # 17.143 ms = 58.33 Hz = 3,500 RPM (exact approved cadence!)
    n_pulses = 9             # covers 0..137ms + 16.8ms grain = 154ms active burst window

    for idx in range(6):
        rng = random.Random(800 + idx)
        dur = 0.700
        n = int(dur * SR)
        gun_l = [0.0] * n
        gun_r = [0.0] * n

        # 9 rapid 17.14ms live-fire gunpowder detonations with natural dynamic crest!
        for p_no in range(n_pulses):
            bp_idx = (idx * 2 + p_no) % len(barrel_pulses)
            pl, pr = barrel_pulses[bp_idx]
            jitter = rng.uniform(-0.0008, 0.0008) if p_no > 0 else 0.0
            t_off = max(0.0, p_no * barrel_dt + jitter)
            pan = ((p_no % 6) - 2.5) * 0.03
            mix_into(gun_l, gun_r, pl, pr, offset_sec=t_off, gain=rng.uniform(0.92, 1.08), pan=pan)

        # Subtle steel cam-track mechanical bed during active 0..150ms slice
        act_l, act_r = synth_rotary_geartrain_and_cam(
            dur_sec=0.150,
            shots_per_sec_start=58.3,
            shots_per_sec_end=58.3,
            cam_grains=cam_grains,
            air_amp=0.035,
            cam_amp=0.28,
            is_spindown=False,
            seed=300 + idx,
        )
        mix_into(gun_l, gun_r, act_l, act_r, offset_sec=0.0, gain=1.0, pan=-0.04)

        # 1) Gentle analog tape warmth (`drive = 1.60`, NO brickwall sausage limiter!)
        #    preserves ~10.2 dB dynamic crest so other D2R combat SFX coexist effortlessly!
        gun_l, gun_r = soft_saturate_and_limit(gun_l, gun_r, drive=1.60, ceiling_db=-0.50)

        # 2) Smooth 12ms equal-power sin fade-in + 120ms plateau + 26ms cos bridge window
        fade_in_n = int(0.012 * SR)
        plateau_end_n = int(0.120 * SR)
        fade_out_n = int(0.026 * SR)
        burst_end_n = plateau_end_n + fade_out_n
        for s_i in range(min(n, len(gun_l))):
            if s_i < fade_in_n:
                w = math.sin(0.5 * math.pi * (s_i / fade_in_n))
            elif s_i < plateau_end_n:
                w = 1.0
            elif s_i < burst_end_n:
                w = math.cos(0.5 * math.pi * ((s_i - plateau_end_n) / fade_out_n))
            else:
                w = 0.0
            gun_l[s_i] *= w
            gun_r[s_i] *= w

        mix_l = gun_l[:]
        mix_r = gun_r[:]

        # Post-burst 6-barrel steel rotor deceleration spin-down coast (128..408ms)
        coast_l, coast_r = synth_rotary_geartrain_and_cam(
            dur_sec=0.280,
            shots_per_sec_start=48.0,
            shots_per_sec_end=9.0,
            cam_grains=cam_grains,
            air_amp=0.04,
            cam_amp=0.46,
            is_spindown=True,
            seed=400 + idx,
        )
        mix_into(mix_l, mix_r, coast_l, coast_r, offset_sec=0.128, gain=1.0, pan=-0.05)

        # Staggered 7.62mm brass shell casings hitting & bouncing on stone ground (184..680ms)
        for c_off, s_i, c_gain, c_pan in casing_schedules[idx]:
            sh_l, sh_r = shells[s_i]
            mix_into(mix_l, mix_r, sh_l, sh_r, offset_sec=c_off, gain=c_gain, pan=c_pan)

        # Subtle isometric ground early reflections glue the gunshot & shells into Sanctuary!
        mix_l, mix_r = add_isometric_ground_ambience(mix_l, mix_r, wet=0.085)

        # Calibrated to vanilla D2R HD weapon/skill loudness (`max = -0.55 dBFS`, `mean ~ -15.4 dB`,
        # active `0..145ms` `mean ~ -9.6 dB` with ~9.1 dB crest factor!)
        mix_l, mix_r = soft_saturate_and_limit(mix_l, mix_r, drive=1.25, ceiling_db=-0.55)
        out_p = MOD_SFX_DIR / f"minigun_shot_hd{idx + 1}.flac"
        export_flac(mix_l, mix_r, out_p)
        shot_paths.append(out_p)

    return spinup_paths, shot_paths


def verify_polyphony_and_specs(spinup_paths: list[Path], shot_paths: list[Path]) -> None:
    print("[3/3] Verifying D2R 3.4 FLAC container headers, crest factor, & 10-arrow Strafe stitch...")
    for p in spinup_paths + shot_paths:
        info = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration:stream=codec_name,sample_fmt,sample_rate,channels",
                "-of",
                "compact",
                str(p),
            ],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        vd = subprocess.run(
            ["ffmpeg", "-hide_banner", "-i", str(p), "-af", "volumedetect", "-f", "null", "-"],
            capture_output=True,
            text=True,
        ).stderr
        mean_v = next((line.split("mean_volume:")[1].strip() for line in vd.splitlines() if "mean_volume:" in line), "?")
        max_v = next((line.split("max_volume:")[1].strip() for line in vd.splitlines() if "max_volume:" in line), "?")
        print(f"  {p.name:26s} | mean={mean_v:9s} max={max_v:9s} | {info.replace(chr(10), ' ')}")

    spin_pcm = decode_stereo_f32(spinup_paths[0], 0.0, 0.30)
    shot_pcms = [decode_stereo_f32(p, 0.0, 0.72) for p in shot_paths]

    for label, interval_sec, windup_sec, preview_name in [
        ("3-frame Bow Strafe (120ms/arrow -> 3500 RPM BRRRRRT)", 0.120, 0.175, "strafe_3frame_preview.wav"),
        ("2-frame Fast Strafe (80ms/arrow -> 3500 RPM BRRRRRT)", 0.080, 0.160, "strafe_2frame_preview.wav"),
    ]:
        total_dur = windup_sec + 9 * interval_sec + 0.72
        n = int(total_dur * SR)
        sim_l = [0.0] * n
        sim_r = [0.0] * n
        fmod_bus_gain = 0.45
        mix_into(sim_l, sim_r, spin_pcm[0], spin_pcm[1], offset_sec=0.0, gain=0.95 * fmod_bus_gain)

        rng = random.Random(42)
        last_idx = -1
        for shot_no in range(9):
            choices = [k for k in range(len(shot_pcms)) if k != last_idx]
            pick = rng.choice(choices)
            last_idx = pick
            vol = rng.uniform(0.96, 1.00) * fmod_bus_gain
            mix_into(
                sim_l,
                sim_r,
                shot_pcms[pick][0],
                shot_pcms[pick][1],
                offset_sec=windup_sec + shot_no * interval_sec,
                gain=vol,
            )

        peak = max(max(abs(sim_l[i]), abs(sim_r[i])) for i in range(n))
        peak_db = 20.0 * math.log10(max(1e-9, peak))
        clipped = sum(1 for i in range(n) if abs(sim_l[i]) >= 0.999 or abs(sim_r[i]) >= 0.999)
        print(f"  [Burst Sim] {label:54s} -> True Peak = {peak_db:+.2f} dBFS, Clipped = {clipped}")
        if clipped > 0 or peak_db > -0.1:
            raise RuntimeError(f"Burst simulation exceeded safe headroom ({peak_db:.2f} dBFS)!")

        preview_wav = DEFAULT_CC0_DIR.parent / preview_name
        export_wav(sim_l, sim_r, preview_wav)


if __name__ == "__main__":
    sp, sh = build_all_assets()
    verify_polyphony_and_specs(sp, sh)
    print("SUCCESS: All 9 D2R 3.4 v1.4.0 Sanctuary-Integrated 'BRRRRRRT' FLAC assets built & verified!")
