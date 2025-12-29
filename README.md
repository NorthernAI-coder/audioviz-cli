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
