# musvidgen

CLI tool to generate music videos using FFmpeg. The video composition is driven by a single
JSON configuration file that references your background image, audio, and optional lyrics.

## Requirements

- Python 3.10+
- `ffmpeg` and `ffprobe` available on PATH

## Quick start

```bash
python -m musvidgen render examples/config.json
```

## Global configuration

You can optionally set ffmpeg/ffprobe paths in a global config at `~/.musvidgen/config.json`:

```json
{
  "ffmpeg": "/usr/local/bin/ffmpeg",
  "ffprobe": "/usr/local/bin/ffprobe"
}
```

Use `--app-config /path/to/config.json` to point to a different file. Relative paths in this file are resolved relative to the config file itself. If you pass a relative path to `--app-config`, it is looked up in the current directory first and then inside the `musvidgen/` package (so `--app-config config.json` finds `musvidgen/config.json`). Leave keys out to fall back to executables on `PATH`.

## Configuration

See `examples/config.json` for a full example.

Key fields:

- `background_image`: path to PNG/JPEG
- `audio`: path to MP3/WAV
- `lyrics`: optional path to `.ass` or `.srt`
- `overlay_text`: optional static text overlay
- `spectrum`: waveform/spectrum settings
- `output`: output file and codec settings

## Batch mode

```bash
python -m musvidgen batch /path/to/configs
```

This scans for `*.json` files and renders each configuration.
