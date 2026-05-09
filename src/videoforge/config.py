"""
Configuration management module for VideoForge.
Handles loading, validation, and access to all configuration settings.
"""

import os
import yaml
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from loguru import logger


@dataclass
class LLMConfig:
    """LLM (Large Language Model) configuration."""
    provider: str = "openai"  # openai, deepseek, qwen, ollama
    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    temperature: float = 0.7
    max_tokens: int = 2000


@dataclass
class TTSConfig:
    """Text-to-Speech configuration."""
    provider: str = "edge"  # edge, openai
    voice: str = "zh-CN-YunxiNeural"
    speed: float = 1.0
    pitch: float = 1.0
    # OpenAI TTS specific
    openai_api_key: str = ""
    openai_model: str = "tts-1"


@dataclass
class ImageConfig:
    """AI Image generation configuration."""
    provider: str = "openai"  # openai, none (skip image generation)
    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    model: str = "dall-e-3"
    size: str = "1024x1024"
    style: str = "vivid"
    quality: str = "standard"


@dataclass
class VideoConfig:
    """Video output configuration."""
    fps: int = 24
    resolution: str = "1080x1920"  # 1080x1920, 1080x1080, 1920x1080
    bgm_volume: float = 0.15
    bgm_path: str = ""
    transition_duration: float = 0.5
    font_path: str = ""
    font_size_title: int = 48
    font_size_body: int = 32
    text_color: str = "#FFFFFF"
    subtitle_bg_color: str = "#00000080"
    accent_color: str = "#FF6B35"


@dataclass
class PipelineConfig:
    """Pipeline execution configuration."""
    n_scenes: int = 5
    min_narration_words: int = 10
    max_narration_words: int = 30
    min_image_prompt_words: int = 20
    max_image_prompt_words: int = 60
    content_style: str = "knowledge"  # knowledge, story, emotional, tech, lifestyle
    language: str = "zh-CN"
    output_dir: str = "output"
    temp_dir: str = ".videoforge_temp"


@dataclass
class Config:
    """Main configuration container."""
    llm: LLMConfig = field(default_factory=LLMConfig)
    tts: TTSConfig = field(default_factory=TTSConfig)
    image: ImageConfig = field(default_factory=ImageConfig)
    video: VideoConfig = field(default_factory=VideoConfig)
    pipeline: PipelineConfig = field(default_factory=PipelineConfig)


def _find_config_file() -> Optional[Path]:
    """Search for config file in standard locations."""
    candidates = [
        Path("videoforge.yaml"),
        Path("videoforge.yml"),
        Path(".videoforge.yaml"),
        Path(".videoforge.yml"),
        Path.home() / ".videoforge" / "config.yaml",
        Path.home() / ".config" / "videoforge" / "config.yaml",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def _deep_update(base: dict, update: dict) -> dict:
    """Recursively update a nested dictionary."""
    result = base.copy()
    for key, value in update.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_update(result[key], value)
        else:
            result[key] = value
    return result


def load_config(config_path: Optional[str] = None, **overrides) -> Config:
    """
    Load configuration from file, environment variables, and overrides.

    Priority (highest to lowest):
    1. Explicit overrides (function parameters)
    2. Environment variables (VIDEOFORGE_*)
    3. Config file
    4. Defaults
    """
    # Load defaults from dataclass
    config_dict = {
        "llm": {
            "provider": os.getenv("VIDEOFORGE_LLM_PROVIDER", "openai"),
            "api_key": os.getenv("VIDEOFORGE_LLM_API_KEY", ""),
            "base_url": os.getenv("VIDEOFORGE_LLM_BASE_URL", "https://api.openai.com/v1"),
            "model": os.getenv("VIDEOFORGE_LLM_MODEL", "gpt-4o-mini"),
            "temperature": float(os.getenv("VIDEOFORGE_LLM_TEMPERATURE", "0.7")),
            "max_tokens": int(os.getenv("VIDEOFORGE_LLM_MAX_TOKENS", "2000")),
        },
        "tts": {
            "provider": os.getenv("VIDEOFORGE_TTS_PROVIDER", "edge"),
            "voice": os.getenv("VIDEOFORGE_TTS_VOICE", "zh-CN-YunxiNeural"),
            "speed": float(os.getenv("VIDEOFORGE_TTS_SPEED", "1.0")),
            "pitch": float(os.getenv("VIDEOFORGE_TTS_PITCH", "1.0")),
            "openai_api_key": os.getenv("VIDEOFORGE_TTS_OPENAI_API_KEY", ""),
            "openai_model": os.getenv("VIDEOFORGE_TTS_OPENAI_MODEL", "tts-1"),
        },
        "image": {
            "provider": os.getenv("VIDEOFORGE_IMAGE_PROVIDER", "openai"),
            "api_key": os.getenv("VIDEOFORGE_IMAGE_API_KEY", ""),
            "base_url": os.getenv("VIDEOFORGE_IMAGE_BASE_URL", "https://api.openai.com/v1"),
            "model": os.getenv("VIDEOFORGE_IMAGE_MODEL", "dall-e-3"),
            "size": os.getenv("VIDEOFORGE_IMAGE_SIZE", "1024x1024"),
            "style": os.getenv("VIDEOFORGE_IMAGE_STYLE", "vivid"),
            "quality": os.getenv("VIDEOFORGE_IMAGE_QUALITY", "standard"),
        },
        "video": {
            "fps": int(os.getenv("VIDEOFORGE_VIDEO_FPS", "24")),
            "resolution": os.getenv("VIDEOFORGE_VIDEO_RESOLUTION", "1080x1920"),
            "bgm_volume": float(os.getenv("VIDEOFORGE_VIDEO_BGM_VOLUME", "0.15")),
            "bgm_path": os.getenv("VIDEOFORGE_VIDEO_BGM_PATH", ""),
            "transition_duration": float(os.getenv("VIDEOFORGE_VIDEO_TRANSITION_DURATION", "0.5")),
            "font_path": os.getenv("VIDEOFORGE_VIDEO_FONT_PATH", ""),
            "font_size_title": int(os.getenv("VIDEOFORGE_VIDEO_FONT_SIZE_TITLE", "48")),
            "font_size_body": int(os.getenv("VIDEOFORGE_VIDEO_FONT_SIZE_BODY", "32")),
            "text_color": os.getenv("VIDEOFORGE_VIDEO_TEXT_COLOR", "#FFFFFF"),
            "subtitle_bg_color": os.getenv("VIDEOFORGE_VIDEO_SUBTITLE_BG_COLOR", "#00000080"),
            "accent_color": os.getenv("VIDEOFORGE_VIDEO_ACCENT_COLOR", "#FF6B35"),
        },
        "pipeline": {
            "n_scenes": int(os.getenv("VIDEOFORGE_PIPELINE_N_SCENES", "5")),
            "min_narration_words": int(os.getenv("VIDEOFORGE_PIPELINE_MIN_NARRATION_WORDS", "10")),
            "max_narration_words": int(os.getenv("VIDEOFORGE_PIPELINE_MAX_NARRATION_WORDS", "30")),
            "min_image_prompt_words": int(os.getenv("VIDEOFORGE_PIPELINE_MIN_IMAGE_PROMPT_WORDS", "20")),
            "max_image_prompt_words": int(os.getenv("VIDEOFORGE_PIPELINE_MAX_IMAGE_PROMPT_WORDS", "60")),
            "content_style": os.getenv("VIDEOFORGE_PIPELINE_CONTENT_STYLE", "knowledge"),
            "language": os.getenv("VIDEOFORGE_PIPELINE_LANGUAGE", "zh-CN"),
            "output_dir": os.getenv("VIDEOFORGE_PIPELINE_OUTPUT_DIR", "output"),
            "temp_dir": os.getenv("VIDEOFORGE_PIPELINE_TEMP_DIR", ".videoforge_temp"),
        },
    }

    # Load from config file if provided or found
    cfg_path = None
    if config_path:
        cfg_path = Path(config_path)
    else:
        cfg_path = _find_config_file()

    if cfg_path and cfg_path.exists():
        logger.info(f"Loading config from: {cfg_path}")
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                file_config = yaml.safe_load(f) or {}
            config_dict = _deep_update(config_dict, file_config)
        except Exception as e:
            logger.warning(f"Failed to load config file {cfg_path}: {e}")

    # Apply explicit overrides
    if overrides:
        for section, values in overrides.items():
            if section in config_dict and isinstance(values, dict):
                config_dict[section] = _deep_update(config_dict[section], values)

    # Build config object
    return Config(
        llm=LLMConfig(**config_dict["llm"]),
        tts=TTSConfig(**config_dict["tts"]),
        image=ImageConfig(**config_dict["image"]),
        video=VideoConfig(**config_dict["video"]),
        pipeline=PipelineConfig(**config_dict["pipeline"]),
    )


def save_example_config(output_path: str = "config.example.yaml"):
    """Save an example configuration file."""
    example = {
        "llm": {
            "provider": "openai",
            "api_key": "your-api-key-here",
            "base_url": "https://api.openai.com/v1",
            "model": "gpt-4o-mini",
            "temperature": 0.7,
            "max_tokens": 2000,
        },
        "tts": {
            "provider": "edge",
            "voice": "zh-CN-YunxiNeural",
            "speed": 1.0,
            "pitch": 1.0,
        },
        "image": {
            "provider": "openai",
            "api_key": "your-api-key-here",
            "model": "dall-e-3",
            "size": "1024x1024",
            "style": "vivid",
        },
        "video": {
            "fps": 24,
            "resolution": "1080x1920",
            "bgm_volume": 0.15,
            "accent_color": "#FF6B35",
            "text_color": "#FFFFFF",
        },
        "pipeline": {
            "n_scenes": 5,
            "content_style": "knowledge",
            "language": "zh-CN",
            "output_dir": "output",
        },
    }
    with open(output_path, "w", encoding="utf-8") as f:
        yaml.dump(example, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
    logger.info(f"Example config saved to: {output_path}")
