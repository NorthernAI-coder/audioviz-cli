# musvidgen

A powerful CLI tool to generate professional-quality music videos using FFmpeg. The video composition is driven by a simple JSON configuration file that references your background image, audio, and optional lyrics.

https://github.com/user-attachments/assets/89d1d8e4-15a1-4c4d-9c7d-4c8e4c8e4c8e

## Features

- **Easy Configuration**: Define your entire video composition in a single JSON file
- **Audio Visualization**: Add dynamic waveforms or frequency spectrum overlays
- **Lyrics Support**: Automatically generate synchronized lyrics from LRC-style timestamps
- **Text Overlays**: Add customizable title text with various styling options
- **Flexible Output**: Control video codec, resolution, bitrate, and frame rate
- **Cross-Platform**: Works on Windows, macOS, and Linux

## Requirements

- Python 3.10+
- `ffmpeg` and `ffprobe` available on PATH

## Installation

Create a virtual environment and install the package in editable mode:

```bash
python -m venv .venv
```

Activate the environment:

```bash
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# macOS/Linux
source .venv/bin/activate
```

Install the project:

```bash
pip install -e .
```

## Linting

This project uses [Ruff](https://github.com/astral-sh/ruff) for linting and code formatting. To run the linter:

```bash
ruff check .
```

To automatically fix linting issues:

```bash
ruff check . --fix
```

The linting configuration is defined in `pyproject.toml` and includes checks for:
- Code style (PEP 8 compliance)
- Import organization
- Bug detection
- Code simplification suggestions

## Testing

This project uses pytest for unit testing. To run the tests:

```bash
# Install test dependencies
pip install -e .[test]

# Run all tests
pytest

# Run tests with coverage
pytest --cov=musvidgen
```

Tests are located in the `tests/` directory and follow the naming convention `test_*.py`.

## Quick Start

Generate a music video from a configuration file:

```bash
python -m musvidgen render examples/config.json
```

If installed, you can also use the console script:

```bash
musvidgen render examples/config.json
```

## Usage

### Basic Video Generation

Create a configuration file defining your video elements:

```json
{
  "background_image": "background.jpg",
  "audio": "song.mp3",
  "lyrics": "lyrics.ass",
  "overlay_text": {
    "text": "My Song Title",
    "fontsize": 48,
    "color": "white",
    "position": "(w-text_w)/2:(h-text_h)-40"
  },
  "spectrum": {
    "enabled": true,
    "mode": "spectrum",
    "size": "1280x200",
    "color": "intensity",
    "slide": "scroll",
    "position": "0:520"
  },
  "output": {
    "path": "output.mp4",
    "codec": "libx264",
    "fps": 30,
    "bitrate": "4000k",
    "audio_codec": "aac"
  }
}
```

### Lyrics Generation

Create a centered ASS subtitle file from a TXT file and audio:

```bash
python -m musvidgen lyrics /path/to/song.mp3 /path/to/lyrics.txt /path/to/lyrics.ass
```

You can use plain text with section headers (e.g. `[Chorus]`) or LRC-style timestamps
to sync lyrics more precisely, for example:

```text
[00:12.40] First line
[00:18.10] Second line
```

If you already have an aeneas `map.json`, you can use it directly:

```bash
python -m musvidgen lyrics --map /path/to/map.json /path/to/song.mp3 /path/to/lyrics.txt /path/to/lyrics.ass
```

Then reference it from your project config:

```json
{
  "lyrics": "lyrics.ass"
}
```

## Global Configuration

You can optionally set ffmpeg/ffprobe paths in a global config at `~/.musvidgen/config.json`:

```json
{
  "ffmpeg": "/usr/local/bin/ffmpeg",
  "ffprobe": "/usr/local/bin/ffprobe",
  "cover_images_dir": "/path/to/covers",
  "ttf_fonts_dir": "/path/to/fonts",
  "project_root_dir": "/path/to/projects"
}
```

Use `--app-config /path/to/config.json` to point to a different file. Relative paths in this file are resolved relative to the config file itself. If you pass a relative path to `--app-config`, it is looked up in the current directory first and then inside the `musvidgen/` package (so `--app-config config.json` finds `musvidgen/config.json`). Leave keys out to fall back to executables on `PATH`.

`cover_images_dir` is searched (after the project folder) when resolving `background_image` paths. `ttf_fonts_dir` is searched (after the project folder) when resolving `overlay_text.font` paths. `project_root_dir` is used to resolve JSON config paths passed to `render` or `batch` when they are relative and not found in the current directory.

## Configuration Options

See `examples/config.json` for a full example.

Key fields:

- `background_image`: path to PNG/JPEG
- `audio`: path to MP3/WAV
- `lyrics`: optional path to `.ass` or `.srt`
- `overlay_text`: optional static text overlay
- `spectrum`: waveform/spectrum settings
- `output`: output file and codec settings

### Text Overlay

The overlay is only rendered when `overlay_text.text` is a non-empty string. You can
set font size, color, position, and optionally provide a font file (relative paths
are resolved from the JSON config file).

Example:

```json
{
  "overlay_text": {
    "text": "My Song Title",
    "font": "MyFont.ttf",
    "fontsize": 48,
    "color": "white",
    "position": "(w-text_w)/2:(h-text_h)-40",
    "effects": {
      "shadow_color": "black",
      "shadow_x": 2,
      "shadow_y": 2,
      "border_color": "black",
      "border_width": 2,
      "box": true,
      "box_color": "black@0.4",
      "box_border": 8
    }
  }
}
```

### Waveform/Spectrum Settings

The `spectrum` block controls the audio visualization that is layered on top of the
background. The spectrum background is keyed out (black becomes transparent), so only
the waveform/spectrum itself is visible.

Available fields (all optional):

- `enabled` (bool): enable/disable the visualization (default: `true`)
- `mode` (string): `spectrum` (frequency bars) or `waves` (waveform line)
- `size` (string): output size of the visualization, e.g. `1280x200`
- `color` (string): FFmpeg `showspectrum` color mode, e.g. `intensity` (only used for `spectrum`)
- `slide` (string): FFmpeg `showspectrum` slide mode, e.g. `scroll` (only used for `spectrum`)
- `position` (string): FFmpeg overlay position, e.g. `0:520` (default: `0:H-h`)

For `spectrum.mode = "waves"`, additional options include:

- `scale` (string): FFmpeg `showwaves` scale mode, e.g. `p2p` (default: `lin`)
- `split_channels` (bool): show separate lines for each channel (default: `false`)

### Output Settings

The `output` block controls the final video encoding:

- `path` (string): output file path
- `codec` (string): video codec, e.g. `libx264` (default: `libx264`)
- `fps` (int): frame rate (default: `30`)
- `bitrate` (string): video bitrate, e.g. `4000k` (default: `4000k`)
- `audio_codec` (string): audio codec, e.g. `aac` (default: `aac`)
- `audio_bitrate` (string): audio bitrate, e.g. `192k` (default: `192k`)

```bash
python -m musvidgen lyrics /path/to/song.mp3 /path/to/lyrics.txt /path/to/lyrics.ass
```

You can use plain text with section headers (e.g. `[Chorus]`) or LRC-style timestamps
to sync lyrics more precisely, for example:

```text
[00:12.40] First line
[00:18.10] Second line
```

If you already have an aeneas `map.json`, you can use it directly:

```bash
python -m musvidgen lyrics --map /path/to/map.json /path/to/song.mp3 /path/to/lyrics.txt /path/to/lyrics.ass
```

Then reference it from your project config:

```json
{
  "lyrics": "lyrics.ass"
}
```

## Global configuration

You can optionally set ffmpeg/ffprobe paths in a global config at `~/.musvidgen/config.json`:

```json
{
  "ffmpeg": "/usr/local/bin/ffmpeg",
  "ffprobe": "/usr/local/bin/ffprobe",
  "cover_images_dir": "/path/to/covers",
  "ttf_fonts_dir": "/path/to/fonts",
  "project_root_dir": "/path/to/projects"
}
```

Use `--app-config /path/to/config.json` to point to a different file. Relative paths in this file are resolved relative to the config file itself. If you pass a relative path to `--app-config`, it is looked up in the current directory first and then inside the `musvidgen/` package (so `--app-config config.json` finds `musvidgen/config.json`). Leave keys out to fall back to executables on `PATH`.

`cover_images_dir` is searched (after the project folder) when resolving `background_image` paths. `ttf_fonts_dir` is searched (after the project folder) when resolving `overlay_text.font` paths. `project_root_dir` is used to resolve JSON config paths passed to `render` or `batch` when they are relative and not found in the current directory.

## Configuration

See `examples/config.json` for a full example.

Key fields:

- `background_image`: path to PNG/JPEG
- `audio`: path to MP3/WAV
- `lyrics`: optional path to `.ass` or `.srt`
- `overlay_text`: optional static text overlay
- `spectrum`: waveform/spectrum settings
- `output`: output file and codec settings

### Text overlay

The overlay is only rendered when `overlay_text.text` is a non-empty string. You can
set font size, color, position, and optionally provide a font file (relative paths
are resolved from the JSON config file).

Example:

```json
{
  "overlay_text": {
    "text": "My Song Title",
    "font": "MyFont.ttf",
    "fontsize": 48,
    "color": "white",
    "position": "(w-text_w)/2:(h-text_h)-40",
    "effects": {
      "shadow_color": "black",
      "shadow_x": 2,
      "shadow_y": 2,
      "border_color": "black",
      "border_width": 2,
      "box": true,
      "box_color": "black@0.4",
      "box_border": 8
    }
  }
}
```

### Waveform/spectrum settings

The `spectrum` block controls the audio visualization that is layered on top of the
background. The spectrum background is keyed out (black becomes transparent), so only
the waveform/spectrum itself is visible.

Available fields (all optional):

- `enabled` (bool): enable/disable the visualization (default: `true`)
- `mode` (string): `spectrum` (frequency bars) or `waves` (waveform line)
- `size` (string): output size of the visualization, e.g. `1280x200`
- `color` (string): FFmpeg `showspectrum` color mode, e.g. `intensity` (only used for `spectrum`)
- `slide` (string): FFmpeg `showspectrum` slide mode, e.g. `scroll` (only used for `spectrum`)
- `waves_mode` (string): FFmpeg `showwaves` draw mode, e.g. `line` (only used for `waves`)
- `waves_rate` (int): output fps for `showwaves` (lower values look calmer)
- `waves_samples` (int, optional): samples per frame for `showwaves` (higher values look smoother)
- `waves_color` (string, optional): waveform color for `showwaves`, e.g. `white`
- `waves_transparent` (bool): if `true`, key out black so only the wave is visible
- `waves_width` (int, optional): override waveform width (uses `size` if unset)
- `waves_height` (int, optional): override waveform height (uses `size` if unset)
- `waves_thickness` (int): line thickness multiplier (values > 1 use a blur pass)
- `waves_centered` (bool): center the waveform on the background, ignoring `position`
- `waves_draw` (string, optional): `scale` or `full` draw mode for `showwaves` (default: `full`)
- `waves_scale` (string, optional): amplitude scale for `showwaves` (`lin`, `log`, `sqrt`, `cbrt`, default: `sqrt`)
- `waves_legacy` (bool): use the original `showwaves` settings for compatibility (still uses `waves_rate`)
- `position` (string): overlay position in FFmpeg `x:y` syntax, e.g. `0:520`

Example:

```json
{
  "spectrum": {
    "enabled": true,
    "mode": "spectrum",
    "size": "1280x200",
    "color": "intensity",
    "slide": "scroll",
    "position": "0:520"
  }
}
```

Waveform example:

```json
{
  "spectrum": {
    "enabled": true,
    "mode": "waves",
    "waves_legacy": false,
    "waves_mode": "p2p",
    "waves_rate": 15,
    "waves_samples": 4,
    "waves_thickness": 1,
    "waves_color": "#8A2A2A",
    "waves_width": 700,
    "waves_height": 100,
    "waves_transparent": true
  }
}
```

### Mastering (optional WAV pre-processing)

Mastering pre-processes a WAV file into `*_mastered.mp3` and `*_mastered.wav`. The
WAV output is used for the video render. If the audio input is not WAV, mastering is
skipped even if enabled. The default WAV output is 24-bit PCM (`pcm_s24le`),
configurable via the `wav` block.

The built-in mastering chain follows these steps:

- Resample to 44.1 kHz (default)
- DC offset removal (highpass, default 20 Hz, 2 poles)
- Very light compression (compand: threshold -18 dB, noise floor -60 dB, ratio 2:1)
- Optional downward expander (disabled unless `expander.enabled` is true)
- Optional EQ curve (disabled unless `eq.enabled` is true)
- Hard limiter (limit -1.0 dB, hold 10 ms, no auto level)
- Two-pass loudness normalization (I=-14 LUFS, TP=-1.0 dB, LRA=11)

Example:

```json
{
  "mastering": {
    "enabled": true,
    "sample_rate": 44100,
    "highpass": 20,
    "highpass_poles": 2,
    "compressor": {
      "mode": "compand",
      "threshold": "-18dB",
      "noise_floor": "-60dB",
      "ratio": 2,
      "attack": 10,
      "release": 120
    },
    "expander": {
      "enabled": false,
      "threshold": "-32dB",
      "noise_floor": "-70dB",
      "ratio": 1.25,
      "attack": 5,
      "release": 120
    },
    "eq": {
      "enabled": true,
      "curve": [
        {"freq": 30, "gain": -24},
        {"freq": 40, "gain": -6},
        {"freq": 80, "gain": -2},
        {"freq": 120, "gain": -1},
        {"freq": 180, "gain": 0},
        {"freq": 200, "gain": 0}
      ]
    },
    "limiter": {
      "limit_db": -1.0,
      "hold": 10,
      "auto_level": false
    },
    "loudnorm": {
      "I": -14,
      "TP": -1.0,
      "LRA": 11
    },
    "codec": "libmp3lame",
    "bitrate": "320k",
    "wav": {
      "codec": "pcm_s24le",
      "bit_depth": 24
    }
  }
}
```

### Standalone mastering

Run mastering without video generation:

```bash
python -m musvidgen master /path/to/song.wav
python -m musvidgen master --config /path/to/mastering.json /path/to/song.wav
python -m musvidgen master-batch /path/to/wavs --config /path/to/mastering.json
```

The `--config` can be a full project JSON (uses the `mastering` block) or a
mastering-only JSON that contains just the `mastering` object. If you master audio
up front, disable mastering in your render config or set `audio` to the mastered WAV.

## Batch mode

```bash
python -m musvidgen batch /path/to/configs
```

This scans for `*.json` files and renders each configuration.

To reuse a single config for all WAV files in a directory:

```bash
python -m musvidgen batch --config /path/to/template.json /path/to/wavs
```

The template config can omit the `audio` field; each WAV file is used as the audio
source. The WAV filename (without extension) is used as the output base name; the output
directory and extension come from the template `output.path`.

When using a template config, `{filename}` in `overlay_text.text` is replaced with the
current WAV filename (without extension).

## Loudness validation (mastering)

The project includes a validation step for mastered audio files. It checks
Integrated Loudness (LUFS), True Peak (dBTP), and Loudness Range (LRA) using
`ffmpeg -af ebur128=framelog=summary` and compares the results against the
targets in the `mastering` block of the config.

You can enable validation in two ways:

- Set `"validate": true` in the `mastering` block of your project or mastering JSON.
- Or pass `--validate` when running a command (`render`, `batch`, `master`,
  `master-batch`). The CLI flag overrides the config setting.

Return value: a dict with measurements (`measured_integrated_lufs`,
`measured_true_peak_dbtp`, `measured_lra_lu`), per-metric flags
(`integrated_ok`, `true_peak_ok`, `lra_ok`), and an overall `ok` flag.

Default tolerances (can be overridden at call time):
- Integrated LUFS: ±0.5 LUFS
- True Peak: +0.1 dB (measured true peak must not exceed the target significantly)
- LRA: ±1 LU

Requirement: `ffmpeg` must be available (on PATH or configured via app config).

Example output (table format):

```
Metric               | Target     | Measured | Status
--------------------- | ---------- | -------- | ------
Integrated LUFS       | -14        | -13.8    | OK
True Peak (dBTP)     | -1         | -0.9     | OK
Loudness Range (LU)  | 11         | 10.5     | OK
```


