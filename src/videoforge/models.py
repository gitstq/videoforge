"""
Data models for VideoForge storyboard and media elements.
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum


class ContentStyle(str, Enum):
    """Video content style categories."""
    KNOWLEDGE = "knowledge"
    STORY = "story"
    EMOTIONAL = "emotional"
    TECH = "tech"
    LIFESTYLE = "lifestyle"
    HISTORY = "history"
    HUMOR = "humor"
    MOTIVATIONAL = "motivational"


class VideoResolution(str, Enum):
    """Supported video resolutions."""
    PORTRAIT = "1080x1920"
    SQUARE = "1080x1080"
    LANDSCAPE = "1920x1080"


@dataclass
class Scene:
    """A single scene in the video storyboard."""
    index: int
    narration: str = ""
    image_prompt: str = ""
    image_url: str = ""
    image_path: str = ""
    audio_path: str = ""
    audio_duration: float = 0.0
    frame_path: str = ""
    keywords: List[str] = field(default_factory=list)
    mood: str = "neutral"


@dataclass
class Storyboard:
    """Complete video storyboard with all scenes."""
    title: str = ""
    topic: str = ""
    style: str = "knowledge"
    language: str = "zh-CN"
    scenes: List[Scene] = field(default_factory=list)
    bgm_suggestion: str = ""
    total_duration: float = 0.0

    def add_scene(self, scene: Scene) -> None:
        """Add a scene to the storyboard."""
        self.scenes.append(scene)

    def get_total_duration(self) -> float:
        """Calculate total duration from all scene audio durations."""
        return sum(s.audio_duration for s in self.scenes if s.audio_duration > 0)


@dataclass
class VideoProject:
    """Complete video project metadata."""
    topic: str = ""
    storyboard: Optional[Storyboard] = None
    output_path: str = ""
    resolution: str = "1080x1920"
    fps: int = 24
    status: str = "initialized"  # initialized, generating, composing, done, error
    error_message: str = ""

    # Statistics
    total_scenes: int = 0
    total_duration: float = 0.0
    file_size: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Serialize project to dictionary."""
        return {
            "topic": self.topic,
            "resolution": self.resolution,
            "fps": self.fps,
            "status": self.status,
            "total_scenes": self.total_scenes,
            "total_duration": self.total_duration,
            "file_size": self.file_size,
            "output_path": self.output_path,
            "error_message": self.error_message,
        }
