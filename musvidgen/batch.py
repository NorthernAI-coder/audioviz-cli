from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from subprocess import list2cmdline

from musvidgen.app_config import AppConfig, load_app_config
from musvidgen.config import (
    ConfigError,
    MasteringConfig,
    OutputConfig,
    ProjectConfig,
    load_config,
    load_mastering_config,
)
from musvidgen.ffmpeg_builder import build_command
from musvidgen.mastering import (
    analyze_loudnorm_stats,
    build_loudnorm_analysis_command,
    build_mastering_command,
    describe_mastering,
    is_wav,
    mastered_mp3_path,
    mastered_wav_path,
    validate_mastered_audio,
    format_validation_table,
)
from musvidgen.runner import RunnerError, run_command
from musvidgen.timeline import TimelineError, build_timeline


def render_project_config(
    config: ProjectConfig,
    app_config: AppConfig | None = None,
    print_command: bool = False,
    label: str | None = None,
) -> None:
    app_config = app_config or load_app_config()
    if config.audio is None:
        raise ConfigError("audio must be set before rendering")
    audio_path = config.audio
    mastering = config.mastering
    render_label = label or str(config.output.path)
    print(f"Rendering {render_label}")
    print(f"Original audio source: {audio_path}")
    if mastering and mastering.enabled:
        print(f"Mastering config: {describe_mastering(mastering)}")
        if is_wav(audio_path):
            mastered_mp3 = mastered_mp3_path(audio_path)
            mastered_wav = mastered_wav_path(audio_path)
            print(
                "Step 1/2: Mastering WAV audio -> "
                f"{mastered_wav} (also writing {mastered_mp3})"
            )
            loudnorm_stats = analyze_loudnorm_stats(
                mastering,
                audio_path,
                ffmpeg_binary=app_config.ffmpeg,
            )
            if loudnorm_stats:
                print(
                    "Loudnorm pass 1/2 stats: "
                    f"I={loudnorm_stats['measured_I']:.2f} LUFS, "
                    f"TP={loudnorm_stats['measured_TP']:.2f} dBTP, "
                    f"LRA={loudnorm_stats['measured_LRA']:.2f} LU"
                )
            else:
                print("Loudnorm pass 1/2 stats unavailable; using single-pass normalization.")
            if print_command:
                analysis_command = build_loudnorm_analysis_command(
                    mastering,
                    audio_path,
                    ffmpeg_binary=app_config.ffmpeg,
                )
                print(f"FFmpeg loudnorm analysis command: {list2cmdline(analysis_command)}")
            mastering_command = build_mastering_command(
                mastering,
                audio_path,
                mastered_mp3,
                mastered_wav,
                app_config.ffmpeg,
                loudnorm_stats=loudnorm_stats,
            )
            if print_command:
                print(f"FFmpeg mastering command: {list2cmdline(mastering_command)}")
            run_command(mastering_command)
            # Optional validation after mastering
            try:
                if mastering.validate:
                    print("Validating mastered audio...")
                    validation = validate_mastered_audio(
                        mastering, mastered_wav, ffmpeg_binary=app_config.ffmpeg
                    )
                    print(format_validation_table(mastering, validation))
            except Exception as exc:  # keep mastering/render flow robust
                print(f"Validation failed: {exc}")
            audio_path = mastered_wav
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

    print(f"Audio source for video: {audio_path}")
    timeline = build_timeline(audio_path, app_config.ffprobe)
    print(
        f"Step {render_step}/{total_steps}: Rendering video "
        f"(duration: {timeline.duration:.2f}s)"
    )
    command = build_command(config, app_config.ffmpeg, audio_path=audio_path)
    if print_command:
        print(f"FFmpeg render command: {list2cmdline(command.args)}")
    run_command(command.args)


def render_config(
    config_path: Path,
    app_config: AppConfig | None = None,
    print_command: bool = False,
    validate: bool = False,
) -> None:
    app_config = app_config or load_app_config()
    config = load_config(
        config_path,
        cover_images_dir=app_config.cover_images_dir,
        ttf_fonts_dir=app_config.ttf_fonts_dir,
        project_root_dir=app_config.project_root_dir,
    )
    if validate and config.mastering is not None:
        config.mastering.validate = True
    render_project_config(
        config,
        app_config,
        print_command=print_command,
        label=str(config_path),
    )


def master_audio(
    audio_path: Path,
    mastering: MasteringConfig | None = None,
    app_config: AppConfig | None = None,
    print_command: bool = False,
    show_config: bool = True,
) -> tuple[Path, Path, dict | None]:
    app_config = app_config or load_app_config()
    audio_path = _resolve_audio_path(audio_path, app_config.project_root_dir)
    mastering = mastering or MasteringConfig()
    if not is_wav(audio_path):
        raise ConfigError("Mastering requires WAV input.")
    mastered_mp3 = mastered_mp3_path(audio_path)
    mastered_wav = mastered_wav_path(audio_path)
    print(f"Mastering {audio_path}")
    if show_config:
        print(f"Mastering config: {describe_mastering(mastering)}")
    print(f"Writing {mastered_wav} (also writing {mastered_mp3})")
    loudnorm_stats = analyze_loudnorm_stats(
        mastering,
        audio_path,
        ffmpeg_binary=app_config.ffmpeg,
    )
    if loudnorm_stats:
        print(
            "Loudnorm pass 1/2 stats: "
            f"I={loudnorm_stats['measured_I']:.2f} LUFS, "
            f"TP={loudnorm_stats['measured_TP']:.2f} dBTP, "
            f"LRA={loudnorm_stats['measured_LRA']:.2f} LU"
        )
    else:
        print("Loudnorm pass 1/2 stats unavailable; using single-pass normalization.")
    mastering_command = build_mastering_command(
        mastering,
        audio_path,
        mastered_mp3,
        mastered_wav,
        app_config.ffmpeg,
        loudnorm_stats=loudnorm_stats,
    )
    if print_command:
        analysis_command = build_loudnorm_analysis_command(
            mastering,
            audio_path,
            ffmpeg_binary=app_config.ffmpeg,
        )
        print(f"FFmpeg loudnorm analysis command: {list2cmdline(analysis_command)}")
        print(f"FFmpeg mastering command: {list2cmdline(mastering_command)}")
    run_command(mastering_command)
    validation = None
    try:
        if mastering.validate:
            print("Validating mastered audio...")
            validation = validate_mastered_audio(
                mastering, mastered_wav, ffmpeg_binary=app_config.ffmpeg
            )
            print(format_validation_table(mastering, validation))
    except Exception as exc:
        print(f"Validation failed: {exc}")
    return mastered_mp3, mastered_wav, validation


def _resolve_batch_directory(
    directory: Path,
    project_root_dir: Path | None,
) -> Path:
    if directory.exists() or directory.is_absolute() or not project_root_dir:
        return directory
    candidate = project_root_dir / directory
    if candidate.exists():
        return candidate
    return directory


def _resolve_audio_path(
    audio_path: Path,
    project_root_dir: Path | None,
) -> Path:
    if audio_path.exists() or audio_path.is_absolute() or not project_root_dir:
        return audio_path
    candidate = project_root_dir / audio_path
    if candidate.exists():
        return candidate
    return audio_path


def batch_render(
    directory: Path,
    app_config: AppConfig | None = None,
    print_command: bool = False,
    template_config: Path | None = None,
    validate: bool = False,
) -> None:
    app_config = app_config or load_app_config()
    directory = _resolve_batch_directory(directory, app_config.project_root_dir)
    if template_config:
        _batch_render_with_template(
            directory,
            template_config,
            app_config,
            print_command=print_command,
            validate=validate,
        )
        return
    for config_path in sorted(Path(directory).glob("*.json")):
        try:
            render_config(config_path, app_config, print_command=print_command, validate=validate)
        except (ConfigError, RunnerError, TimelineError) as exc:
            print(f"Failed to render {config_path}: {exc}")


def batch_master(
    directory: Path,
    app_config: AppConfig | None = None,
    print_command: bool = False,
    mastering_config: Path | None = None,
    validate: bool = False,
) -> None:
    app_config = app_config or load_app_config()
    directory = _resolve_batch_directory(directory, app_config.project_root_dir)
    mastering = MasteringConfig()
    if mastering_config:
        mastering = load_mastering_config(
            mastering_config,
            project_root_dir=app_config.project_root_dir,
        )
    if validate:
        mastering.validate = True
    print(f"Mastering batch in {directory}")
    print(f"Mastering config: {describe_mastering(mastering)}")
    wav_files = [
        path
        for path in sorted(Path(directory).glob("*"))
        if path.is_file()
        and path.suffix.lower() == ".wav"
        and not path.stem.endswith("_mastered")
    ]
    if not wav_files:
        print(f"No WAV files found in {directory}")
        return
    for audio_path in wav_files:
        try:
            master_audio(
                audio_path,
                mastering,
                app_config,
                print_command=print_command,
                show_config=False,
            )
        except (ConfigError, RunnerError) as exc:
            print(f"Failed to master {audio_path}: {exc}")


def _batch_render_with_template(
    directory: Path,
    template_config: Path,
    app_config: AppConfig,
    print_command: bool = False,
    validate: bool = False,
) -> None:
    config = load_config(
        template_config,
        cover_images_dir=app_config.cover_images_dir,
        ttf_fonts_dir=app_config.ttf_fonts_dir,
        project_root_dir=app_config.project_root_dir,
        allow_missing_audio=True,
    )
    print(f"Using batch template: {template_config}")
    wav_files = [
        path
        for path in sorted(Path(directory).glob("*"))
        if path.is_file()
        and path.suffix.lower() == ".wav"
        and not path.stem.endswith("_mastered")
    ]
    if not wav_files:
        print(f"No WAV files found in {directory}")
        return
    for audio_path in wav_files:
        derived_config = _derive_config(config, audio_path)
        if validate and derived_config.mastering is not None:
            derived_config.mastering.validate = True
        try:
            render_project_config(
                derived_config,
                app_config,
                print_command=print_command,
                label=str(audio_path),
            )
        except (ConfigError, RunnerError, TimelineError) as exc:
            print(f"Failed to render {audio_path}: {exc}")


def _derive_config(template: ProjectConfig, audio_path: Path) -> ProjectConfig:
    output = _derive_output(template.output, audio_path)
    derived = replace(template, audio=audio_path, output=output)
    return _apply_filename_template(derived, audio_path.stem)


def _apply_filename_template(config: ProjectConfig, filename: str) -> ProjectConfig:
    overlay_text = config.overlay_text
    if overlay_text and "{filename}" in overlay_text.text:
        overlay_text = replace(
            overlay_text,
            text=overlay_text.text.replace("{filename}", filename),
        )
        return replace(config, overlay_text=overlay_text)
    return config


def _derive_output(
    template_output: OutputConfig | None,
    audio_path: Path,
) -> OutputConfig:
    if template_output is None:
        return OutputConfig(path=audio_path.with_suffix(".mp4"))
    suffix = template_output.path.suffix or ".mp4"
    output_path = template_output.path.parent / f"{audio_path.stem}{suffix}"
    return replace(template_output, path=output_path)
