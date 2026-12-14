#!/usr/bin/env python3
"""Build D2R 3.4-native FLAC audio assets for the Minigun Strafe D2RMM Mod.

All source recordings come from "The Free Firearm Sound Library" by Ben Jaszczak
et al., released into the public domain under CC0 1.0 Universal, combined with
procedural M134 6-barrel rotary drive motor & brass modal resonance DSP.

Target D2R 3.4 HD Audio Specification (verified via ffprobe on vanilla
`data/hd/global/sfx/skill/amazon/multi_hd1..5.flac`):
  - Codec:       FLAC (`s16`, 16-bit PCM lossless)
  - Sample rate: 44,100 Hz
  - Channels:    2 (Stereo)
  - Mean volume: ~ -16.5 to -18.5 dBFS per one-shot
  - Polyphony:   Zero digital clipping across simulated 2-frame (80ms, 750 RPM)
                 and 3-frame (120ms, 500 RPM) 10-shot Strafe bursts.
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
        # True varispeed pitch+time shift via 96kHz staging (preserves ultrasonic metallic transients!)
        af_parts.append("aresample=96000")
        af_parts.append(f"asetrate={int(round(96000.0 * speed))}")
    af_parts.append(f"aresample={SR}")
    if filter_chain:
        af_parts.append(filter_chain)
    af_str = ",".join(af_parts)

    raw_dur = dur_sec * speed + 0.05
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
    pre_ms: float = 1.2,
    threshold_ratio: float = 0.14,
) -> tuple[list[float], list[float]]:
    """Trim leading silence so every transient fires immediately with sub-2ms latency."""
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
    """Shape transient envelope so rapid 80ms (2-frame) shots stay punchy without mud."""
    n = min(len(left), int(max_ms * 0.001 * SR))
    att_n = max(1, int(attack_ms * 0.001 * SR))
    hold_end = att_n + int(hold_ms * 0.001 * SR)
    tau = max(1.0, decay_tau_ms * 0.001 * SR)
    fade_tail = max(1, int(0.012 * SR))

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


def synth_rotary_geartrain_and_cam(
    dur_sec: float,
    rpm_start: float,
    rpm_end: float,
    cam_grains: list[tuple[list[float], list[float]]],
    motor_amp: float = 0.10,
    cam_amp: float = 0.55,
    is_spindown: bool = False,
    seed: int = 1,
) -> tuple[list[float], list[float]]:
    """Build authentic 6-barrel M134 rotary mechanism from real 192kHz steel cam grains
    triggered every 60 degrees (6 barrels/rev) + subtle high-frequency brushed gear whine.
    Zero low-mid sine 'siren'!
    """
    rng = random.Random(seed)
    n = int(dur_sec * SR)
    out_l = [0.0] * n
    out_r = [0.0] * n

    # 1. Subtle high-frequency brushed DC gear-train friction (1.3kHz..2.8kHz, low level)
    ph_gear = rng.random() * math.tau
    ph_tooth = rng.random() * math.tau
    bp_state = 0.0
    prev_white = 0.0
    angle_barrels = 0.0  # 1.0 = one 60-degree barrel step
    next_cam_step = 0.15

    for i in range(n):
        u = i / max(1, n - 1)
        shaped = (1.0 - (1.0 - u) ** 1.45) if not is_spindown else ((1.0 - u) ** 1.35)
        rpm = rpm_start + (rpm_end - rpm_start) * shaped
        barrels_per_sec = (rpm / 60.0) * 6.0  # 6 barrels per revolution

        angle_barrels += barrels_per_sec / SR
        if angle_barrels >= next_cam_step:
            next_cam_step += 1.0
            g_idx = rng.randrange(len(cam_grains))
            gl, gr = cam_grains[g_idx]
            # Envelope scales with rotational energy
            vel_gain = cam_amp * (0.45 + 0.55 * shaped) * rng.uniform(0.86, 1.12)
            if is_spindown:
                vel_gain *= max(0.0, 1.0 - 0.75 * u)
            mix_into(
                out_l,
                out_r,
                gl,
                gr,
                offset_sec=i / SR,
                gain=vel_gain,
                pan=rng.uniform(-0.14, 0.14),
            )

        # Subtle high-frequency gear-mesh & air friction texture (no low-mid sine whistle!)
        gear_hz = 1150.0 + barrels_per_sec * 34.0
        ph_gear += math.tau * gear_hz / SR
        ph_tooth += math.tau * (barrels_per_sec * 12.0) / SR

        white = rng.uniform(-1.0, 1.0)
        hp_noise = white - prev_white
        prev_white = white
        bp_state = 0.72 * bp_state + 0.28 * hp_noise

        gear_tex = (
            0.55 * bp_state * (0.6 + 0.4 * math.sin(ph_tooth))
            + 0.28 * math.sin(ph_gear) * bp_state
            + 0.17 * math.sin(ph_gear * 1.5) * 0.35
        )
        if not is_spindown:
            env = (u / 0.08) if u < 0.08 else (max(0.0, (1.0 - u) / 0.22) if u > 0.78 else 1.0)
        else:
            env = (u / 0.05) if u < 0.05 else max(0.0, (1.0 - u) / 0.95) ** 1.5

        val = gear_tex * env * motor_amp
        out_l[i] += val * 0.95
        out_r[i] += val * 1.05

    return out_l, out_r


def synth_brass_modal_ping(
    fundamental_hz: float = 3150.0,
    dur_sec: float = 0.095,
    amp: float = 0.12,
) -> tuple[list[float], list[float]]:
    """Subtle high-Q cylindrical 7.62mm brass casing ring reinforcement."""
    n = int(dur_sec * SR)
    # Inharmonic cylindrical brass shell modes
    modes = [
        (1.000, 1.00, 0.032),
        (1.518, 0.72, 0.024),
        (2.144, 0.50, 0.018),
        (2.890, 0.34, 0.013),
    ]
    out = [0.0] * n
    for ratio, weight, tau in modes:
        freq = fundamental_hz * ratio
        if freq >= SR * 0.46:
            continue
        w = math.tau * freq / SR
        inv_tau = 1.0 / (tau * SR)
        for i in range(n):
            att = min(1.0, i / max(1, int(0.0006 * SR)))
            out[i] += weight * att * math.exp(-i * inv_tau) * math.sin(w * i)
    out_l, out_r = normalize_peak(out, out[:], amp)
    return out_l, out_r


def soft_saturate_and_limit(
    left: list[float],
    right: list[float],
    drive: float = 1.12,
    ceiling_db: float = -2.4,
) -> tuple[list[float], list[float]]:
    """Gentle analog console saturation + true peak ceiling."""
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


def export_flac(left: list[float], right: list[float], out_path: Path) -> None:
    """Write 44.1kHz 16-bit Stereo FLAC matching vanilla D2R 3.4 audio containers."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_wav = out_path.with_suffix(".tmp.wav")
    n = min(len(left), len(right))
    pcm = bytearray(n * 4)
    for i in range(n):
        sl = max(-32767, min(32767, int(round(left[i] * 32767.0))))
        sr = max(-32767, min(32767, int(round(right[i] * 32767.0))))
        struct.pack_into("<hh", pcm, i * 4, sl, sr)

    with wave.open(str(tmp_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm)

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
        start_sec=max(0.0, onset_sec - 0.03),
        dur_sec=dur_sec + 0.06,
        speed=speed,
        filter_chain=filter_chain,
    )
    l, r = align_to_onset(l, r)
    return normalize_peak(l, r, 1.0)


def build_all_assets(cc0_dir: Path = DEFAULT_CC0_DIR) -> tuple[list[Path], list[Path]]:
    print(f"[1/3] Extracting CC0 96kHz/192kHz studio transients from {cc0_dir}...")

    # 1. Heavy low-end cannon thump layers (.30-06, .300 BLK, 7.62x54R)
    low_eq = "highpass=f=48,lowpass=f=340,equalizer=f=95:t=q:w=1.1:g=5"
    thumps = [
        extract_clean_hit(cc0_dir / "m1917_3006.wav", 1.30, 0.16, speed=0.92, filter_chain=low_eq),
        extract_clean_hit(cc0_dir / "savage_300blk.wav", 0.95, 0.16, speed=0.95, filter_chain=low_eq),
        extract_clean_hit(cc0_dir / "mosin_762.wav", 1.03, 0.16, speed=0.90, filter_chain=low_eq),
        extract_clean_hit(cc0_dir / "m1917_3006.wav", 6.73, 0.16, speed=0.96, filter_chain=low_eq),
        extract_clean_hit(cc0_dir / "savage_300blk.wav", 4.96, 0.16, speed=0.91, filter_chain=low_eq),
        extract_clean_hit(cc0_dir / "mosin_762.wav", 9.15, 0.16, speed=0.94, filter_chain=low_eq),
    ]

    # 2. Mid-high firearm bark & muzzle crack layers (6 distinct AK-47 / PPSh / AR-15 shots!)
    bark_eq = "highpass=f=150,lowpass=f=11500,equalizer=f=1150:t=q:w=1.0:g=3.5,equalizer=f=3600:t=q:w=1.4:g=2.0"
    barks = [
        extract_clean_hit(cc0_dir / "ak47_near.wav", 0.61, 0.18, speed=1.06, filter_chain=bark_eq),
        extract_clean_hit(cc0_dir / "ppsh_near.wav", 0.96, 0.18, speed=0.94, filter_chain=bark_eq),
        extract_clean_hit(cc0_dir / "ak47_near.wav", 3.25, 0.18, speed=1.10, filter_chain=bark_eq),
        extract_clean_hit(cc0_dir / "ppsh_near.wav", 4.38, 0.18, speed=0.97, filter_chain=bark_eq),
        extract_clean_hit(cc0_dir / "ak47_near.wav", 6.02, 0.18, speed=1.04, filter_chain=bark_eq),
        extract_clean_hit(cc0_dir / "ar15_556.wav", 0.70, 0.18, speed=0.98, filter_chain=bark_eq),
    ]
    cracks = [
        extract_clean_hit(cc0_dir / "ppsh_near.wav", 8.24, 0.10, speed=1.14, filter_chain="highpass=f=1600"),
        extract_clean_hit(cc0_dir / "ar15_556.wav", 5.64, 0.10, speed=1.08, filter_chain="highpass=f=1600"),
        extract_clean_hit(cc0_dir / "ppsh_near.wav", 11.42, 0.10, speed=1.10, filter_chain="highpass=f=1600"),
        extract_clean_hit(cc0_dir / "ak47_near.wav", 9.15, 0.10, speed=1.15, filter_chain="highpass=f=1600"),
        extract_clean_hit(cc0_dir / "ppsh_near.wav", 15.09, 0.10, speed=1.12, filter_chain="highpass=f=1600"),
        extract_clean_hit(cc0_dir / "ak47_burst.wav", 1.06, 0.10, speed=1.13, filter_chain="highpass=f=1600"),
    ]

    # 3. 192kHz close-mic steel breech & rotary cylinder cam grains
    mech_eq = "highpass=f=650,lowpass=f=13500,equalizer=f=2800:t=q:w=1.2:g=2.5"
    bolt_snaps = [
        extract_clean_hit(cc0_dir / "ak47_cycle.wav", 0.55, 0.09, speed=1.45, filter_chain=mech_eq),
        extract_clean_hit(cc0_dir / "ar15_bolt.wav", 0.38, 0.09, speed=1.40, filter_chain=mech_eq),
        extract_clean_hit(cc0_dir / "ppsh_bolt.wav", 1.54, 0.09, speed=1.35, filter_chain=mech_eq),
        extract_clean_hit(cc0_dir / "ppsh_bolt.wav", 4.76, 0.09, speed=1.48, filter_chain=mech_eq),
    ]
    cam_grains = [
        apply_envelope(*extract_clean_hit(cc0_dir / "sw_spin2.wav", 0.19, 0.045, speed=1.55, filter_chain=mech_eq), 0.3, 3.0, 9.5, 34.0),
        apply_envelope(*extract_clean_hit(cc0_dir / "sw_spin2.wav", 0.44, 0.045, speed=1.62, filter_chain=mech_eq), 0.3, 3.0, 9.5, 34.0),
        apply_envelope(*extract_clean_hit(cc0_dir / "sw_spin2.wav", 0.56, 0.045, speed=1.50, filter_chain=mech_eq), 0.3, 3.0, 9.5, 34.0),
        apply_envelope(*extract_clean_hit(cc0_dir / "sw_spin2.wav", 2.43, 0.045, speed=1.68, filter_chain=mech_eq), 0.3, 3.0, 9.5, 34.0),
        apply_envelope(*extract_clean_hit(cc0_dir / "ak47_cycle.wav", 0.33, 0.045, speed=1.75, filter_chain=mech_eq), 0.3, 3.0, 10.5, 36.0),
    ]

    # 4. 192kHz real brass shell casing clinks with realistic stone-floor double/triple micro-bounce!
    shell_eq = "highpass=f=2100,lowpass=f=15000,equalizer=f=4900:t=q:w=1.4:g=3.5"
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
        hit_l, hit_r = apply_envelope(raw_l, raw_r, attack_ms=0.3, hold_ms=6.0, decay_tau_ms=38.0, max_ms=135.0)
        # Subtle cylindrical brass shimmer (only 16% blend so real 192kHz recording dominates)
        pl, pr = synth_brass_modal_ping(fundamental_hz=3100.0 + idx * 185.0, dur_sec=0.075, amp=0.16)
        mix_into(hit_l, hit_r, pl, pr, offset_sec=0.0008, gain=1.0)

        # Build natural multi-bounce brass drop (initial impact + faster smaller bounces on stone)
        drop_len = int(0.220 * SR)
        dl = [0.0] * drop_len
        dr = [0.0] * drop_len
        b1 = 0.052 + (idx % 3) * 0.011
        b2 = b1 + 0.038 + (idx % 2) * 0.009
        mix_into(dl, dr, hit_l, hit_r, offset_sec=0.0, gain=1.00, pan=0.0)
        mix_into(dl, dr, hit_l, hit_r, offset_sec=b1, gain=0.46, pan=0.06)
        mix_into(dl, dr, hit_l, hit_r, offset_sec=b2, gain=0.21, pan=-0.04)
        shells.append(normalize_peak(dl, dr, 1.0))

    print("[2/3] Mixing 3 rotary spin-up FLACs and 6 rapid-fire shot+casing FLACs...")

    # --- Build 3 Rotary Spin-Up Assets (stsound: ~0.23s pure cold-steel 6-barrel spin-up!) ---
    spinup_paths: list[Path] = []
    spin_configs = [
        (260.0, 1050.0, bolt_snaps[0], -0.08),
        (290.0, 1120.0, bolt_snaps[1], 0.08),
        (240.0, 1080.0, bolt_snaps[2], 0.00),
    ]
    for i, (rpm0, rpm1, bsnap, pan) in enumerate(spin_configs, start=1):
        dur = 0.235
        n = int(dur * SR)
        mix_l = [0.0] * n
        mix_r = [0.0] * n

        # Initial heavy feeder clutch clack at 0ms
        cl_l, cl_r = apply_envelope(bsnap[0], bsnap[1], 0.4, 5.0, 17.0, 58.0)
        mix_into(mix_l, mix_r, cl_l, cl_r, offset_sec=0.001, gain=0.55, pan=pan)

        # Accelerating 6-barrel steel cam-track clicks + subtle DC gear whine
        rot_l, rot_r = synth_rotary_geartrain_and_cam(
            dur_sec=0.225,
            rpm_start=rpm0,
            rpm_end=rpm1,
            cam_grains=cam_grains,
            motor_amp=0.14,
            cam_amp=0.68,
            is_spindown=False,
            seed=100 + i,
        )
        mix_into(mix_l, mix_r, rot_l, rot_r, offset_sec=0.004, gain=1.0, pan=pan * 0.5)

        # Breech bolt lock-in snap right before Shot #1 fires (~138ms)
        lk = bolt_snaps[(i + 1) % len(bolt_snaps)]
        lk_l, lk_r = apply_envelope(lk[0], lk[1], 0.4, 5.0, 18.0, 60.0)
        mix_into(mix_l, mix_r, lk_l, lk_r, offset_sec=0.135, gain=0.45, pan=-pan)

        mix_l, mix_r = soft_saturate_and_limit(mix_l, mix_r, drive=1.22, ceiling_db=-3.4)
        out_p = MOD_SFX_DIR / f"minigun_spinup_hd{i}.flac"
        export_flac(mix_l, mix_r, out_p)
        spinup_paths.append(out_p)

    # --- Build 6 Minigun Shot + Mechanical Rotary Cam + Staggered Brass Casings + Spin-Down Tail (~0.66s) ---
    casing_schedules = [
        [(0.225, 0, 0.42, 0.24), (0.395, 3, 0.28, 0.34)],
        [(0.285, 1, 0.40, 0.36), (0.465, 5, 0.26, 0.18)],
        [(0.335, 2, 0.35, 0.16)],  # slightly sparser variation avoids clutter in 10-shot volleys
        [(0.205, 4, 0.41, 0.28), (0.365, 6, 0.27, 0.38)],
        [(0.260, 5, 0.40, 0.20), (0.435, 0, 0.28, 0.32)],
        [(0.310, 6, 0.39, 0.26), (0.450, 4, 0.26, 0.16)],
    ]

    shot_paths: list[Path] = []
    for idx in range(6):
        dur = 0.680
        n = int(dur * SR)
        gun_l = [0.0] * n
        gun_r = [0.0] * n

        # Layer A: Tight sub/low-mid heavy caliber thump (0..88ms, beefy chest punch!)
        th_l, th_r = apply_envelope(thumps[idx][0], thumps[idx][1], attack_ms=0.4, hold_ms=13.0, decay_tau_ms=25.0, max_ms=92.0)
        mix_into(gun_l, gun_r, th_l, th_r, offset_sec=0.0, gain=0.88, pan=0.0)

        # Layer B: Punchy automatic rifle midrange bark (0..84ms)
        bk_l, bk_r = apply_envelope(barks[idx][0], barks[idx][1], attack_ms=0.3, hold_ms=11.0, decay_tau_ms=23.0, max_ms=88.0)
        mix_into(gun_l, gun_r, bk_l, bk_r, offset_sec=0.0005, gain=0.95, pan=(idx % 3 - 1) * 0.05)

        # Layer C: Crisp muzzle crack & rotary breech snap (0..55ms)
        cr_l, cr_r = apply_envelope(cracks[idx][0], cracks[idx][1], attack_ms=0.2, hold_ms=6.0, decay_tau_ms=15.0, max_ms=58.0)
        mix_into(gun_l, gun_r, cr_l, cr_r, offset_sec=0.001, gain=0.48, pan=0.04)

        # Compress/saturate the gunshot transient bus specifically for thick M134 density
        gun_l, gun_r = soft_saturate_and_limit(gun_l, gun_r, drive=1.85, ceiling_db=-3.6)

        mix_l = gun_l[:]
        mix_r = gun_r[:]

        bs = bolt_snaps[idx % len(bolt_snaps)]
        bs_l, bs_r = apply_envelope(bs[0], bs[1], attack_ms=0.4, hold_ms=6.0, decay_tau_ms=18.0, max_ms=65.0)
        mix_into(mix_l, mix_r, bs_l, bs_r, offset_sec=0.022, gain=0.30, pan=-0.10)

        # Layer D: Authentic steel 6-barrel rotary cam bridge + post-burst mechanical deceleration coast!
        # During rapid shots (every 80-120ms), the deceleration clicks after 120ms are masked by the next shot;
        # when the final arrow of Strafe fires, those clicks emerge cleanly as the barrel spin-down tail!
        coast_l, coast_r = synth_rotary_geartrain_and_cam(
            dur_sec=0.340,
            rpm_start=980.0 + (idx % 3) * 40.0,
            rpm_end=160.0,
            cam_grains=cam_grains,
            motor_amp=0.075,
            cam_amp=0.28,
            is_spindown=True,
            seed=200 + idx,
        )
        mix_into(mix_l, mix_r, coast_l, coast_r, offset_sec=0.032, gain=1.0, pan=-0.06)

        # Layer E: Staggered 7.62mm brass shell casings hitting & bouncing on stone floor (205..670ms)
        for c_off, s_i, c_gain, c_pan in casing_schedules[idx]:
            sh_l, sh_r = shells[s_i]
            mix_into(mix_l, mix_r, sh_l, sh_r, offset_sec=c_off, gain=c_gain, pan=c_pan)

        # Master per-shot peak to -4.2 dBFS so 10-shot 2-frame (80ms) superposition stays < -0.5 dBFS!
        mix_l, mix_r = soft_saturate_and_limit(mix_l, mix_r, drive=1.18, ceiling_db=-4.2)
        out_p = MOD_SFX_DIR / f"minigun_shot_hd{idx + 1}.flac"
        export_flac(mix_l, mix_r, out_p)
        shot_paths.append(out_p)

    return spinup_paths, shot_paths


def verify_polyphony_and_specs(spinup_paths: list[Path], shot_paths: list[Path]) -> None:
    print("[3/3] Verifying D2R 3.4 FLAC container headers & 10-shot rapid Strafe superposition...")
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

    # Simulate worst-case 2-frame (80ms = 750 RPM) and 3-frame (120ms = 500 RPM) 10-shot Strafe bursts!
    spin_pcm = decode_stereo_f32(spinup_paths[0], 0.0, 0.30)
    shot_pcms = [decode_stereo_f32(p, 0.0, 0.70) for p in shot_paths]

    for label, interval_sec, windup_sec in [
        ("2-frame Strafe (80ms / 750 RPM)", 0.080, 0.160),
        ("3-frame Strafe (120ms / 500 RPM)", 0.120, 0.200),
    ]:
        total_dur = windup_sec + 10 * interval_sec + 0.70
        n = int(total_dur * SR)
        sim_l = [0.0] * n
        sim_r = [0.0] * n
        mix_into(sim_l, sim_r, spin_pcm[0], spin_pcm[1], offset_sec=0.0, gain=0.85)

        rng = random.Random(42)
        last_idx = -1
        for shot_no in range(10):
            choices = [k for k in range(len(shot_pcms)) if k != last_idx]
            pick = rng.choice(choices)
            last_idx = pick
            # D2R engine Volume Min..Max scaling (~0.84..0.96)
            vol = rng.uniform(0.84, 0.96)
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
        print(f"  [Burst Sim] {label:34s} -> True Peak = {peak_db:+.2f} dBFS, Clipped Samples = {clipped}")
        if clipped > 0 or peak_db > -0.3:
            raise RuntimeError(f"Burst simulation exceeded safe headroom ({peak_db:.2f} dBFS)!")
        if interval_sec == 0.080:
            preview_wav = DEFAULT_CC0_DIR.parent / "strafe_burst_preview.wav"
            pcm = bytearray(n * 4)
            for i in range(n):
                sl = max(-32767, min(32767, int(round(sim_l[i] * 32767.0))))
                sr = max(-32767, min(32767, int(round(sim_r[i] * 32767.0))))
                struct.pack_into("<hh", pcm, i * 4, sl, sr)
            with wave.open(str(preview_wav), "wb") as wf:
                wf.setnchannels(2)
                wf.setsampwidth(2)
                wf.setframerate(SR)
                wf.writeframes(pcm)


if __name__ == "__main__":
    sp, sh = build_all_assets()
    verify_polyphony_and_specs(sp, sh)
    print("SUCCESS: All 9 D2R 3.4 FLAC assets built & verified zero-clipping!")
