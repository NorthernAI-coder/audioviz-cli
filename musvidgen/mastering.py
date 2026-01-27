from __future__ import annotations

import math
from pathlib import Path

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


def build_mastering_filter(mastering: MasteringConfig) -> str:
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
    parts.append(
        "loudnorm="
        f"I={_format_float(mastering.loudnorm_integrated)}:"
        f"TP={_format_float(mastering.loudnorm_true_peak)}:"
        f"LRA={_format_float(mastering.loudnorm_lra)}"
    )
    return ",".join(parts)


def build_mastering_command(
    mastering: MasteringConfig,
    input_path: Path,
    mp3_output_path: Path,
    wav_output_path: Path,
    ffmpeg_binary: str = "ffmpeg",
) -> list[str]:
    wav_codec = _resolve_wav_codec(mastering)
    command = [
        ffmpeg_binary,
        "-y",
        "-i",
        str(input_path),
        "-af",
        build_mastering_filter(mastering),
        "-c:a",
        mastering.codec,
        "-b:a",
        mastering.bitrate,
    ]
    if mastering.sample_rate:
        command += ["-ar", str(mastering.sample_rate)]
    command.append(str(mp3_output_path))
    command += [
        "-c:a",
        wav_codec,
    ]
    if mastering.sample_rate:
        command += ["-ar", str(mastering.sample_rate)]
    command.append(str(wav_output_path))
    return command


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
