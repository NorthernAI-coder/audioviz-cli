from __future__ import annotations

from pathlib import Path
from subprocess import list2cmdline

from musvidgen.app_config import AppConfig, load_app_config
from musvidgen.config import ConfigError, load_config
from musvidgen.ffmpeg_builder import build_command
from musvidgen.mastering import (
    build_mastering_command,
    describe_mastering,
    is_wav,
    mastered_output_path,
)
from musvidgen.runner import RunnerError, run_command
from musvidgen.timeline import TimelineError, build_timeline


def render_config(
    config_path: Path,
    app_config: AppConfig | None = None,
    print_command: bool = False,
) -> None:
    app_config = app_config or load_app_config()
    config = load_config(config_path)
    audio_path = config.audio
    mastering = config.mastering
    print(f"Rendering {config_path}")
    print(f"Audio source: {audio_path}")
    if mastering and mastering.enabled:
        print(f"Mastering config: {describe_mastering(mastering)}")
        if is_wav(audio_path):
            mastered_path = mastered_output_path(audio_path)
            print(f"Step 1/2: Mastering WAV audio -> {mastered_path}")
            mastering_command = build_mastering_command(
                mastering,
                audio_path,
                mastered_path,
                app_config.ffmpeg,
            )
            if print_command:
                print(f"FFmpeg mastering command: {list2cmdline(mastering_command)}")
            run_command(mastering_command)
            audio_path = mastered_path
            render_step = 2
            total_steps = 2
        else:
            print("Mastering enabled but audio is not WAV; skipping mastering.")
            render_step = 1
            total_steps = 1
    else:
        if mastering is None:
            print("Mastering disabled (no mastering config).")
        else:
            print("Mastering disabled by config.")
        render_step = 1
        total_steps = 1

    timeline = build_timeline(audio_path, app_config.ffprobe)
    print(
        f"Step {render_step}/{total_steps}: Rendering video "
        f"(duration: {timeline.duration:.2f}s)"
    )
    command = build_command(config, app_config.ffmpeg, audio_path=audio_path)
    if print_command:
        print(f"FFmpeg render command: {list2cmdline(command.args)}")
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
