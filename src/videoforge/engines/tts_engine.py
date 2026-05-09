"""
TTS Engine - Text-to-Speech engine with multiple backend support.
Supports Edge TTS (free) and OpenAI TTS.
"""

import os
import tempfile
from typing import Optional
from pathlib import Path

from loguru import logger

from ..config import TTSConfig


class TTSEngine:
    """Text-to-Speech engine with pluggable backends."""

    def __init__(self, config: TTSConfig):
        self.config = config
        self._edge_tts = None
        self._openai_client = None

    def _get_edge_tts(self):
        """Lazy import edge-tts."""
        if self._edge_tts is None:
            try:
                import edge_tts
                self._edge_tts = edge_tts
            except ImportError:
                raise ImportError(
                    "edge-tts is not installed. Install it with: pip install edge-tts"
                )
        return self._edge_tts

    def _get_openai_client(self):
        """Lazy initialize OpenAI client for TTS."""
        if self._openai_client is None:
            from openai import OpenAI
            self._openai_client = OpenAI(api_key=self.config.openai_api_key)
        return self._openai_client

    def synthesize(self, text: str, output_path: str) -> float:
        """
        Synthesize text to speech and save to file.

        Args:
            text: Text to synthesize
            output_path: Path to save the audio file

        Returns:
            Duration of the generated audio in seconds
        """
        if self.config.provider == "edge":
            return self._synthesize_edge(text, output_path)
        elif self.config.provider == "openai":
            return self._synthesize_openai(text, output_path)
        else:
            raise ValueError(f"Unsupported TTS provider: {self.config.provider}")

    def _synthesize_edge(self, text: str, output_path: str) -> float:
        """Synthesize using Edge TTS (free, no API key needed)."""
        edge_tts = self._get_edge_tts()

        logger.info(f"Synthesizing with Edge TTS (voice={self.config.voice})...")

        communicate = edge_tts.Communicate(
            text=text,
            voice=self.config.voice,
            rate=f"{self.config.speed:+.0%}" if self.config.speed != 1.0 else "+0%",
            pitch=f"{self.config.pitch:+.0%}Hz" if self.config.pitch != 1.0 else "+0Hz",
        )

        # Save to temp file first, then get duration
        temp_path = output_path + ".tmp.mp3"
        communicate.save(temp_path)

        # Get duration
        duration = self._get_audio_duration(temp_path)

        # Rename to final path
        os.rename(temp_path, output_path)

        logger.success(f"Audio saved: {output_path} ({duration:.1f}s)")
        return duration

    def _synthesize_openai(self, text: str, output_path: str) -> float:
        """Synthesize using OpenAI TTS API."""
        client = self._get_openai_client()

        logger.info(f"Synthesizing with OpenAI TTS (model={self.config.openai_model})...")

        response = client.audio.speech.create(
            model=self.config.openai_model,
            voice=self.config.voice if self.config.provider == "openai" else "alloy",
            input=text,
        )

        response.stream_to_file(output_path)
        duration = self._get_audio_duration(output_path)

        logger.success(f"Audio saved: {output_path} ({duration:.1f}s)")
        return duration

    def _get_audio_duration(self, file_path: str) -> float:
        """Get audio file duration using ffprobe or a fallback method."""
        try:
            import subprocess
            result = subprocess.run(
                ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
                 "-of", "default=noprint_wrappers=1:nokey=1", file_path],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                return float(result.stdout.strip())
        except (FileNotFoundError, subprocess.TimeoutExpired, ValueError):
            pass

        # Fallback: estimate duration based on text length and speech rate
        # Average Chinese speech rate: ~4 characters per second
        # Average English speech rate: ~3 words per second
        try:
            file_size = os.path.getsize(file_path)
            # MP3 at 128kbps: ~16KB per second
            estimated = file_size / 16000
            logger.debug(f"Estimated audio duration: {estimated:.1f}s (file size: {file_size} bytes)")
            return max(estimated, 1.0)
        except OSError:
            return 3.0  # Default fallback

    @staticmethod
    def list_edge_voices(language: str = "") -> list:
        """List available Edge TTS voices, optionally filtered by language."""
        try:
            import edge_tts
            import asyncio

            async def _list():
                voices = await edge_tts.list_voices()
                if language:
                    voices = [v for v in voices if v["Locale"].startswith(language)]
                return [
                    {
                        "name": v["ShortName"],
                        "locale": v["Locale"],
                        "gender": v["Gender"],
                    }
                    for v in voices
                ]

            return asyncio.run(_list())
        except ImportError:
            logger.error("edge-tts is not installed")
            return []
