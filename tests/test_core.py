"""
Tests for VideoForge core modules.
"""

import os
import sys
import json
import tempfile
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch

# Add src to path for testing
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


class TestConfig:
    """Test configuration management."""

    def test_load_default_config(self):
        from videoforge.config import load_config
        config = load_config()
        assert config.llm.provider == "openai"
        assert config.tts.provider == "edge"
        assert config.pipeline.n_scenes == 5
        assert config.video.resolution == "1080x1920"

    def test_load_config_with_overrides(self):
        from videoforge.config import load_config
        config = load_config(
            pipeline={"n_scenes": 8, "content_style": "story"},
            video={"resolution": "1920x1080"},
        )
        assert config.pipeline.n_scenes == 8
        assert config.pipeline.content_style == "story"
        assert config.video.resolution == "1920x1080"

    def test_save_example_config(self):
        from videoforge.config import save_example_config
        with tempfile.NamedTemporaryFile(suffix=".yaml", delete=False) as f:
            path = f.name
        try:
            save_example_config(path)
            assert os.path.exists(path)
            with open(path, "r") as f:
                content = f.read()
            assert "openai" in content
            assert "edge" in content
        finally:
            os.unlink(path)


class TestModels:
    """Test data models."""

    def test_scene_creation(self):
        from videoforge.models import Scene
        scene = Scene(
            index=0,
            narration="Test narration",
            image_prompt="A beautiful sunset",
            keywords=["sunset", "nature"],
            mood="warm",
        )
        assert scene.index == 0
        assert scene.narration == "Test narration"
        assert len(scene.keywords) == 2

    def test_storyboard(self):
        from videoforge.models import Scene, Storyboard
        sb = Storyboard(title="Test Video", topic="Nature")
        for i in range(3):
            scene = Scene(index=i, narration=f"Scene {i}", audio_duration=2.0)
            sb.add_scene(scene)
        assert len(sb.scenes) == 3
        assert sb.get_total_duration() == 6.0

    def test_video_project(self):
        from videoforge.models import VideoProject
        project = VideoProject(topic="Test")
        assert project.status == "initialized"
        d = project.to_dict()
        assert d["topic"] == "Test"
        assert d["status"] == "initialized"


class TestLLMEngine:
    """Test LLM engine."""

    def test_parse_json_response(self):
        from videoforge.engines.llm_engine import LLMEngine
        from videoforge.config import LLMConfig

        config = LLMConfig()
        engine = LLMEngine(config)

        # Test direct JSON
        result = engine._parse_json_response('{"title": "Test", "scenes": []}')
        assert result is not None
        assert result["title"] == "Test"

        # Test JSON in code block
        result = engine._parse_json_response('```json\n{"title": "Test2", "scenes": []}\n```')
        assert result is not None
        assert result["title"] == "Test2"

        # Test JSON embedded in text
        result = engine._parse_json_response('Here is the result:\n{"title": "Test3", "scenes": []}\nDone.')
        assert result is not None
        assert result["title"] == "Test3"

        # Test invalid JSON
        result = engine._parse_json_response("Not JSON at all")
        assert result is None


class TestFrameRenderer:
    """Test frame renderer."""

    def test_render_frame_placeholder(self):
        from videoforge.core.frame_renderer import FrameRenderer

        renderer = FrameRenderer(resolution="1080x1920")
        frame = renderer.render_frame(
            image_path=None,
            narration="This is a test narration for the video frame.",
            scene_index=0,
            total_scenes=3,
            title="Test Video",
            mood="cool",
            keywords=["test", "demo"],
        )
        assert frame is not None
        assert frame.size == (1080, 1920)

    def test_render_frame_with_image(self):
        from videoforge.core.frame_renderer import FrameRenderer
        from PIL import Image

        renderer = FrameRenderer(resolution="1080x1080")

        # Create a test image
        test_img = Image.new("RGB", (100, 100), color="red")
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            test_img.save(f.name)
            test_path = f.name

        try:
            frame = renderer.render_frame(
                image_path=test_path,
                narration="Test with image background",
                scene_index=1,
                total_scenes=5,
                mood="warm",
            )
            assert frame is not None
            assert frame.size == (1080, 1080)
        finally:
            os.unlink(test_path)

    def test_mood_colors(self):
        from videoforge.core.frame_renderer import MOOD_COLORS
        assert "neutral" in MOOD_COLORS
        assert "warm" in MOOD_COLORS
        assert "cool" in MOOD_COLORS
        for mood, colors in MOOD_COLORS.items():
            assert "bg" in colors
            assert "accent" in colors
            assert "text" in colors


class TestVideoComposer:
    """Test video composer."""

    def test_resolution_parsing(self):
        from videoforge.core.video_composer import VideoComposer
        composer = VideoComposer(fps=30, resolution="1920x1080")
        assert composer.width == 1920
        assert composer.height == 1080

    def test_check_ffmpeg(self):
        from videoforge.core.video_composer import VideoComposer
        composer = VideoComposer()
        result = composer.check_ffmpeg()
        assert isinstance(result, bool)


class TestCLI:
    """Test CLI commands."""

    def test_main_help(self):
        from videoforge.cli import main
        import click.exceptions
        try:
            runner = main.make_context("videoforge", ["--help"])
        except click.exceptions.Exit:
            pass  # --help exits, which is expected

    def test_version(self):
        from videoforge import __version__
        assert __version__ == "1.0.0"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
