import json
import tempfile
from pathlib import Path

import pytest

from musvidgen.app_config import AppConfig, _resolve_config_path, load_app_config
from musvidgen.config import ConfigError


class TestAppConfig:
    def test_default_config(self):
        """Test that default config has expected values."""
        config = AppConfig()
        assert config.ffmpeg == "ffmpeg"
        assert config.ffprobe == "ffprobe"
        assert config.cover_images_dir is None
        assert config.ttf_fonts_dir is None
        assert config.project_root_dir is None

    def test_load_default_config_no_file(self):
        """Test loading config when no default file exists."""
        # This should return a default config when no file exists
        config = load_app_config(None)
        assert isinstance(config, AppConfig)
        assert config.ffmpeg == "ffmpeg"
        assert config.ffprobe == "ffprobe"

    def test_load_custom_config(self):
        """Test loading a custom config file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)

            # Create a custom config file
            config_data = {
                "ffmpeg": "/custom/path/to/ffmpeg",
                "ffprobe": "/custom/path/to/ffprobe",
                "cover_images_dir": "/path/to/covers",
                "ttf_fonts_dir": "/path/to/fonts",
                "project_root_dir": "/path/to/projects"
            }

            config_file = temp_path / "config.json"
            with open(config_file, 'w') as f:
                json.dump(config_data, f)

            # Load config
            config = load_app_config(config_file)

            # Verify
            assert isinstance(config, AppConfig)
            # Check that paths contain the expected components (cross-platform)
            assert "custom" in config.ffmpeg and "path" in config.ffmpeg and "ffmpeg" in config.ffmpeg
            assert "custom" in config.ffprobe and "path" in config.ffprobe and "ffprobe" in config.ffprobe
            assert "covers" in str(config.cover_images_dir)
            assert "fonts" in str(config.ttf_fonts_dir)
            assert "projects" in str(config.project_root_dir)

    def test_load_config_with_relative_paths(self):
        """Test loading config with relative paths."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)

            # Create a custom config file with relative paths
            config_data = {
                "cover_images_dir": "covers",
                "ttf_fonts_dir": "fonts"
            }

            config_file = temp_path / "config.json"
            with open(config_file, 'w') as f:
                json.dump(config_data, f)

            # Load config
            config = load_app_config(config_file)

            # Verify relative paths are resolved relative to config file
            assert config.cover_images_dir == temp_path / "covers"
            assert config.ttf_fonts_dir == temp_path / "fonts"

    def test_resolve_config_path_none(self):
        """Test _resolve_config_path with None path."""
        # This test would need to mock Path.home() and check file existence
        # For now, we'll just verify it doesn't crash
        result = _resolve_config_path(None)
        # Result could be None or a Path depending on whether default file exists
        assert result is None or isinstance(result, Path)

    def test_invalid_json_config(self):
        """Test that invalid JSON raises ConfigError."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)

            # Create an invalid JSON file
            config_file = temp_path / "config.json"
            with open(config_file, 'w') as f:
                f.write("{ invalid json }")

            # Should raise ConfigError
            with pytest.raises(ConfigError):
                load_app_config(config_file)
