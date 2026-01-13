from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable


class ConfigError(ValueError):
    """Raised when configuration validation fails."""


@dataclass
class SpectrumConfig:
    enabled: bool = True
    mode: str = "spectrum"
    size: str = "1280x200"
    color: str = "intensity"
    slide: str = "scroll"
    waves_mode: str = "line"
    waves_rate: int = 30
    waves_samples: int | None = None
    waves_color: str | None = None
    waves_transparent: bool = True
    waves_width: int | None = None
    waves_height: int | None = None
    waves_thickness: int = 1
    waves_centered: bool = False
    waves_draw: str | None = None
    waves_scale: str | None = None
    waves_legacy: bool = False
    position: str = "0:520"


@dataclass
class OverlayTextEffects:
    shadow_color: str | None = None
    shadow_x: int | None = None
    shadow_y: int | None = None
    border_color: str | None = None
    border_width: int | None = None
    box: bool | None = None
    box_color: str | None = None
    box_border: int | None = None


@dataclass
class OverlayTextConfig:
    text: str
    font: Path | None = None
    fontsize: int = 48
    color: str = "white"
    position: str = "(w-text_w)/2:(h-text_h)-40"
    effects: OverlayTextEffects | None = None


@dataclass
class OutputConfig:
    path: Path
    codec: str = "libx264"
    fps: int = 30
    bitrate: str = "4000k"
    audio_codec: str = "aac"


@dataclass
class MasteringConfig:
    enabled: bool = True
    highpass: float = 40.0
    lowpass: float = 18000.0
    compressor_threshold: str = "-18dB"
    compressor_ratio: float = 3.0
    compressor_attack: float = 20.0
    compressor_release: float = 250.0
    limiter_limit: float = 0.95
    loudnorm_integrated: float = -14.0
    loudnorm_true_peak: float = -1.0
    loudnorm_lra: float = 11.0
    codec: str = "libmp3lame"
    bitrate: str = "320k"
    wav_codec: str | None = None
    wav_bit_depth: int = 24


@dataclass
class ProjectConfig:
    background_image: Path
    audio: Path | None
    lyrics: Path | None = None
    overlay_text: OverlayTextConfig | None = None
    spectrum: SpectrumConfig = field(default_factory=SpectrumConfig)
    output: OutputConfig | None = None
    mastering: MasteringConfig | None = None


def _resolve_path(
    config_dir: Path,
    value: str | None,
    search_dirs: Iterable[Path | None] | None = None,
) -> Path | None:
    if value is None:
        return None
    path = Path(value)
    if path.is_absolute():
        return path
    bases = [config_dir]
    if search_dirs:
        for directory in search_dirs:
            if directory:
                bases.append(directory)
    for base in bases:
        candidate = base / path
        if candidate.exists():
            return candidate
    return bases[0] / path


def _require_field(data: dict[str, Any], field: str) -> Any:
    if field not in data:
        raise ConfigError(f"Missing required field: {field}")
    return data[field]


def _parse_float(value: Any, default: float) -> float:
    if value is None:
        return default
    return float(value)


def _parse_int(value: Any, default: int) -> int:
    if value is None:
        return default
    return int(value)


def _parse_optional_int(value: Any) -> int | None:
    if value is None:
        return None
    return int(value)


def _parse_optional_bool(data: dict[str, Any], key: str) -> bool | None:
    if key not in data:
        return None
    return bool(data.get(key))


def load_config(
    config_path: Path,
    cover_images_dir: Path | None = None,
    ttf_fonts_dir: Path | None = None,
    project_root_dir: Path | None = None,
    allow_missing_audio: bool = False,
) -> ProjectConfig:
    config_path = _resolve_config_path(config_path, project_root_dir)
    config_dir = config_path.parent

    with config_path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)

    background_image = _resolve_path(
        config_dir,
        _require_field(data, "background_image"),
        search_dirs=(cover_images_dir,),
    )
    audio_value = data.get("audio")
    if audio_value is None and not allow_missing_audio:
        raise ConfigError("Missing required field: audio")
    audio = _resolve_path(config_dir, audio_value) if audio_value is not None else None
    lyrics = _resolve_path(config_dir, data.get("lyrics"))

    overlay = None
    overlay_data = data.get("overlay_text")
    if isinstance(overlay_data, dict):
        text_value = overlay_data.get("text")
        if isinstance(text_value, str) and text_value.strip():
            font_value = overlay_data.get("font")
            font_path = None
            if isinstance(font_value, str) and font_value.strip():
                font_path = _resolve_path(
                    config_dir,
                    font_value,
                    search_dirs=(ttf_fonts_dir,),
                )
            effects = None
            effects_data = overlay_data.get("effects")
            if isinstance(effects_data, dict):
                effects = OverlayTextEffects(
                    shadow_color=effects_data.get("shadow_color"),
                    shadow_x=_parse_optional_int(effects_data.get("shadow_x")),
                    shadow_y=_parse_optional_int(effects_data.get("shadow_y")),
                    border_color=effects_data.get("border_color"),
                    border_width=_parse_optional_int(effects_data.get("border_width")),
                    box=_parse_optional_bool(effects_data, "box"),
                    box_color=effects_data.get("box_color"),
                    box_border=_parse_optional_int(effects_data.get("box_border")),
                )
            overlay = OverlayTextConfig(
                text=text_value,
                font=font_path,
                fontsize=int(overlay_data.get("fontsize", 48)),
                color=overlay_data.get("color", "white"),
                position=overlay_data.get("position", "(w-text_w)/2:(h-text_h)-40"),
                effects=effects,
            )

    spectrum_data = data.get("spectrum", {})
    waves_samples = spectrum_data.get("waves_samples")
    if waves_samples is not None:
        waves_samples = int(waves_samples)
    waves_width = spectrum_data.get("waves_width")
    if waves_width is not None:
        waves_width = int(waves_width)
    waves_height = spectrum_data.get("waves_height")
    if waves_height is not None:
        waves_height = int(waves_height)
    waves_thickness = int(spectrum_data.get("waves_thickness", 1))
    if waves_thickness < 1:
        waves_thickness = 1
    spectrum = SpectrumConfig(
        enabled=bool(spectrum_data.get("enabled", True)),
        mode=spectrum_data.get("mode", "spectrum"),
        size=spectrum_data.get("size", "1280x200"),
        color=spectrum_data.get("color", "intensity"),
        slide=spectrum_data.get("slide", "scroll"),
        waves_mode=spectrum_data.get("waves_mode", "line"),
        waves_rate=int(spectrum_data.get("waves_rate", 30)),
        waves_samples=waves_samples,
        waves_color=spectrum_data.get("waves_color"),
        waves_transparent=bool(spectrum_data.get("waves_transparent", True)),
        waves_width=waves_width,
        waves_height=waves_height,
        waves_thickness=waves_thickness,
        waves_centered=bool(spectrum_data.get("waves_centered", False)),
        waves_draw=spectrum_data.get("waves_draw"),
        waves_scale=spectrum_data.get("waves_scale"),
        waves_legacy=bool(spectrum_data.get("waves_legacy", False)),
        position=spectrum_data.get("position", "0:520"),
    )

    output_data = data.get("output")
    output = None
    if output_data:
        output_path = _resolve_path(config_dir, _require_field(output_data, "path"))
        output = OutputConfig(
            path=output_path,
            codec=output_data.get("codec", "libx264"),
            fps=int(output_data.get("fps", 30)),
            bitrate=output_data.get("bitrate", "4000k"),
            audio_codec=output_data.get("audio_codec", "aac"),
        )

    if background_image is None or (audio is None and not allow_missing_audio):
        raise ConfigError("background_image and audio must be set")

    if output is None:
        default_path = config_dir / f"{config_path.stem}.mp4"
        output = OutputConfig(path=default_path)

    mastering_data = data.get("mastering")
    mastering = None
    if mastering_data is not None:
        compressor_data = mastering_data.get("compressor", {})
        limiter_data = mastering_data.get("limiter", {})
        loudnorm_data = mastering_data.get("loudnorm", {})
        wav_data = mastering_data.get("wav", {})
        wav_codec = wav_data.get("codec") or None
        wav_bit_depth = _parse_int(wav_data.get("bit_depth"), 24)
        if wav_bit_depth not in (16, 24, 32):
            raise ConfigError("mastering.wav.bit_depth must be 16, 24, or 32")
        mastering = MasteringConfig(
            enabled=bool(mastering_data.get("enabled", True)),
            highpass=_parse_float(mastering_data.get("highpass"), 40.0),
            lowpass=_parse_float(mastering_data.get("lowpass"), 18000.0),
            compressor_threshold=str(compressor_data.get("threshold", "-18dB")),
            compressor_ratio=_parse_float(compressor_data.get("ratio"), 3.0),
            compressor_attack=_parse_float(compressor_data.get("attack"), 20.0),
            compressor_release=_parse_float(compressor_data.get("release"), 250.0),
            limiter_limit=_parse_float(limiter_data.get("limit"), 0.95),
            loudnorm_integrated=_parse_float(loudnorm_data.get("I"), -14.0),
            loudnorm_true_peak=_parse_float(loudnorm_data.get("TP"), -1.0),
            loudnorm_lra=_parse_float(loudnorm_data.get("LRA"), 11.0),
            codec=mastering_data.get("codec", "libmp3lame"),
            bitrate=mastering_data.get("bitrate", "320k"),
            wav_codec=wav_codec,
            wav_bit_depth=wav_bit_depth,
        )

    _validate_paths(background_image, audio, lyrics, allow_missing_audio=allow_missing_audio)

    return ProjectConfig(
        background_image=background_image,
        audio=audio,
        lyrics=lyrics,
        overlay_text=overlay,
        spectrum=spectrum,
        output=output,
        mastering=mastering,
    )


def _resolve_config_path(
    raw_path: Path | str,
    project_root_dir: Path | None = None,
) -> Path:
    """Resolve the config path, falling back to project root/bundled configs if needed."""
    path = Path(raw_path)
    if path.exists():
        return path

    if not path.is_absolute():
        if project_root_dir:
            candidate = project_root_dir / path
            if candidate.exists():
                return candidate
        bundled = Path(__file__).parent / path
        if bundled.exists():
            return bundled

    raise ConfigError(f"Config file not found: {path}")


def _validate_paths(
    background: Path,
    audio: Path | None,
    lyrics: Path | None,
    allow_missing_audio: bool = False,
) -> None:
    if not background.exists():
        raise ConfigError(f"background_image does not exist: {background}")
    if audio is None:
        if not allow_missing_audio:
            raise ConfigError("audio must be set")
    elif not audio.exists():
        raise ConfigError(f"audio does not exist: {audio}")
    if lyrics and not lyrics.exists():
        raise ConfigError(f"lyrics does not exist: {lyrics}")
