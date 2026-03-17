from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from musvidgen.config import OverlayTextConfig, ProjectConfig, SpectrumConfig


@dataclass
class FFmpegCommand:
    args: list[str]


def build_command(
    config: ProjectConfig,
    ffmpeg_binary: str = "ffmpeg",
    audio_path: Path | None = None,
) -> FFmpegCommand:
    output = config.output
    if output is None:
        raise ValueError("Output settings are required")

    resolved_audio = audio_path or config.audio
    filter_complex = _build_filter_complex(config)

    args = [
        ffmpeg_binary,
        "-y",
        "-loop",
        "1",
        "-i",
        str(config.background_image),
        "-i",
        str(resolved_audio),
        "-filter_complex",
        filter_complex,
        "-map",
        "[video]",
        "-map",
        "1:a",
        "-shortest",
        "-c:v",
        output.codec,
        "-r",
        str(output.fps),
        "-b:v",
        output.bitrate,
        "-c:a",
        output.audio_codec,
        str(output.path),
    ]

    return FFmpegCommand(args=args)


def _build_filter_complex(config: ProjectConfig) -> str:
    spectrum = config.spectrum
    overlay_text = config.overlay_text

    filters: list[str] = []
    filters.append("[0:v]scale=1280:720,setsar=1[bg]")

    if spectrum.enabled:
        filters.append(_build_spectrum_filter(spectrum))
        overlay_position = spectrum.position
        if spectrum.mode == "waves":
            overlay_position = "(W-w)/2:(H-h)"
        filters.append(f"[bg][spec]overlay={overlay_position}[base]")
    else:
        filters.append("[bg]null[base]")

    video_label = "[base]"

    if config.lyrics:
        lyrics_path = _escape_path(config.lyrics)
        filters.append(f"{video_label}subtitles='{lyrics_path}'[lyrics]")
        video_label = "[lyrics]"

    if overlay_text:
        filters.append(_build_drawtext_filter(video_label, overlay_text))
        video_label = "[text]"

    filters.append(f"{video_label}format=yuv420p[video]")

    return ";".join(filters)


def _escape_path(path: Path) -> str:
    return str(path.as_posix()).replace("\\", "\\\\").replace(":", "\\:")


def _resolve_wave_size(spectrum: SpectrumConfig) -> str:
    if spectrum.waves_width is not None and spectrum.waves_height is not None:
        return f"{spectrum.waves_width}x{spectrum.waves_height}"
    return spectrum.size


def _build_spectrum_filter(spectrum: SpectrumConfig) -> str:
    spectrum_transparency = "format=rgba,colorkey=0x000000:0.01:0.0"
    waves_size = _resolve_wave_size(spectrum)
    if spectrum.mode == "waves":
        if spectrum.waves_legacy:
            base = (
                "[1:a]showwaves="
                f"s={waves_size}:mode=line:rate={spectrum.waves_rate}"
            )
            return _finalize_waves(base, spectrum)
        parts = [
            f"s={waves_size}",
            f"mode={spectrum.waves_mode}",
            f"rate={spectrum.waves_rate}",
        ]
        if spectrum.waves_samples is not None:
            parts.append(f"n={spectrum.waves_samples}")
        if spectrum.waves_color:
            parts.append(f"colors={spectrum.waves_color}")
        draw = spectrum.waves_draw or "full"
        scale = spectrum.waves_scale or "sqrt"
        parts.append(f"draw={draw}")
        parts.append(f"scale={scale}")
        base = "[1:a]showwaves=" + ":".join(parts)
        return _finalize_waves(base, spectrum)

    return (
        "[1:a]showspectrum="
        f"s={spectrum.size}:mode=combined:color={spectrum.color}:slide={spectrum.slide}"
        f",{spectrum_transparency}[spec]"
    )


def _finalize_waves(base: str, spectrum: SpectrumConfig) -> str:
    post_filters: list[str] = ["format=rgba", "colorchannelmixer=aa=1"]
    if spectrum.waves_thickness > 1:
        radius = spectrum.waves_thickness - 1
        post_filters.append(f"boxblur={radius}:1:{radius}:1:{radius}:1")
    if spectrum.waves_transparent:
        post_filters.append("colorkey=0x000000:0.00001:0.0")
    return f"{base},{','.join(post_filters)}[spec]"


def _build_drawtext_filter(input_label: str, overlay: OverlayTextConfig) -> str:
    x_pos, y_pos = overlay.position.split(":", 1)
    options = [
        f"text='{overlay.text}'",
        f"fontsize={overlay.fontsize}",
        f"fontcolor={overlay.color}",
        f"x={x_pos}",
        f"y={y_pos}",
    ]
    if overlay.font:
        font_path = _escape_path(overlay.font)
        options.append(f"fontfile='{font_path}'")
    effects = overlay.effects
    if effects:
        if effects.shadow_color:
            options.append(f"shadowcolor={effects.shadow_color}")
        if effects.shadow_x is not None:
            options.append(f"shadowx={effects.shadow_x}")
        if effects.shadow_y is not None:
            options.append(f"shadowy={effects.shadow_y}")
        if effects.border_width is not None:
            options.append(f"borderw={effects.border_width}")
            if effects.border_color:
                options.append(f"bordercolor={effects.border_color}")
        if effects.border_color and effects.border_width is None:
            options.append(f"bordercolor={effects.border_color}")
        if effects.box is True:
            box_enabled = True
        elif effects.box is False:
            box_enabled = False
        else:
            box_enabled = (
                effects.box_color is not None or effects.box_border is not None
            )
        if box_enabled:
            options.append("box=1")
            if effects.box_color:
                options.append(f"boxcolor={effects.box_color}")
            if effects.box_border is not None:
                options.append(f"boxborderw={effects.box_border}")
    return f"{input_label}drawtext={':'.join(options)}[text]"
