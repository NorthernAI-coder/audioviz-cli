from musvidgen.cli import build_parser


class TestCLI:
    def test_build_parser(self):
        """Test that the argument parser can be built without errors."""
        parser = build_parser()
        assert parser is not None
        # The prog name may vary depending on how the script is invoked
        assert parser.prog is not None

    def test_render_command(self):
        """Test the render command arguments."""
        parser = build_parser()

        # Test valid render command
        args = parser.parse_args(["render", "test_config.json"])
        assert args.command == "render"
        assert str(args.config) == "test_config.json"
        assert args.validate is False

    def test_render_with_validate(self):
        """Test the render command with validate flag."""
        parser = build_parser()

        # Test render command with validate flag
        args = parser.parse_args(["render", "--validate", "test_config.json"])
        assert args.command == "render"
        assert str(args.config) == "test_config.json"
        assert args.validate is True

    def test_batch_command(self):
        """Test the batch command arguments."""
        parser = build_parser()

        # Test valid batch command
        args = parser.parse_args(["batch", "/path/to/configs"])
        assert args.command == "batch"
        assert str(args.directory).replace("\\", "/") == "/path/to/configs"
        assert args.template_config is None
        assert args.validate is False

    def test_batch_with_template(self):
        """Test the batch command with template config."""
        parser = build_parser()

        # Test batch command with template config
        args = parser.parse_args(["batch", "--config", "template.json", "/path/to/wavs"])
        assert args.command == "batch"
        assert str(args.directory).replace("\\", "/") == "/path/to/wavs"
        assert str(args.template_config) == "template.json"

    def test_master_command(self):
        """Test the master command arguments."""
        parser = build_parser()

        # Test valid master command
        args = parser.parse_args(["master", "input.wav"])
        assert args.command == "master"
        assert str(args.audio) == "input.wav"
        assert args.mastering_config is None
        assert args.validate is False

    def test_lyrics_command(self):
        """Test the lyrics command arguments."""
        parser = build_parser()

        # Test valid lyrics command
        args = parser.parse_args(["lyrics", "song.mp3", "lyrics.txt"])
        assert args.command == "lyrics"
        assert str(args.audio) == "song.mp3"
        assert str(args.text) == "lyrics.txt"
        assert args.output is None
        assert args.map_path is None

    def test_lyrics_with_output_and_map(self):
        """Test the lyrics command with output and map arguments."""
        parser = build_parser()

        # Test lyrics command with output and map
        args = parser.parse_args([
            "lyrics",
            "song.mp3",
            "lyrics.txt",
            "output.ass",
            "--map",
            "map.json"
        ])
        assert args.command == "lyrics"
        assert str(args.audio) == "song.mp3"
        assert str(args.text) == "lyrics.txt"
        assert str(args.output) == "output.ass"
        assert str(args.map_path) == "map.json"
