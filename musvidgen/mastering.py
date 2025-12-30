from __future__ import annotations

from pathlib import Path

from musvidgen.config import MasteringConfig


def _format_float(value: float) -> str:
    return format(value, "g")


def _format_threshold(value: str) -> str:
    text = value.strip()
    if text.lower().endswith("db"):
        return text
    return f"{text}dB"


def build_mastering_filter(mastering: MasteringConfig) -> str:
    threshold = _format_threshold(mastering.compressor_threshold)
    parts = [
        f"highpass=f={_format_float(mastering.highpass)}",
        f"lowpass=f={_format_float(mastering.lowpass)}",
        (
            "acompressor="
            f"threshold={threshold}:"
            f"ratio={_format_float(mastering.compressor_ratio)}:"
            f"attack={_format_float(mastering.compressor_attack)}:"
            f"release={_format_float(mastering.compressor_release)}"
        ),
        f"alimiter=limit={_format_float(mastering.limiter_limit)}",
        (
            "loudnorm="
            f"I={_format_float(mastering.loudnorm_integrated)}:"
            f"TP={_format_float(mastering.loudnorm_true_peak)}:"
            f"LRA={_format_float(mastering.loudnorm_lra)}"
        ),
    ]
    return ",".join(parts)


def build_mastering_command(
    mastering: MasteringConfig,
    input_path: Path,
    output_path: Path,
    ffmpeg_binary: str = "ffmpeg",
) -> list[str]:
    return [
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
        str(output_path),
    ]


def mastered_output_path(audio_path: Path) -> Path:
    return audio_path.with_name(f"{audio_path.stem}_mastered.mp3")


def is_wav(audio_path: Path) -> bool:
    return audio_path.suffix.lower() == ".wav"


def describe_mastering(mastering: MasteringConfig) -> str:
    return (
        "highpass={highpass}Hz, lowpass={lowpass}Hz, "
        "compressor(threshold={threshold}, ratio={ratio}, attack={attack}, release={release}), "
        "limiter(limit={limit}), "
        "loudnorm(I={integrated}, TP={true_peak}, LRA={lra}), "
        "codec={codec}, bitrate={bitrate}"
    ).format(
        highpass=_format_float(mastering.highpass),
        lowpass=_format_float(mastering.lowpass),
        threshold=_format_threshold(mastering.compressor_threshold),
        ratio=_format_float(mastering.compressor_ratio),
        attack=_format_float(mastering.compressor_attack),
        release=_format_float(mastering.compressor_release),
        limit=_format_float(mastering.limiter_limit),
        integrated=_format_float(mastering.loudnorm_integrated),
        true_peak=_format_float(mastering.loudnorm_true_peak),
        lra=_format_float(mastering.loudnorm_lra),
        codec=mastering.codec,
        bitrate=mastering.bitrate,
    )
