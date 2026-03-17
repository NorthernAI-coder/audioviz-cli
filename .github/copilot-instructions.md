# Copilot Coding Agent Instructions

## High-Level Repository Information

This repository contains **musvidgen**, a Python-based CLI tool for generating professional-quality music videos using FFmpeg. The video composition is driven by JSON configuration files that reference background images, audio files, and optional lyrics.

### Project Overview
- **Primary Language**: Python 3.10+
- **Main Dependency**: FFmpeg and ffprobe (must be available on PATH)
- **Project Size**: Small to medium-sized codebase (~10 Python modules)
- **Architecture**: Command-line interface with modular components for configuration, rendering, and audio processing

### Key Features
- Audio visualization (waveforms or frequency spectrum)
- Lyrics synchronization with ASS/SRT subtitle support
- Text overlays with customizable styling
- Audio mastering capabilities
- Batch processing mode
- Flexible output configuration (codec, resolution, bitrate, etc.)

## Build and Validation Instructions

### Environment Setup
1. **Prerequisites**:
   - Python 3.10 or higher
   - FFmpeg and ffprobe installed and available on PATH
   - Virtual environment (recommended)

2. **Installation Steps**:
   ```bash
   # Create and activate virtual environment
   python -m venv .venv
   
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   
   # macOS/Linux
   source .venv/bin/activate
   
   # Install package in editable mode
   pip install -e .
   ```

### Running the Application
- **Direct module execution**: `python -m musvidgen [command] [arguments]`
- **Installed script**: `musvidgen [command] [arguments]`

#### Common Commands
- Render a video: `python -m musvidgen render examples/config.json`
- Generate lyrics: `python -m musvidgen lyrics song.mp3 lyrics.txt lyrics.ass`
- Master audio: `python -m musvidgen master song.wav`
- Batch processing: `python -m musvidgen batch /path/to/configs`

### Testing
This project uses pytest for unit testing. To run the tests:

```bash
# Run all tests
pytest

# Run tests with coverage report
pytest --cov=musvidgen --cov-report=html

# Run specific test file
pytest tests/test_config.py
```

#### Test Structure
- Tests are located in the `tests/` directory
- Each module in `musvidgen/` has a corresponding test file
- Tests follow the naming convention `test_*.py`

#### Writing Tests
When adding new features or fixing bugs, please include appropriate unit tests:
1. Create a test file in the `tests/` directory if it doesn't exist
2. Follow the existing test patterns
3. Use pytest fixtures for setup/teardown
4. Mock external dependencies (especially FFmpeg calls)
5. Test both success and error cases

### Linting
The project uses Ruff for linting with a comprehensive set of rules including code style, import organization, bug detection, and code simplification:

```bash
ruff check .
```

To auto-fix linting issues:
```bash
ruff check . --fix
```

The linting configuration in `pyproject.toml` includes:
- Line length of 100 characters
- PEP 8 compliance checks
- Import organization (isort)
- Bug detection (bugbear)
- Code simplification suggestions
- Type checking improvements

## Project Layout and Architecture

### Directory Structure
```
.
├── .github/                 # GitHub configurations
├── examples/                # Sample configuration files
├── musvidgen/               # Main source code
│   ├── __init__.py          # Package initialization
│   ├── __main__.py          # Entry point for python -m execution
│   ├── app_config.py        # Global application configuration
│   ├── batch.py             # Batch processing functionality
│   ├── cli.py               # Command-line interface
│   ├── config.py            # Configuration parsing and validation
│   ├── ffmpeg_builder.py    # FFmpeg command construction
│   ├── make_ass.py          # ASS subtitle file generation
│   ├── mastering.py         # Audio mastering functionality
│   ├── runner.py            # Process execution utilities
│   └── timeline.py          # Timeline-related utilities
├── .gitignore               # Git ignore rules
├── LICENSE                  # License information
├── pyproject.toml           # Project metadata and dependencies
└── README.md                # Project documentation
```

### Key Files
1. **pyproject.toml**: Project metadata, dependencies, and entry point configuration
2. **musvidgen/cli.py**: Main command-line interface implementation
3. **musvidgen/config.py**: Configuration parsing, validation, and data classes
4. **musvidgen/ffmpeg_builder.py**: Constructs FFmpeg commands for video generation
5. **musvidgen/make_ass.py**: Generates ASS subtitle files from text/timestamp inputs
6. **musvidgen/mastering.py**: Implements audio mastering functionality
7. **musvidgen/batch.py**: Handles batch processing of multiple configurations
8. **musvidgen/app_config.py**: Manages global application configuration
9. **musvidgen/runner.py**: Utilities for executing external processes
10. **examples/config.json**: Sample configuration demonstrating all features

### Architectural Elements
- **Configuration System**: JSON-based configuration with validation in `config.py`
- **Command Processing**: Argument parsing and command routing in `cli.py`
- **FFmpeg Integration**: Dynamic command construction in `ffmpeg_builder.py`
- **Modular Design**: Separate modules for distinct functionality (lyrics, mastering, batch processing)

### Entry Points
1. **Primary Entry**: `musvidgen/__main__.py` → `musvidgen/cli.py`
2. **Console Script**: Defined in `pyproject.toml` as `musvidgen = "musvidgen.cli:main"`

### Data Flow
1. CLI arguments parsed in `cli.py`
2. Configuration loaded and validated from JSON in `config.py`
3. FFmpeg commands constructed in `ffmpeg_builder.py`
4. External processes executed via `runner.py`
5. Output files generated according to configuration

## Development Guidelines

### Making Changes
1. Always validate JSON schema changes against existing examples
2. Ensure backward compatibility when modifying configuration options
3. Test changes with the example configuration in `examples/config.json`
4. Verify FFmpeg command construction in `ffmpeg_builder.py` when adding new features

### Common Patterns
- Configuration objects are dataclasses in `config.py`
- Error handling uses custom exception classes
- External process execution uses `Runner` class in `runner.py`
- Path resolution follows consistent patterns using `app_config.py`

### Dependencies
- Standard library Python modules
- FFmpeg/ffprobe (external binaries)
- No third-party Python dependencies

## Validation and Quality Checks

### Pre-Commit Checklist
1. Run `ruff check .` to ensure code style compliance
2. Test core functionality with example configuration
3. Verify all command-line options still work as expected
4. Check that error messages are clear and helpful

### Common Issues and Solutions
1. **FFmpeg not found**: Ensure ffmpeg and ffprobe are on PATH
2. **Path resolution issues**: Check that relative paths in configs are correctly resolved
3. **Permission errors**: Ensure write permissions for output directories
4. **Invalid JSON**: Validate configuration files with a JSON validator

## Trust These Instructions

These instructions provide the essential information needed to work effectively with this codebase. Only perform additional searches if you encounter specific issues not covered here or if these instructions are found to be incorrect.

When implementing new features:
1. Follow the existing architectural patterns
2. Use the dataclass approach for new configuration objects
3. Leverage the existing error handling patterns
4. Maintain backward compatibility with existing JSON configurations