"""
Frame Renderer - Renders video frames using Pillow.
Creates visually appealing frames with images, text overlays, and effects.
"""

import os
import textwrap
from typing import Optional, List, Tuple
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from loguru import logger


# Color palettes for different moods
MOOD_COLORS = {
    "neutral": {"bg": (20, 20, 35), "accent": (255, 107, 53), "text": (255, 255, 255)},
    "warm": {"bg": (45, 20, 10), "accent": (255, 165, 0), "text": (255, 248, 240)},
    "cool": {"bg": (10, 20, 45), "accent": (0, 191, 255), "text": (240, 248, 255)},
    "dark": {"bg": (15, 15, 20), "accent": (147, 130, 220), "text": (230, 230, 250)},
    "bright": {"bg": (255, 250, 240), "accent": (255, 107, 53), "text": (30, 30, 30)},
    "nature": {"bg": (15, 35, 15), "accent": (76, 175, 80), "text": (240, 255, 240)},
    "dramatic": {"bg": (30, 10, 10), "accent": (220, 50, 50), "text": (255, 240, 240)},
    "calm": {"bg": (20, 30, 40), "accent": (100, 181, 246), "text": (224, 247, 250)},
}


class FrameRenderer:
    """Renders video frames with images, text overlays, and visual effects."""

    def __init__(self, resolution: str = "1080x1920",
                 accent_color: str = "#FF6B35",
                 text_color: str = "#FFFFFF",
                 font_path: str = "",
                 font_size_title: int = 48,
                 font_size_body: int = 32):
        self.width, self.height = self._parse_resolution(resolution)
        self.accent_color = self._hex_to_rgb(accent_color)
        self.text_color = self._hex_to_rgb(text_color)
        self.font_path = font_path
        self.font_size_title = font_size_title
        self.font_size_body = font_size_body

        # Cache fonts
        self._fonts = {}

    def _parse_resolution(self, res: str) -> Tuple[int, int]:
        """Parse resolution string like '1080x1920'."""
        parts = res.lower().split("x")
        return int(parts[0]), int(parts[1])

    def _hex_to_rgb(self, hex_color: str) -> Tuple[int, int, int]:
        """Convert hex color string to RGB tuple."""
        hex_color = hex_color.lstrip("#")
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

    def _get_font(self, size: int) -> ImageFont.FreeTypeFont:
        """Get font, with fallback for missing fonts."""
        if size in self._fonts:
            return self._fonts[size]

        font_candidates = [
            self.font_path if self.font_path else None,
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/System/Library/Fonts/PingFang.ttc",
            "C:\\Windows\\Fonts\\msyh.ttc",
        ]

        for font_path in font_candidates:
            if font_path and os.path.exists(font_path):
                try:
                    font = ImageFont.truetype(font_path, size)
                    self._fonts[size] = font
                    return font
                except (OSError, IOError):
                    continue

        # Fallback to default font
        font = ImageFont.load_default()
        self._fonts[size] = font
        return font

    def render_frame(self, image_path: Optional[str], narration: str,
                     scene_index: int, total_scenes: int,
                     title: str = "", mood: str = "neutral",
                     keywords: Optional[List[str]] = None) -> str:
        """
        Render a single video frame.

        Args:
            image_path: Path to the background image (optional)
            narration: Narration text to overlay
            scene_index: Current scene index (0-based)
            total_scenes: Total number of scenes
            title: Video title
            mood: Mood/theme for color scheme
            keywords: Scene keywords for display

        Returns:
            Path to the rendered frame image
        """
        # Create base frame
        frame = self._create_base_frame(image_path, mood)

        draw = ImageDraw.Draw(frame)

        # Add gradient overlay at bottom for text readability
        self._add_gradient_overlay(frame, mood)

        draw = ImageDraw.Draw(frame)

        # Add scene indicator
        self._draw_scene_indicator(draw, scene_index, total_scenes, mood)

        # Add narration text
        self._draw_narration(draw, narration, mood)

        # Add keywords if provided
        if keywords:
            self._draw_keywords(draw, keywords, mood)

        # Add VideoForge watermark
        self._draw_watermark(draw)

        return frame

    def _create_base_frame(self, image_path: Optional[str], mood: str) -> Image.Image:
        """Create the base frame with background image or gradient."""
        colors = MOOD_COLORS.get(mood, MOOD_COLORS["neutral"])

        if image_path and os.path.exists(image_path):
            try:
                img = Image.open(image_path).convert("RGB")
                # Resize to fill frame while maintaining aspect ratio
                img = self._resize_cover(img, self.width, self.height)
                # Slightly darken the image for text readability
                enhancer = ImageEnhance.Brightness(img)
                img = enhancer.enhance(0.7)
                # Add blur effect for depth
                img = img.filter(ImageFilter.GaussianBlur(radius=2))
                return img
            except Exception as e:
                logger.warning(f"Failed to load image {image_path}: {e}")

        # Create gradient background
        frame = Image.new("RGB", (self.width, self.height), colors["bg"])
        draw = ImageDraw.Draw(frame)

        # Add subtle gradient
        for y in range(self.height):
            ratio = y / self.height
            r = int(colors["bg"][0] * (1 - ratio * 0.3))
            g = int(colors["bg"][1] * (1 - ratio * 0.3))
            b = int(colors["bg"][2] * (1 - ratio * 0.3))
            draw.line([(0, y), (self.width, y)], fill=(r, g, b))

        # Add decorative accent line
        accent = colors.get("accent", self.accent_color)
        draw.rectangle([0, 0, self.width, 4], fill=accent)

        return frame

    def _resize_cover(self, img: Image.Image, target_w: int, target_h: int) -> Image.Image:
        """Resize image to cover the target dimensions (crop to fill)."""
        img_ratio = img.width / img.height
        target_ratio = target_w / target_h

        if img_ratio > target_ratio:
            # Image is wider, crop sides
            new_w = int(img.height * target_ratio)
            left = (img.width - new_w) // 2
            img = img.crop((left, 0, left + new_w, img.height))
        else:
            # Image is taller, crop top/bottom
            new_h = int(img.width / target_ratio)
            top = (img.height - new_h) // 2
            img = img.crop((0, top, img.width, top + new_h))

        return img.resize((target_w, target_h), Image.LANCZOS)

    def _add_gradient_overlay(self, frame: Image.Image, mood: str) -> None:
        """Add a gradient overlay at the bottom for text readability."""
        colors = MOOD_COLORS.get(mood, MOOD_COLORS["neutral"])
        overlay = Image.new("RGBA", (self.width, self.height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        # Bottom gradient (dark to transparent)
        gradient_height = self.height // 2
        for y in range(gradient_height):
            alpha = int(180 * (y / gradient_height))
            draw.line(
                [(0, self.height - gradient_height + y), (self.width, self.height - gradient_height + y)],
                fill=(0, 0, 0, alpha)
            )

        # Top gradient (for scene indicator)
        for y in range(120):
            alpha = int(120 * (1 - y / 120))
            draw.line([(0, y), (self.width, y)], fill=(0, 0, 0, alpha))

        frame.paste(Image.alpha_composite(frame.convert("RGBA"), overlay).convert("RGB"))

    def _draw_scene_indicator(self, draw: ImageDraw.Draw, index: int,
                              total: int, mood: str) -> None:
        """Draw scene progress indicator at the top."""
        colors = MOOD_COLORS.get(mood, MOOD_COLORS["neutral"])
        accent = colors.get("accent", self.accent_color)

        # Scene number
        font_small = self._get_font(20)
        text = f"{index + 1} / {total}"
        bbox = draw.textbbox((0, 0), text, font=font_small)
        text_w = bbox[2] - bbox[0]

        # Draw background pill
        pill_x = self.width - text_w - 40
        pill_y = 16
        draw.rounded_rectangle(
            [pill_x, pill_y, pill_x + text_w + 24, pill_y + 32],
            radius=16,
            fill=(*accent, 200) if len(accent) == 3 else accent,
        )
        draw.text((pill_x + 12, pill_y + 4), text, fill=(255, 255, 255), font=font_small)

        # Progress bar
        bar_y = 56
        bar_margin = 40
        bar_width = self.width - 2 * bar_margin
        bar_height = 3

        # Background bar
        draw.rectangle(
            [bar_margin, bar_y, bar_margin + bar_width, bar_y + bar_height],
            fill=(100, 100, 100),
        )

        # Progress fill
        progress = (index + 1) / total
        draw.rectangle(
            [bar_margin, bar_y, bar_margin + int(bar_width * progress), bar_y + bar_height],
            fill=accent,
        )

    def _draw_narration(self, draw: ImageDraw.Draw, narration: str, mood: str) -> None:
        """Draw narration text at the bottom of the frame."""
        colors = MOOD_COLORS.get(mood, MOOD_COLORS["neutral"])
        text_color = colors.get("text", self.text_color)

        font = self._get_font(self.font_size_body)

        # Wrap text to fit frame width
        max_chars = 18 if self.width <= 1080 else 24
        wrapped_lines = textwrap.wrap(narration, width=max_chars)

        # Limit to 4 lines
        wrapped_lines = wrapped_lines[:4]

        # Calculate text position (bottom area)
        line_height = self.font_size_body + 12
        total_text_height = len(wrapped_lines) * line_height
        start_y = self.height - total_text_height - 80

        # Draw text background
        max_line_width = 0
        for line in wrapped_lines:
            bbox = draw.textbbox((0, 0), line, font=font)
            line_width = bbox[2] - bbox[0]
            max_line_width = max(max_line_width, line_width)

        padding = 24
        bg_left = (self.width - max_line_width) // 2 - padding
        bg_right = (self.width + max_line_width) // 2 + padding
        bg_top = start_y - padding // 2
        bg_bottom = start_y + total_text_height + padding // 2

        draw.rounded_rectangle(
            [bg_left, bg_top, bg_right, bg_bottom],
            radius=12,
            fill=(0, 0, 0, 150),
        )

        # Draw each line
        for i, line in enumerate(wrapped_lines):
            bbox = draw.textbbox((0, 0), line, font=font)
            line_width = bbox[2] - bbox[0]
            x = (self.width - line_width) // 2
            y = start_y + i * line_height

            # Text shadow
            draw.text((x + 2, y + 2), line, fill=(0, 0, 0), font=font)
            # Main text
            draw.text((x, y), line, fill=text_color, font=font)

    def _draw_keywords(self, draw: ImageDraw.Draw, keywords: List[str], mood: str) -> None:
        """Draw keyword tags."""
        colors = MOOD_COLORS.get(mood, MOOD_COLORS["neutral"])
        accent = colors.get("accent", self.accent_color)

        font = self._get_font(18)
        x_offset = 40
        y_pos = self.height - 40

        for kw in keywords[:3]:
            text = f"#{kw}"
            bbox = draw.textbbox((0, 0), text, font=font)
            text_w = bbox[2] - bbox[0]

            draw.rounded_rectangle(
                [x_offset, y_pos, x_offset + text_w + 16, y_pos + 28],
                radius=14,
                fill=(*accent, 100) if len(accent) == 3 else accent,
            )
            draw.text((x_offset + 8, y_pos + 3), text, fill=(255, 255, 255), font=font)
            x_offset += text_w + 28

    def _draw_watermark(self, draw: ImageDraw.Draw) -> None:
        """Draw VideoForge watermark."""
        font = self._get_font(16)
        text = "VideoForge"
        bbox = draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
        draw.text((40, 16), text, fill=(150, 150, 150), font=font)
