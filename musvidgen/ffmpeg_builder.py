from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from musvidgen.config import OverlayTextConfig, ProjectConfig, SpectrumConfig


@dataclass
class FFmpegCommand:
    args: list[str]


def build_command(config: ProjectConfig, ffmpeg_binary: str = "ffmpeg") -> FFmpegCommand:
    output = config.output
    if output is None:
        raise ValueError("Output settings are required")

    filter_complex = _build_filter_complex(config)

    args = [
        ffmpeg_binary,
        "-y",
        "-loop",
        "1",
        "-i",
        str(config.background_image),
        "-i",
        str(config.audio),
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
        filters.append(f"[bg][spec]overlay={spectrum.position}[base]")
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


def _build_spectrum_filter(spectrum: SpectrumConfig) -> str:
    if spectrum.mode == "waves":
        return (
            "[1:a]showwaves="
            f"s={spectrum.size}:mode=line:rate=30"
            "[spec]"
        )

    return (
        "[1:a]showspectrum="
        f"s={spectrum.size}:mode=combined:color={spectrum.color}:slide={spectrum.slide}"
        "[spec]"
    )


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
        options.append(f"fontfile='{overlay.font}'")
    return f"{input_label}drawtext={':'.join(options)}[text]"
