from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import subprocess


class TimelineError(RuntimeError):
    """Raised when timeline building fails."""


@dataclass
class Timeline:
    duration: float


def probe_duration(audio_path: Path) -> float:
    command = [
        "ffprobe",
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


def build_timeline(audio_path: Path) -> Timeline:
    duration = probe_duration(audio_path)
    return Timeline(duration=duration)
