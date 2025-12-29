from __future__ import annotations

from pathlib import Path

from musvidgen.config import ConfigError, load_config
from musvidgen.ffmpeg_builder import build_command
from musvidgen.runner import RunnerError, run_command
from musvidgen.timeline import TimelineError, build_timeline


def render_config(config_path: Path) -> None:
    config = load_config(config_path)
    timeline = build_timeline(config.audio)
    print(f"Rendering {config_path} (duration: {timeline.duration:.2f}s)")
    command = build_command(config)
    run_command(command.args)


def batch_render(directory: Path) -> None:
    for config_path in sorted(Path(directory).glob("*.json")):
        try:
            render_config(config_path)
        except (ConfigError, RunnerError, TimelineError) as exc:
            print(f"Failed to render {config_path}: {exc}")
