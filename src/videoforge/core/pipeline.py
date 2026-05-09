"""
Video Pipeline - Orchestrates the complete video creation workflow.
Coordinates LLM, TTS, Image, and Video engines to produce final output.
"""

import os
import time
import tempfile
from typing import Optional, Callable
from pathlib import Path

from loguru import logger
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeElapsedColumn

from ..config import Config
from ..models import Scene, Storyboard, VideoProject
from ..engines import LLMEngine, TTSEngine, ImageEngine
from .frame_renderer import FrameRenderer
from .video_composer import VideoComposer


class VideoPipeline:
    """
    Main pipeline orchestrator for VideoForge.
    Coordinates the complete video creation workflow.
    """

    def __init__(self, config: Config):
        self.config = config
        self.project = VideoProject()

        # Initialize engines
        self.llm = LLMEngine(config.llm)
        self.tts = TTSEngine(config.tts)
        self.image = ImageEngine(config.image)
        self.renderer = FrameRenderer(
            resolution=config.video.resolution,
            accent_color=config.video.accent_color,
            text_color=config.video.text_color,
            font_path=config.video.font_path,
            font_size_title=config.video.font_size_title,
            font_size_body=config.video.font_size_body,
        )
        self.composer = VideoComposer(
            fps=config.video.fps,
            resolution=config.video.resolution,
        )

    def create_video(self, topic: str, output_path: Optional[str] = None,
                     on_progress: Optional[Callable] = None) -> VideoProject:
        """
        Create a complete video from a topic.

        Args:
            topic: Video topic/theme
            output_path: Custom output path (optional)
            on_progress: Progress callback function(stage, message, progress)

        Returns:
            VideoProject with results
        """
        start_time = time.time()

        # Setup project
        self.project.topic = topic
        self.project.resolution = self.config.video.resolution
        self.project.fps = self.config.video.fps
        self.project.status = "generating"

        # Setup directories
        output_dir = self.config.pipeline.output_dir
        temp_dir = self.config.pipeline.temp_dir
        os.makedirs(output_dir, exist_ok=True)
        os.makedirs(temp_dir, exist_ok=True)

        if not output_path:
            safe_name = "".join(c for c in topic[:30] if c.isalnum() or c in "_ -")[:30].strip()
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            output_path = os.path.join(output_dir, f"{safe_name}_{timestamp}.mp4")

        self.project.output_path = output_path

        try:
            # Stage 1: Generate storyboard
            self._report_progress(on_progress, "storyboard", "Generating storyboard...", 0)
            storyboard = self._generate_storyboard(topic)
            self.project.storyboard = storyboard
            self.project.total_scenes = len(storyboard.scenes)

            if not storyboard.scenes:
                raise RuntimeError("No scenes generated. Check your LLM configuration.")

            # Stage 2: Generate audio for each scene
            self._report_progress(on_progress, "audio", "Generating audio...", 10)
            self._generate_audio(storyboard)

            # Stage 3: Generate images for each scene
            self._report_progress(on_progress, "images", "Generating images...", 40)
            self._generate_images(storyboard)

            # Stage 4: Render frames
            self._report_progress(on_progress, "frames", "Rendering frames...", 70)
            frame_paths = self._render_frames(storyboard)

            # Stage 5: Compose video
            self._report_progress(on_progress, "composing", "Composing video...", 90)
            self._compose_video(storyboard, frame_paths, output_path)

            # Finalize
            self.project.status = "done"
            self.project.total_duration = storyboard.get_total_duration()
            self.project.file_size = os.path.getsize(output_path)

            elapsed = time.time() - start_time
            self._report_progress(on_progress, "done", f"Video created in {elapsed:.1f}s!", 100)
            logger.success(f"Video created successfully: {output_path}")

        except Exception as e:
            self.project.status = "error"
            self.project.error_message = str(e)
            logger.error(f"Video creation failed: {e}")
            raise

        return self.project

    def _report_progress(self, callback: Optional[Callable], stage: str,
                         message: str, progress: int) -> None:
        """Report progress to callback if provided."""
        if callback:
            callback(stage, message, progress)
        logger.info(f"[{progress}%] {stage}: {message}")

    def _generate_storyboard(self, topic: str) -> Storyboard:
        """Generate video storyboard using LLM."""
        result = self.llm.generate_storyboard(
            topic=topic,
            n_scenes=self.config.pipeline.n_scenes,
            style=self.config.pipeline.content_style,
            language=self.config.pipeline.language,
            min_words=self.config.pipeline.min_narration_words,
            max_words=self.config.pipeline.max_narration_words,
            min_img_words=self.config.pipeline.min_image_prompt_words,
            max_img_words=self.config.pipeline.max_image_prompt_words,
        )

        storyboard = Storyboard(
            title=result.get("title", topic),
            topic=topic,
            style=self.config.pipeline.content_style,
            language=self.config.pipeline.language,
        )

        for i, scene_data in enumerate(result.get("scenes", [])):
            scene = Scene(
                index=i,
                narration=scene_data.get("narration", ""),
                image_prompt=scene_data.get("image_prompt", ""),
                keywords=scene_data.get("keywords", []),
                mood=scene_data.get("mood", "neutral"),
            )
            storyboard.add_scene(scene)

        return storyboard

    def _generate_audio(self, storyboard: Storyboard) -> None:
        """Generate TTS audio for each scene."""
        temp_dir = self.config.pipeline.temp_dir

        for i, scene in enumerate(storyboard.scenes):
            if not scene.narration:
                logger.warning(f"Scene {i+1} has no narration, skipping TTS")
                scene.audio_duration = 2.0  # Default duration
                continue

            audio_path = os.path.join(temp_dir, f"scene_{i:03d}.mp3")
            try:
                duration = self.tts.synthesize(scene.narration, audio_path)
                scene.audio_path = audio_path
                scene.audio_duration = duration
                logger.debug(f"Scene {i+1} audio: {duration:.1f}s")
            except Exception as e:
                logger.error(f"Failed to generate audio for scene {i+1}: {e}")
                scene.audio_duration = 3.0  # Fallback

    def _generate_images(self, storyboard: Storyboard) -> None:
        """Generate AI images for each scene."""
        temp_dir = self.config.pipeline.temp_dir

        for i, scene in enumerate(storyboard.scenes):
            if not scene.image_prompt:
                logger.warning(f"Scene {i+1} has no image prompt, using placeholder")
                scene.image_path = ""
                continue

            image_path = os.path.join(temp_dir, f"scene_{i:03d}.png")
            try:
                path = self.image.generate(scene.image_prompt, image_path)
                scene.image_path = path
                logger.debug(f"Scene {i+1} image generated")
            except Exception as e:
                logger.error(f"Failed to generate image for scene {i+1}: {e}")
                scene.image_path = ""

    def _render_frames(self, storyboard: Storyboard) -> list:
        """Render video frames for each scene."""
        temp_dir = self.config.pipeline.temp_dir
        frame_paths = []

        for i, scene in enumerate(storyboard.scenes):
            frame_path = os.path.join(temp_dir, f"frame_{i:03d}.png")

            frame = self.renderer.render_frame(
                image_path=scene.image_path or None,
                narration=scene.narration,
                scene_index=i,
                total_scenes=len(storyboard.scenes),
                title=storyboard.title,
                mood=scene.mood,
                keywords=scene.keywords,
            )

            frame.save(frame_path, "PNG")
            scene.frame_path = frame_path
            frame_paths.append(frame_path)
            logger.debug(f"Scene {i+1} frame rendered")

        return frame_paths

    def _compose_video(self, storyboard: Storyboard, frame_paths: list,
                       output_path: str) -> None:
        """Compose final video from frames and audio."""
        audio_paths = [s.audio_path for s in storyboard.scenes if s.audio_path]
        audio_durations = [s.audio_duration for s in storyboard.scenes]

        # Filter to only scenes that have both frame and audio
        valid_frames = []
        valid_audios = []
        valid_durations = []

        for frame, scene in zip(frame_paths, storyboard.scenes):
            if os.path.exists(frame) and scene.audio_duration > 0:
                valid_frames.append(frame)
                valid_audios.append(scene.audio_path)
                valid_durations.append(scene.audio_duration)

        if not valid_frames:
            raise RuntimeError("No valid scenes to compose")

        self.composer.compose(
            frame_paths=valid_frames,
            audio_paths=valid_audios,
            audio_durations=valid_durations,
            output_path=output_path,
            bgm_path=self.config.video.bgm_path,
            bgm_volume=self.config.video.bgm_volume,
        )

    def create_video_with_rich_progress(self, topic: str,
                                        output_path: Optional[str] = None) -> VideoProject:
        """Create video with Rich progress bar display."""
        with Progress(
            SpinnerColumn(),
            TextColumn("[bold blue]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TimeElapsedColumn(),
            console=None,  # Use default console
        ) as progress:
            task = progress.add_task("Creating video...", total=100)

            def on_progress(stage, message, pct):
                progress.update(task, description=message, completed=pct)

            return self.create_video(topic, output_path, on_progress)
