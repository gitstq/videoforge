"""
Video Composer - Combines frames and audio into final video using ffmpeg.
"""

import os
import subprocess
import tempfile
from typing import Optional, List
from pathlib import Path

from loguru import logger


class VideoComposer:
    """Composes video frames and audio tracks into a final MP4 video."""

    def __init__(self, fps: int = 24, resolution: str = "1080x1920"):
        self.fps = fps
        self.width, self.height = self._parse_resolution(resolution)

    def _parse_resolution(self, res: str):
        parts = res.lower().split("x")
        return int(parts[0]), int(parts[1])

    def check_ffmpeg(self) -> bool:
        """Check if ffmpeg is available."""
        try:
            result = subprocess.run(
                ["ffmpeg", "-version"],
                capture_output=True, text=True, timeout=5
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False

    def compose(self, frame_paths: List[str], audio_paths: List[str],
                audio_durations: List[float],
                output_path: str,
                bgm_path: str = "",
                bgm_volume: float = 0.15,
                transition_duration: float = 0.5) -> str:
        """
        Compose frames and audio into a video.

        Args:
            frame_paths: List of frame image paths (one per scene)
            audio_paths: List of audio file paths (one per scene)
            audio_durations: List of audio durations in seconds
            output_path: Output video file path
            bgm_path: Optional background music file path
            bgm_volume: Background music volume (0.0 - 1.0)
            transition_duration: Duration of cross-fade transitions

        Returns:
            Path to the output video file
        """
        if not self.check_ffmpeg():
            raise RuntimeError(
                "ffmpeg is not installed or not in PATH. "
                "Install it from https://ffmpeg.org/download.html"
            )

        logger.info(f"Composing video: {len(frame_paths)} scenes, {sum(audio_durations):.1f}s total")

        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

        # Step 1: Create individual scene videos
        scene_videos = []
        for i, (frame, audio, duration) in enumerate(zip(frame_paths, audio_paths, audio_durations)):
            scene_path = os.path.join(tempfile.gettempdir(), f"videoforge_scene_{i}.mp4")
            self._create_scene_video(frame, audio, duration, scene_path)
            scene_videos.append(scene_path)
            logger.debug(f"Scene {i+1} video created: {duration:.1f}s")

        # Step 2: Concatenate all scene videos
        concat_path = os.path.join(tempfile.gettempdir(), "videoforge_concat.mp4")
        self._concat_videos(scene_videos, concat_path)

        # Step 3: Add background music if provided
        if bgm_path and os.path.exists(bgm_path):
            self._add_bgm(concat_path, bgm_path, output_path, bgm_volume)
            os.remove(concat_path)
        else:
            os.rename(concat_path, output_path)

        # Cleanup temp scene videos
        for sv in scene_videos:
            try:
                os.remove(sv)
            except OSError:
                pass

        file_size = os.path.getsize(output_path)
        logger.success(f"Video composed: {output_path} ({file_size / 1024 / 1024:.1f} MB)")
        return output_path

    def _create_scene_video(self, frame_path: str, audio_path: str,
                           duration: float, output_path: str) -> None:
        """Create a single scene video from frame + audio."""
        # Add 0.5s padding to audio duration for natural pacing
        total_duration = duration + 0.5

        cmd = [
            "ffmpeg", "-y",
            "-loop", "1",
            "-i", frame_path,
            "-i", audio_path,
            "-c:v", "libx264",
            "-tune", "stillimage",
            "-c:a", "aac",
            "-b:a", "192k",
            "-ar", "44100",
            "-pix_fmt", "yuv420p",
            "-t", str(total_duration),
            "-vf", f"scale={self.width}:{self.height}:force_original_aspect_ratio=decrease,pad={self.width}:{self.height}:(ow-iw)/2:(oh-ih)/2",
            "-shortest",
            output_path,
        ]

        self._run_ffmpeg(cmd)

    def _concat_videos(self, video_paths: List[str], output_path: str) -> None:
        """Concatenate multiple video files."""
        # Create concat file list
        list_path = os.path.join(tempfile.gettempdir(), "videoforge_concat_list.txt")
        with open(list_path, "w") as f:
            for vp in video_paths:
                f.write(f"file '{vp}'\n")

        cmd = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", list_path,
            "-c:v", "libx264",
            "-c:a", "aac",
            "-b:a", "192k",
            "-pix_fmt", "yuv420p",
            output_path,
        ]

        self._run_ffmpeg(cmd)

        try:
            os.remove(list_path)
        except OSError:
            pass

    def _add_bgm(self, video_path: str, bgm_path: str,
                 output_path: str, volume: float) -> None:
        """Add background music to video."""
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", bgm_path,
            "-filter_complex",
            f"[1:a]volume={volume},aloop=loop=-1:size=18446744073709551615[bgm];"
            f"[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]",
            "-map", "0:v",
            "-map", "[aout]",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            output_path,
        ]

        self._run_ffmpeg(cmd)

    def _run_ffmpeg(self, cmd: List[str]) -> None:
        """Run ffmpeg command with error handling."""
        logger.debug(f"Running: {' '.join(cmd)}")
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,
            )
            if result.returncode != 0:
                logger.error(f"ffmpeg error: {result.stderr[-500:]}")
                raise RuntimeError(f"ffmpeg failed with code {result.returncode}")
        except subprocess.TimeoutExpired:
            raise RuntimeError("ffmpeg command timed out")
        except FileNotFoundError:
            raise RuntimeError("ffmpeg is not installed")
