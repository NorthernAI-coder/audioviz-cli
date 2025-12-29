from __future__ import annotations

import argparse
from pathlib import Path

from musvidgen.app_config import load_app_config
from musvidgen.batch import batch_render, render_config
from musvidgen.config import ConfigError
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

    batch = subparsers.add_parser("batch", help="Render all configs in a directory")
    batch.add_argument("directory", type=Path, help="Directory containing JSON configs")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    app_config = load_app_config(args.app_config)

    try:
        if args.command == "render":
            render_config(args.config, app_config, print_command=args.print_command)
        elif args.command == "batch":
            batch_render(args.directory, app_config, print_command=args.print_command)
    except (ConfigError, RunnerError, TimelineError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
