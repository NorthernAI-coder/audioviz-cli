from __future__ import annotations

import subprocess
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path


class TimelineError(RuntimeError):
    """Raised when timeline building fails."""


@dataclass
class Timeline:
    duration: float


def probe_duration(audio_path: Path, ffprobe_binary: str = "ffprobe") -> float:
    command = [
        ffprobe_binary,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    try:
        result = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as exc:
        raise TimelineError("ffprobe not found on PATH") from exc
    except subprocess.CalledProcessError as exc:
        raise TimelineError(f"ffprobe failed: {exc.stderr.strip()}") from exc

    try:
        return float(result.stdout.strip())
    except ValueError as exc:
        raise TimelineError("Could not parse duration from ffprobe output") from exc


def build_timeline(audio_path: Path, ffprobe_binary: str = "ffprobe") -> Timeline:
    duration = probe_duration(audio_path, ffprobe_binary)
    return Timeline(duration=duration)
