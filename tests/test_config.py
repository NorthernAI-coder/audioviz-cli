import pytest
from pathlib import Path
import json
import tempfile
from musvidgen.config import ProjectConfig, ConfigError, load_config


class TestConfig:
    def test_minimal_valid_config(self):
        """Test loading a minimal valid configuration."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create dummy files
            bg_image = temp_path / "background.jpg"
            bg_image.touch()
            
            audio_file = temp_path / "song.mp3"
            audio_file.touch()
            
            # Create minimal config
            config_data = {
                "background_image": "background.jpg",
                "audio": "song.mp3"
            }
            
            config_file = temp_path / "config.json"
            with open(config_file, 'w') as f:
                json.dump(config_data, f)
            
            # Load config
            config = load_config(config_file)
            
            # Verify
            assert isinstance(config, ProjectConfig)
            assert config.background_image == bg_image
            assert config.audio == audio_file
            assert config.output is not None
            assert config.output.path == temp_path / "config.mp4"
    
    def test_full_config(self):
        """Test loading a full configuration with all options."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create dummy files
            bg_image = temp_path / "background.jpg"
            bg_image.touch()
            
            audio_file = temp_path / "song.mp3"
            audio_file.touch()
            
            lyrics_file = temp_path / "lyrics.ass"
            lyrics_file.touch()
            
            # Create full config
            config_data = {
                "background_image": "background.jpg",
                "audio": "song.mp3",
                "lyrics": "lyrics.ass",
                "overlay_text": {
                    "text": "Test Song",
                    "fontsize": 36,
                    "color": "yellow"
                },
                "spectrum": {
                    "enabled": True,
                    "mode": "waves",
                    "size": "1920x300"
                },
                "output": {
                    "path": "output.mp4",
                    "codec": "libx264",
                    "fps": 60,
                    "bitrate": "8000k"
                }
            }
            
            config_file = temp_path / "config.json"
            with open(config_file, 'w') as f:
                json.dump(config_data, f)
            
            # Load config
            config = load_config(config_file)
            
            # Verify
            assert isinstance(config, ProjectConfig)
            assert config.background_image == bg_image
            assert config.audio == audio_file
            assert config.lyrics == lyrics_file
            assert config.overlay_text is not None
            assert config.overlay_text.text == "Test Song"
            assert config.overlay_text.fontsize == 36
            assert config.overlay_text.color == "yellow"
            assert config.spectrum.mode == "waves"
            assert config.spectrum.size == "1920x300"
            assert config.output.path == temp_path / "output.mp4"
            assert config.output.codec == "libx264"
            assert config.output.fps == 60
            assert config.output.bitrate == "8000k"
    
    def test_missing_required_fields(self):
        """Test that missing required fields raise ConfigError."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create config missing required fields
            config_data = {
                "audio": "song.mp3"
            }
            
            config_file = temp_path / "config.json"
            with open(config_file, 'w') as f:
                json.dump(config_data, f)
            
            # Should raise ConfigError
            with pytest.raises(ConfigError, match="Missing required field: background_image"):
                load_config(config_file)
    
    def test_invalid_spectrum_mode(self):
        """Test that invalid spectrum mode is accepted (validation may happen elsewhere)."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create dummy files
            bg_image = temp_path / "background.jpg"
            bg_image.touch()
            
            audio_file = temp_path / "song.mp3"
            audio_file.touch()
            
            # Create config with unusual spectrum mode
            config_data = {
                "background_image": "background.jpg",
                "audio": "song.mp3",
                "spectrum": {
                    "mode": "invalid_mode"
                }
            }
            
            config_file = temp_path / "config.json"
            with open(config_file, 'w') as f:
                json.dump(config_data, f)
            
            # Should load successfully (validation may be elsewhere)
            config = load_config(config_file)
            assert config.spectrum.mode == "invalid_mode"