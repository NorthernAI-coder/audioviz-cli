from __future__ import annotations

from pathlib import Path
from subprocess import list2cmdline

from musvidgen.app_config import AppConfig, load_app_config
from musvidgen.config import ConfigError, load_config
from musvidgen.ffmpeg_builder import build_command
from musvidgen.runner import RunnerError, run_command
from musvidgen.timeline import TimelineError, build_timeline


def render_config(
    config_path: Path,
    app_config: AppConfig | None = None,
    print_command: bool = False,
) -> None:
    app_config = app_config or load_app_config()
    config = load_config(config_path)
    timeline = build_timeline(config.audio, app_config.ffprobe)
    print(f"Rendering {config_path} (duration: {timeline.duration:.2f}s)")
    command = build_command(config, app_config.ffmpeg)
    if print_command:
        print(f"FFmpeg command: {list2cmdline(command.args)}")
    run_command(command.args)


def batch_render(
    directory: Path,
    app_config: AppConfig | None = None,
    print_command: bool = False,
) -> None:
    app_config = app_config or load_app_config()
    for config_path in sorted(Path(directory).glob("*.json")):
        try:
            render_config(config_path, app_config, print_command=print_command)
        except (ConfigError, RunnerError, TimelineError) as exc:
            print(f"Failed to render {config_path}: {exc}")
