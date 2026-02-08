from __future__ import annotations

import json
import math
import subprocess
import re
from pathlib import Path
from typing import Dict, Any

from musvidgen.config import MasteringConfig


def _format_float(value: float) -> str:
    return format(value, "g")


def _format_db(value: float) -> str:
    return f"{_format_float(value)}dB"


def _db_to_linear(value_db: float) -> float:
    return math.pow(10.0, value_db / 20.0)


def _build_compand_points(
    threshold_db: float,
    noise_floor_db: float,
    ratio: float,
) -> str:
    output_at_zero = threshold_db + (0.0 - threshold_db) / ratio
    return (
        f"{_format_float(noise_floor_db)}/{_format_float(noise_floor_db)}|"
        f"{_format_float(threshold_db)}/{_format_float(threshold_db)}|"
        f"0/{_format_float(output_at_zero)}"
    )


def _build_expander_points(
    threshold_db: float,
    noise_floor_db: float,
    ratio: float,
) -> str:
    output_at_noise_floor = threshold_db + (noise_floor_db - threshold_db) * ratio
    return (
        f"{_format_float(noise_floor_db)}/{_format_float(output_at_noise_floor)}|"
        f"{_format_float(threshold_db)}/{_format_float(threshold_db)}|"
        "0/0"
    )


def _build_loudnorm_filter(
    mastering: MasteringConfig,
    loudnorm_stats: Dict[str, float] | None = None,
    loudnorm_print_format: str | None = None,
) -> str:
    options = [
        f"I={_format_float(mastering.loudnorm_integrated)}",
        f"TP={_format_float(mastering.loudnorm_true_peak)}",
        f"LRA={_format_float(mastering.loudnorm_lra)}",
    ]
    if loudnorm_stats is not None:
        options.extend(
            [
                f"measured_I={_format_float(loudnorm_stats['measured_I'])}",
                f"measured_TP={_format_float(loudnorm_stats['measured_TP'])}",
                f"measured_LRA={_format_float(loudnorm_stats['measured_LRA'])}",
                f"measured_thresh={_format_float(loudnorm_stats['measured_thresh'])}",
                f"offset={_format_float(loudnorm_stats['offset'])}",
                "linear=true",
            ]
        )
    if loudnorm_print_format:
        options.append(f"print_format={loudnorm_print_format}")
    return "loudnorm=" + ":".join(options)


def build_mastering_filter(
    mastering: MasteringConfig,
    loudnorm_stats: Dict[str, float] | None = None,
    include_loudnorm: bool = True,
    loudnorm_print_format: str | None = None,
) -> str:
    parts: list[str] = []
    if mastering.sample_rate:
        parts.append(f"aresample={mastering.sample_rate}")
    if mastering.highpass:
        highpass = f"highpass=f={_format_float(mastering.highpass)}"
        if mastering.highpass_poles:
            highpass += f":p={mastering.highpass_poles}"
        parts.append(highpass)
    if mastering.lowpass:
        parts.append(f"lowpass=f={_format_float(mastering.lowpass)}")

    if mastering.compressor_mode == "compand":
        attack = mastering.compressor_attack_ms / 1000.0
        release = mastering.compressor_release_ms / 1000.0
        points = _build_compand_points(
            mastering.compressor_threshold_db,
            mastering.compressor_noise_floor_db,
            mastering.compressor_ratio,
        )
        parts.append(
            "compand="
            f"attacks={_format_float(attack)}:"
            f"decays={_format_float(release)}:"
            f"points={points}:"
            "soft-knee=0.01:gain=0"
        )
    else:
        threshold_linear = _db_to_linear(mastering.compressor_threshold_db)
        parts.append(
            "acompressor="
            f"threshold={_format_float(threshold_linear)}:"
            f"ratio={_format_float(mastering.compressor_ratio)}:"
            f"attack={_format_float(mastering.compressor_attack_ms)}:"
            f"release={_format_float(mastering.compressor_release_ms)}:"
            "makeup=1"
        )

    if mastering.expander_enabled:
        expand_attack = mastering.expander_attack_ms / 1000.0
        expand_release = mastering.expander_release_ms / 1000.0
        expand_points = _build_expander_points(
            mastering.expander_threshold_db,
            mastering.expander_noise_floor_db,
            mastering.expander_ratio,
        )
        parts.append(
            "compand="
            f"attacks={_format_float(expand_attack)}:"
            f"decays={_format_float(expand_release)}:"
            f"points={expand_points}:"
            "soft-knee=0.01:gain=0"
        )

    if mastering.eq_enabled and mastering.eq_curve:
        entries = ";".join(
            f"entry({_format_float(freq)},{_format_float(gain)})"
            for freq, gain in mastering.eq_curve
        )
        parts.append(f"firequalizer=gain_entry='{entries}'")

    limiter_limit = _db_to_linear(mastering.limiter_limit_db)
    parts.append(
        "alimiter="
        f"limit={_format_float(limiter_limit)}:"
        f"attack={_format_float(mastering.limiter_attack_ms)}:"
        f"release={_format_float(mastering.limiter_release_ms)}:"
        f"level={'true' if mastering.limiter_auto_level else 'false'}"
    )
    if include_loudnorm:
        parts.append(
            _build_loudnorm_filter(
                mastering,
                loudnorm_stats=loudnorm_stats,
                loudnorm_print_format=loudnorm_print_format,
            )
        )
    return ",".join(parts)


def build_mastering_command(
    mastering: MasteringConfig,
    input_path: Path,
    mp3_output_path: Path,
    wav_output_path: Path,
    ffmpeg_binary: str = "ffmpeg",
    loudnorm_stats: Dict[str, float] | None = None,
) -> list[str]:
    wav_codec = _resolve_wav_codec(mastering)
    mastering_filter = build_mastering_filter(mastering, loudnorm_stats=loudnorm_stats)
    command = [
        ffmpeg_binary,
        "-y",
        "-i",
        str(input_path),
        "-filter:a",
        mastering_filter,
        "-c:a",
        mastering.codec,
        "-b:a",
        mastering.bitrate,
    ]
    if mastering.sample_rate:
        command += ["-ar", str(mastering.sample_rate)]
    command.append(str(mp3_output_path))
    command += [
        "-filter:a",
        mastering_filter,
        "-c:a",
        wav_codec,
    ]
    if mastering.sample_rate:
        command += ["-ar", str(mastering.sample_rate)]
    command.append(str(wav_output_path))
    return command


def build_loudnorm_analysis_command(
    mastering: MasteringConfig,
    input_path: Path,
    ffmpeg_binary: str = "ffmpeg",
) -> list[str]:
    pre_loudnorm_filter = build_mastering_filter(mastering, include_loudnorm=False)
    analyze_filter = ",".join(
        [
            pre_loudnorm_filter,
            _build_loudnorm_filter(mastering, loudnorm_print_format="json"),
        ]
    )
    return [
        ffmpeg_binary,
        "-hide_banner",
        "-nostats",
        "-i",
        str(input_path),
        "-af",
        analyze_filter,
        "-f",
        "null",
        "-",
    ]


def mastered_mp3_path(audio_path: Path) -> Path:
    return audio_path.with_name(f"{audio_path.stem}_mastered.mp3")


def mastered_wav_path(audio_path: Path) -> Path:
    return audio_path.with_name(f"{audio_path.stem}_mastered.wav")


def is_wav(audio_path: Path) -> bool:
    return audio_path.suffix.lower() == ".wav"


def _resolve_wav_codec(mastering: MasteringConfig) -> str:
    if mastering.wav_codec:
        return mastering.wav_codec
    mapping = {
        16: "pcm_s16le",
        24: "pcm_s24le",
        32: "pcm_s32le",
    }
    codec = mapping.get(mastering.wav_bit_depth)
    if not codec:
        raise ValueError(f"Unsupported WAV bit depth: {mastering.wav_bit_depth}")
    return codec


def describe_mastering(mastering: MasteringConfig) -> str:
    wav_codec = _resolve_wav_codec(mastering)
    parts = []
    if mastering.sample_rate:
        parts.append(f"sample_rate={mastering.sample_rate}Hz")
    if mastering.highpass:
        parts.append(f"highpass={_format_float(mastering.highpass)}Hz")
    if mastering.lowpass:
        parts.append(f"lowpass={_format_float(mastering.lowpass)}Hz")
    parts.append(
        "compressor("
        f"mode={mastering.compressor_mode}, "
        f"threshold={_format_db(mastering.compressor_threshold_db)}, "
        f"noise_floor={_format_db(mastering.compressor_noise_floor_db)}, "
        f"ratio={_format_float(mastering.compressor_ratio)}, "
        f"attack={_format_float(mastering.compressor_attack_ms)}ms, "
        f"release={_format_float(mastering.compressor_release_ms)}ms)"
    )
    if mastering.expander_enabled:
        parts.append(
            "expander("
            f"threshold={_format_db(mastering.expander_threshold_db)}, "
            f"noise_floor={_format_db(mastering.expander_noise_floor_db)}, "
            f"ratio={_format_float(mastering.expander_ratio)}, "
            f"attack={_format_float(mastering.expander_attack_ms)}ms, "
            f"release={_format_float(mastering.expander_release_ms)}ms)"
        )
    else:
        parts.append("expander=disabled")
    if mastering.eq_enabled:
        parts.append(f"eq=enabled({mastering.eq_filter})")
    else:
        parts.append("eq=disabled")
    parts.append(
        "limiter("
        f"limit={_format_db(mastering.limiter_limit_db)}, "
        f"attack={_format_float(mastering.limiter_attack_ms)}ms, "
        f"release={_format_float(mastering.limiter_release_ms)}ms, "
        f"auto_level={'on' if mastering.limiter_auto_level else 'off'})"
    )
    parts.append(
        "loudnorm("
        f"I={_format_float(mastering.loudnorm_integrated)}, "
        f"TP={_format_float(mastering.loudnorm_true_peak)}, "
        f"LRA={_format_float(mastering.loudnorm_lra)})"
    )
    parts.append(
        f"codec={mastering.codec}, bitrate={mastering.bitrate}, "
        f"wav_codec={wav_codec}, wav_bit_depth={mastering.wav_bit_depth}"
    )
    return ", ".join(parts)


def _try_parse_float(value: Any) -> float | None:
    if isinstance(value, (int, float)):
        parsed = float(value)
    elif isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return None
        try:
            parsed = float(stripped)
        except ValueError:
            return None
    else:
        return None
    if not math.isfinite(parsed):
        return None
    return parsed


def _extract_loudnorm_payload_json(output: str) -> dict[str, float] | None:
    # FFmpeg prints loudnorm JSON on stderr; pick the last JSON object with metrics.
    matches = list(re.finditer(r"\{[\s\S]*?\}", output))
    for match in reversed(matches):
        try:
            payload = json.loads(match.group(0))
        except json.JSONDecodeError:
            continue
        if not isinstance(payload, dict):
            continue
        measured_i = _try_parse_float(payload.get("input_i"))
        measured_tp = _try_parse_float(payload.get("input_tp"))
        measured_lra = _try_parse_float(payload.get("input_lra"))
        measured_thresh = _try_parse_float(payload.get("input_thresh"))
        offset = _try_parse_float(payload.get("target_offset"))
        if (
            measured_i is not None
            and measured_tp is not None
            and measured_lra is not None
            and measured_thresh is not None
            and offset is not None
        ):
            return {
                "measured_I": measured_i,
                "measured_TP": measured_tp,
                "measured_LRA": measured_lra,
                "measured_thresh": measured_thresh,
                "offset": offset,
            }
    return None


def analyze_loudnorm_stats(
    mastering: MasteringConfig,
    input_path: Path,
    ffmpeg_binary: str = "ffmpeg",
) -> Dict[str, float] | None:
    cmd = build_loudnorm_analysis_command(mastering, input_path, ffmpeg_binary=ffmpeg_binary)
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        return None
    output = (proc.stdout or "") + "\n" + (proc.stderr or "")
    return _extract_loudnorm_payload_json(output)


def _extract_metrics_from_loudnorm_json(output: str) -> tuple[float | None, float | None, float | None]:
    payload = _extract_loudnorm_payload_json(output)
    if payload:
        return payload["measured_I"], payload["measured_TP"], payload["measured_LRA"]
    return None, None, None


def _extract_metrics_from_text(output: str) -> tuple[float | None, float | None, float | None]:
    integrated = None
    true_peak = None
    lra = None

    flags = re.IGNORECASE
    patterns = {
        "integrated": [
            r"Integrated loudness[:\s]*(-?\d+(?:\.\d+)?)\s*LUFS",
            r"Integrated loudness[\s\S]*?\bI[:\s]*(-?\d+(?:\.\d+)?)\s*LUFS",
            r"\bI[:\s]*(-?\d+(?:\.\d+)?)\s*LUFS",
            r"\bI[:\s]*(-?\d+(?:\.\d+)?)\s*LU",
        ],
        "true_peak": [
            r"True peak[:\s]*(-?\d+(?:\.\d+)?)\s*dBTP",
            r"True peak[\s\S]*?\bPeak[:\s]*(-?\d+(?:\.\d+)?)\s*dBFS",
            r"\bTP[:\s]*(-?\d+(?:\.\d+)?)\s*dBTP",
            r"\bTP[:\s]*(-?\d+(?:\.\d+)?)\s*dB",
            r"\bPeak[:\s]*(-?\d+(?:\.\d+)?)\s*dBFS",
        ],
        "lra": [
            r"Loudness range[:\s]*(-?\d+(?:\.\d+)?)\s*LU",
            r"Loudness range[\s\S]*?\bLRA[:\s]*(-?\d+(?:\.\d+)?)\s*LU",
            r"\bLRA[:\s]*(-?\d+(?:\.\d+)?)\s*LU",
        ],
    }

    for pat in patterns["integrated"]:
        m = re.search(pat, output, flags)
        if m:
            try:
                integrated = float(m.group(1))
                break
            except ValueError:
                pass

    for pat in patterns["true_peak"]:
        m = re.search(pat, output, flags)
        if m:
            try:
                true_peak = float(m.group(1))
                break
            except ValueError:
                pass

    for pat in patterns["lra"]:
        m = re.search(pat, output, flags)
        if m:
            try:
                lra = float(m.group(1))
                break
            except ValueError:
                pass

    return integrated, true_peak, lra


def validate_mastered_audio(
    mastering: MasteringConfig,
    audio_path: Path,
    ffmpeg_binary: str = "ffmpeg",
    integrated_tolerance_db: float = 0.5,
    true_peak_tolerance_db: float = 0.1,
    lra_tolerance: float = 1.0,
) -> Dict[str, Any]:
    """Validate loudness of a mastered audio file.

    Runs ffmpeg analysis and extracts Integrated Loudness (LUFS),
    True Peak (dBTP/dBFS), and Loudness Range (LU).

    Returns a dict with measured values and boolean flags plus overall `ok`.
    """
    loudnorm_filter = _build_loudnorm_filter(mastering, loudnorm_print_format="json")
    cmd = [
        ffmpeg_binary,
        "-hide_banner",
        "-nostats",
        "-i",
        str(audio_path),
        "-af",
        loudnorm_filter,
        "-f",
        "null",
        "-",
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    output = (proc.stdout or "") + "\n" + (proc.stderr or "")

    integrated, true_peak, lra = _extract_metrics_from_loudnorm_json(output)
    parse_source = "loudnorm_json"
    fallback_proc = None
    if integrated is None or true_peak is None or lra is None:
        fallback_cmd = [
            ffmpeg_binary,
            "-hide_banner",
            "-nostats",
            "-i",
            str(audio_path),
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ]
        fallback_proc = subprocess.run(
            fallback_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        fallback_output = (fallback_proc.stdout or "") + "\n" + (fallback_proc.stderr or "")
        fallback_integrated, fallback_true_peak, fallback_lra = _extract_metrics_from_text(fallback_output)
        if integrated is None:
            integrated = fallback_integrated
        if true_peak is None:
            true_peak = fallback_true_peak
        if lra is None:
            lra = fallback_lra
        parse_source = "fallback_text"
        output += "\n" + fallback_output

    result: Dict[str, Any] = {
        "measured_integrated_lufs": integrated,
        "measured_true_peak_dbtp": true_peak,
        "measured_lra_lu": lra,
        "integrated_ok": False,
        "true_peak_ok": False,
        "lra_ok": False,
        "ok": False,
        "ffmpeg_returncode": proc.returncode,
        "ffmpeg_fallback_returncode": fallback_proc.returncode if fallback_proc else None,
        "parse_source": parse_source,
    }

    if integrated is not None:
        result["integrated_ok"] = abs(integrated - mastering.loudnorm_integrated) <= integrated_tolerance_db
    if true_peak is not None:
        # true peak must be <= target (more negative or equal) within tolerance
        result["true_peak_ok"] = true_peak <= (mastering.loudnorm_true_peak + true_peak_tolerance_db)
    if lra is not None:
        result["lra_ok"] = abs(lra - mastering.loudnorm_lra) <= lra_tolerance

    result["ok"] = result["integrated_ok"] and result["true_peak_ok"] and result["lra_ok"]
    return result


def format_validation_table(mastering: MasteringConfig, validation: Dict[str, Any]) -> str:
    """Return a small table summarizing validation results as string."""
    rows = []
    def row(name: str, target: str, measured: Any, ok: bool) -> None:
        rows.append((name, target, _format_float(measured) if measured is not None else "n/a", "OK" if ok else "FAIL"))

    rows.append(("Metric", "Target", "Measured", "Status"))
    rows.append(("------", "------", "--------", "------"))

    integrated = validation.get("measured_integrated_lufs")
    true_peak = validation.get("measured_true_peak_dbtp")
    lra = validation.get("measured_lra_lu")

    integrated_ok = validation.get("integrated_ok", False)
    true_peak_ok = validation.get("true_peak_ok", False)
    lra_ok = validation.get("lra_ok", False)

    row("Integrated LUFS", f"{_format_float(mastering.loudnorm_integrated)} LUFS", integrated, integrated_ok)
    row("True Peak (dBTP)", f"{_format_float(mastering.loudnorm_true_peak)} dBTP", true_peak, true_peak_ok)
    row("Loudness Range (LU)", f"{_format_float(mastering.loudnorm_lra)} LU", lra, lra_ok)

    col_widths = [max(len(str(r[i])) for r in rows) for i in range(4)]
    lines = []
    for r in rows:
        lines.append(" | ".join(str(r[i]).ljust(col_widths[i]) for i in range(4)))
    return "\n".join(lines)
