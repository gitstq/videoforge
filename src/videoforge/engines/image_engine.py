"""
Image Engine - AI image generation with multiple backend support.
Supports OpenAI DALL-E and placeholder/fallback modes.
"""

import os
import base64
import tempfile
from typing import Optional
from pathlib import Path

from loguru import logger

from ..config import ImageConfig


class ImageEngine:
    """AI Image generation engine with pluggable backends."""

    def __init__(self, config: ImageConfig):
        self.config = config
        self._client = None

    def _get_client(self):
        """Lazy initialize OpenAI client."""
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI(
                api_key=self.config.api_key,
                base_url=self.config.base_url,
            )
        return self._client

    def generate(self, prompt: str, output_path: str) -> str:
        """
        Generate an image from a text prompt.

        Args:
            prompt: Text description of the desired image
            output_path: Path to save the generated image

        Returns:
            Path to the saved image file
        """
        if self.config.provider == "openai":
            return self._generate_openai(prompt, output_path)
        elif self.config.provider == "none":
            return self._generate_placeholder(prompt, output_path)
        else:
            raise ValueError(f"Unsupported image provider: {self.config.provider}")

    def _generate_openai(self, prompt: str, output_path: str) -> str:
        """Generate image using OpenAI DALL-E API."""
        client = self._get_client()

        logger.info(f"Generating image with DALL-E (model={self.config.model})...")

        # Determine size based on model
        size = self.config.size
        if self.config.model == "dall-e-3" and size not in ["1024x1024", "1024x1792", "1792x1024"]:
            size = "1024x1024"

        response = client.images.generate(
            model=self.config.model,
            prompt=prompt[:4000],  # DALL-E 3 has a 4000 char limit
            size=size,
            quality=self.config.quality,
            style=self.config.style,
            n=1,
            response_format="url",
        )

        image_url = response.data[0].url

        # Download the image
        import httpx
        img_response = httpx.get(image_url, timeout=60)
        img_response.raise_for_status()

        with open(output_path, "wb") as f:
            f.write(img_response.content)

        logger.success(f"Image saved: {output_path}")
        return output_path

    def _generate_placeholder(self, prompt: str, output_path: str) -> str:
        """Generate a gradient placeholder image when no AI image service is configured."""
        logger.info("Generating placeholder image (no image provider configured)...")

        try:
            from PIL import Image, ImageDraw, ImageFont
        except ImportError:
            raise ImportError("Pillow is required for placeholder images. Install with: pip install Pillow")

        # Parse resolution
        width, height = 1080, 1920
        if "x" in output_path:
            pass  # Use default

        # Create gradient image
        img = Image.new("RGB", (width, height))
        draw = ImageDraw.Draw(img)

        # Generate a pleasant gradient based on prompt hash
        import hashlib
        hash_val = int(hashlib.md5(prompt.encode()).hexdigest()[:8], 16)

        r1, g1, b1 = (hash_val >> 16) & 0xFF, (hash_val >> 8) & 0xFF, hash_val & 0xFF
        r2, g2, b2 = 0xFF - r1, 0xFF - g1, 0xFF - b1

        for y in range(height):
            ratio = y / height
            r = int(r1 + (r2 - r1) * ratio)
            g = int(g1 + (g2 - g1) * ratio)
            b = int(b1 + (b2 - b1) * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        # Add text overlay with prompt keywords
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
        except (OSError, IOError):
            font = ImageFont.load_default()

        # Truncate prompt for display
        display_text = prompt[:80] + "..." if len(prompt) > 80 else prompt

        # Draw semi-transparent text background
        text_bbox = draw.textbbox((0, 0), display_text, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_x = (width - text_width) // 2
        text_y = height // 2

        draw.rectangle(
            [text_x - 20, text_y - 10, text_x + text_width + 20, text_y + 50],
            fill=(0, 0, 0, 128)
        )
        draw.text((text_x, text_y), display_text, fill=(255, 255, 255), font=font)

        # Add VideoForge watermark
        try:
            small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
        except (OSError, IOError):
            small_font = ImageFont.load_default()
        watermark = "VideoForge - AI Video Creator"
        wm_bbox = draw.textbbox((0, 0), watermark, font=small_font)
        wm_width = wm_bbox[2] - wm_bbox[0]
        draw.text(((width - wm_width) // 2, height - 60), watermark, fill=(200, 200, 200), font=small_font)

        img.save(output_path, "PNG")
        logger.success(f"Placeholder image saved: {output_path}")
        return output_path
