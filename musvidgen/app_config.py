from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from musvidgen.config import ConfigError


@dataclass
class AppConfig:
    ffmpeg: str = "ffmpeg"
    ffprobe: str = "ffprobe"
    cover_images_dir: Path | None = None
    ttf_fonts_dir: Path | None = None
    project_root_dir: Path | None = None


def load_app_config(path: Path | None = None) -> AppConfig:
    config_path = _resolve_config_path(path)
    if config_path is None:
        if path is None:
            return AppConfig()
        raise ConfigError(f"Global config file not found: {path}")

    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Invalid global config file {config_path}: {exc}") from exc

    ffmpeg = _resolve_executable(config_path.parent, data.get("ffmpeg"))
    ffprobe = _resolve_executable(config_path.parent, data.get("ffprobe"))
    cover_images_dir = _resolve_path(config_path.parent, data.get("cover_images_dir"))
    ttf_fonts_dir = _resolve_path(config_path.parent, data.get("ttf_fonts_dir"))
    project_root_dir = _resolve_path(config_path.parent, data.get("project_root_dir"))

    config = AppConfig()
    if ffmpeg:
        config.ffmpeg = ffmpeg
    if ffprobe:
        config.ffprobe = ffprobe
    if cover_images_dir:
        config.cover_images_dir = cover_images_dir
    if ttf_fonts_dir:
        config.ttf_fonts_dir = ttf_fonts_dir
    if project_root_dir:
        config.project_root_dir = project_root_dir
    return config


def _resolve_executable(config_dir: Path, value: Any) -> str | None:
    candidate = _resolve_path(config_dir, value)
    if candidate is None:
        return None
    return str(candidate)


def _resolve_path(config_dir: Path, value: Any) -> Path | None:
    if not value:
        return None
    candidate = Path(value)
    if candidate.is_absolute():
        return candidate
    return config_dir / candidate


def _default_config_path() -> Path:
    return Path.home() / ".musvidgen" / "config.json"


def _resolve_config_path(path: Path | str | None) -> Path | None:
    """Find the app config file.

    Search order:
    1) Explicit path (relative to cwd if not absolute)
    2) Same relative path inside the package directory (for bundled configs)
    3) Default user config (~/.musvidgen/config.json) when no path is given
    """
    if path is None:
        default_path = _default_config_path()
        return default_path if default_path.exists() else None

    raw_path = Path(path)
    candidates = [raw_path]
    if not raw_path.is_absolute():
        candidates.append(Path(__file__).parent / raw_path)

    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None
