from __future__ import annotations

import argparse
from pathlib import Path

from musvidgen.app_config import load_app_config
from musvidgen.batch import batch_render, render_config
from musvidgen.config import ConfigError
from musvidgen.make_ass import AssgenError, generate_ass
from musvidgen.runner import RunnerError
from musvidgen.timeline import TimelineError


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
            render_config(args.config, app_config, print_command=args.print_command)
        elif args.command == "lyrics":
            output = args.output or args.text.with_suffix(".ass")
            total, sections_count, lines_count = generate_ass(
                args.audio,
                args.text,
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
            )
    except (AssgenError, ConfigError, RunnerError, TimelineError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
