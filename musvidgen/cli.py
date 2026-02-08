from __future__ import annotations

import argparse
from pathlib import Path

from musvidgen.app_config import load_app_config
from musvidgen.batch import batch_master, batch_render, master_audio, render_config
from musvidgen.config import ConfigError, MasteringConfig, load_mastering_config
from musvidgen.make_ass import AssgenError, generate_ass
from musvidgen.runner import RunnerError
from musvidgen.timeline import TimelineError


def _resolve_input_path(path: Path, project_root_dir: Path | None) -> Path:
    if path.exists() or path.is_absolute() or not project_root_dir:
        return path
    candidate = project_root_dir / path
    if candidate.exists():
        return candidate
    return path


def _resolve_output_path(path: Path, project_root_dir: Path | None) -> Path:
    if path.is_absolute() or not project_root_dir:
        return path
    return project_root_dir / path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate music videos with FFmpeg")
    parser.add_argument(
        "--app-config",
        type=Path,
        help="Optional path to musvidgen config (default: ~/.musvidgen/config.json)",
    )
    parser.add_argument(
        "--print-command",
        action="store_true",
        help="Print the FFmpeg command before running it",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    render = subparsers.add_parser("render", help="Render a single configuration")
    render.add_argument("config", type=Path, help="Path to JSON config")
    render.add_argument(
        "--validate",
        action="store_true",
        help="Run loudness validation after mastering (overrides project setting)",
    )

    batch = subparsers.add_parser(
        "batch",
        help="Render configs in a directory or WAVs with a shared config",
    )
    batch.add_argument(
        "directory",
        type=Path,
        help="Directory containing JSON configs or WAV files",
    )
    batch.add_argument(
        "--config",
        dest="template_config",
        type=Path,
        help="Use a single JSON config as a template for all WAV files in the directory",
    )
    batch.add_argument(
        "--validate",
        action="store_true",
        help="Run loudness validation after mastering for rendered projects (overrides project setting)",
    )

    master = subparsers.add_parser("master", help="Master a single WAV file")
    master.add_argument("audio", type=Path, help="Path to WAV input")
    master.add_argument(
        "--config",
        dest="mastering_config",
        type=Path,
        help="Optional JSON mastering config (project config or mastering-only)",
    )
    master.add_argument(
        "--validate",
        action="store_true",
        help="Run loudness validation after mastering (overrides config)",
    )

    master_batch = subparsers.add_parser("master-batch", help="Master WAVs in a directory")
    master_batch.add_argument(
        "directory",
        type=Path,
        help="Directory containing WAV files to master",
    )
    master_batch.add_argument(
        "--config",
        dest="mastering_config",
        type=Path,
        help="Optional JSON mastering config (project config or mastering-only)",
    )
    master_batch.add_argument(
        "--validate",
        action="store_true",
        help="Run loudness validation after mastering (overrides config)",
    )

    lyrics = subparsers.add_parser("lyrics", help="Generate ASS lyrics from text and audio")
    lyrics.add_argument("audio", type=Path, help="Path to MP3/WAV")
    lyrics.add_argument("text", type=Path, help="Path to TXT lyrics")
    lyrics.add_argument(
        "output",
        type=Path,
        nargs="?",
        help="Optional output ASS path (default: <text>.ass)",
    )
    lyrics.add_argument(
        "--map",
        dest="map_path",
        type=Path,
        help="Optional aeneas map.json file with timings",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    app_config = load_app_config(args.app_config)

    try:
        if args.command == "render":
            render_config(
                args.config,
                app_config,
                print_command=args.print_command,
                validate=args.validate,
            )
        elif args.command == "lyrics":
            audio_path = _resolve_input_path(args.audio, app_config.project_root_dir)
            text_path = _resolve_input_path(args.text, app_config.project_root_dir)
            output = args.output or text_path.with_suffix(".ass")
            output = _resolve_output_path(output, app_config.project_root_dir)
            total, sections_count, lines_count = generate_ass(
                audio_path,
                text_path,
                output,
                ffprobe_binary=app_config.ffprobe,
                map_path=args.map_path,
            )
            print(
                f"Wrote {output}: duration={total:.2f}s, sections={sections_count}, lines={lines_count}"
            )
        elif args.command == "batch":
            batch_render(
                args.directory,
                app_config,
                print_command=args.print_command,
                template_config=args.template_config,
                validate=args.validate,
            )
        elif args.command == "master":
            mastering = MasteringConfig()
            if args.mastering_config:
                mastering = load_mastering_config(
                    args.mastering_config,
                    project_root_dir=app_config.project_root_dir,
                )
            if args.validate:
                mastering.validate = True
            master_audio(
                args.audio,
                mastering,
                app_config,
                print_command=args.print_command,
            )
        elif args.command == "master-batch":
            batch_master(
                args.directory,
                app_config,
                print_command=args.print_command,
                mastering_config=args.mastering_config,
                validate=args.validate,
            )
    except (AssgenError, ConfigError, RunnerError, TimelineError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
