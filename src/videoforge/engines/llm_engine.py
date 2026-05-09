"""
LLM Engine - Handles all interactions with Large Language Models.
Supports OpenAI-compatible APIs (OpenAI, DeepSeek, Qwen, Ollama, etc.).
"""

import json
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

from loguru import logger
from openai import OpenAI

from ..config import LLMConfig


# Prompt templates for different content styles
CONTENT_PROMPTS = {
    "knowledge": {
        "zh-CN": (
            "你是一位专业的知识科普视频脚本编剧。请根据以下主题创作一个短视频脚本。\n"
            "要求：\n"
            "1. 内容准确、有趣、通俗易懂\n"
            "2. 每个分镜的解说词控制在{min_words}-{max_words}字之间\n"
            "3. 每个分镜附带一个英文图像生成提示词（描述该分镜的视觉画面）\n"
            "4. 图像提示词控制在{min_img_words}-{max_img_words}个英文单词之间\n"
            "5. 共{n_scenes}个分镜\n"
            "6. 严格按JSON格式输出\n\n"
            "主题：{topic}\n\n"
            "请输出如下JSON格式：\n"
            '{{"title": "视频标题", "scenes": ['
            '{{"narration": "解说词", "image_prompt": "English image description", "keywords": ["关键词"], "mood": "mood"}}'
            ']}}'
        ),
        "en-US": (
            "You are a professional educational video scriptwriter. Create a short video script about the given topic.\n"
            "Requirements:\n"
            "1. Content should be accurate, engaging, and easy to understand\n"
            "2. Each scene narration should be {min_words}-{max_words} words\n"
            "3. Each scene needs an English image generation prompt describing the visual\n"
            "4. Image prompts should be {min_img_words}-{max_img_words} English words\n"
            "5. Total {n_scenes} scenes\n"
            "6. Output in strict JSON format\n\n"
            "Topic: {topic}\n\n"
            "Output JSON format:\n"
            '{{"title": "Video Title", "scenes": ['
            '{{"narration": "Narration text", "image_prompt": "English image description", "keywords": ["keyword"], "mood": "mood"}}'
            ']}}'
        ),
    },
    "story": {
        "zh-CN": (
            "你是一位擅长讲故事的视频编剧。请根据以下主题创作一个引人入胜的短视频故事脚本。\n"
            "要求：\n"
            "1. 故事要有起承转合，引人入胜\n"
            "2. 每个分镜的解说词控制在{min_words}-{max_words}字之间\n"
            "3. 每个分镜附带一个英文图像生成提示词\n"
            "4. 图像提示词控制在{min_img_words}-{max_img_words}个英文单词之间\n"
            "5. 共{n_scenes}个分镜\n"
            "6. 严格按JSON格式输出\n\n"
            "主题：{topic}\n\n"
            "请输出如下JSON格式：\n"
            '{{"title": "视频标题", "scenes": ['
            '{{"narration": "解说词", "image_prompt": "English image description", "keywords": ["关键词"], "mood": "mood"}}'
            ']}}'
        ),
        "en-US": (
            "You are a master storyteller for short videos. Create an engaging story script about the given topic.\n"
            "Requirements:\n"
            "1. Story should have a clear beginning, middle, and end\n"
            "2. Each scene narration: {min_words}-{max_words} words\n"
            "3. Each scene needs an English image generation prompt\n"
            "4. Image prompts: {min_img_words}-{max_img_words} English words\n"
            "5. Total {n_scenes} scenes\n"
            "6. Output in strict JSON format\n\n"
            "Topic: {topic}\n\n"
            "Output JSON format:\n"
            '{{"title": "Video Title", "scenes": ['
            '{{"narration": "Narration text", "image_prompt": "English image description", "keywords": ["keyword"], "mood": "mood"}}'
            ']}}'
        ),
    },
    "emotional": {
        "zh-CN": (
            "你是一位情感类视频编剧。请根据以下主题创作一个触动人心的短视频脚本。\n"
            "要求：\n"
            "1. 内容要温暖感人，引发共鸣\n"
            "2. 每个分镜的解说词控制在{min_words}-{max_words}字之间\n"
            "3. 每个分镜附带一个英文图像生成提示词\n"
            "4. 图像提示词控制在{min_img_words}-{max_img_words}个英文单词之间\n"
            "5. 共{n_scenes}个分镜\n"
            "6. 严格按JSON格式输出\n\n"
            "主题：{topic}\n\n"
            "请输出如下JSON格式：\n"
            '{{"title": "视频标题", "scenes": ['
            '{{"narration": "解说词", "image_prompt": "English image description", "keywords": ["关键词"], "mood": "mood"}}'
            ']}}'
        ),
        "en-US": (
            "You are an emotional content video scriptwriter. Create a touching short video script.\n"
            "Requirements:\n"
            "1. Content should be warm and relatable\n"
            "2. Each scene narration: {min_words}-{max_words} words\n"
            "3. Each scene needs an English image generation prompt\n"
            "4. Image prompts: {min_img_words}-{max_img_words} English words\n"
            "5. Total {n_scenes} scenes\n"
            "6. Output in strict JSON format\n\n"
            "Topic: {topic}\n\n"
            "Output JSON format:\n"
            '{{"title": "Video Title", "scenes": ['
            '{{"narration": "Narration text", "image_prompt": "English image description", "keywords": ["keyword"], "mood": "mood"}}'
            ']}}'
        ),
    },
    "tech": {
        "zh-CN": (
            "你是一位科技领域视频编剧。请根据以下主题创作一个专业且易懂的科技短视频脚本。\n"
            "要求：\n"
            "1. 内容专业准确，同时通俗易懂\n"
            "2. 每个分镜的解说词控制在{min_words}-{max_words}字之间\n"
            "3. 每个分镜附带一个英文图像生成提示词\n"
            "4. 图像提示词控制在{min_img_words}-{max_img_words}个英文单词之间\n"
            "5. 共{n_scenes}个分镜\n"
            "6. 严格按JSON格式输出\n\n"
            "主题：{topic}\n\n"
            "请输出如下JSON格式：\n"
            '{{"title": "视频标题", "scenes": ['
            '{{"narration": "解说词", "image_prompt": "English image description", "keywords": ["关键词"], "mood": "mood"}}'
            ']}}'
        ),
        "en-US": (
            "You are a tech-focused video scriptwriter. Create a professional yet accessible tech video script.\n"
            "Requirements:\n"
            "1. Content should be technically accurate and accessible\n"
            "2. Each scene narration: {min_words}-{max_words} words\n"
            "3. Each scene needs an English image generation prompt\n"
            "4. Image prompts: {min_img_words}-{max_img_words} English words\n"
            "5. Total {n_scenes} scenes\n"
            "6. Output in strict JSON format\n\n"
            "Topic: {topic}\n\n"
            "Output JSON format:\n"
            '{{"title": "Video Title", "scenes": ['
            '{{"narration": "Narration text", "image_prompt": "English image description", "keywords": ["keyword"], "mood": "mood"}}'
            ']}}'
        ),
    },
    "lifestyle": {
        "zh-CN": (
            "你是一位生活方式类视频编剧。请根据以下主题创作一个轻松有趣的短视频脚本。\n"
            "要求：\n"
            "1. 内容贴近生活，实用有趣\n"
            "2. 每个分镜的解说词控制在{min_words}-{max_words}字之间\n"
            "3. 每个分镜附带一个英文图像生成提示词\n"
            "4. 图像提示词控制在{min_img_words}-{max_img_words}个英文单词之间\n"
            "5. 共{n_scenes}个分镜\n"
            "6. 严格按JSON格式输出\n\n"
            "主题：{topic}\n\n"
            "请输出如下JSON格式：\n"
            '{{"title": "视频标题", "scenes": ['
            '{{"narration": "解说词", "image_prompt": "English image description", "keywords": ["关键词"], "mood": "mood"}}'
            ']}}'
        ),
        "en-US": (
            "You are a lifestyle video scriptwriter. Create a fun and relatable lifestyle video script.\n"
            "Requirements:\n"
            "1. Content should be practical and entertaining\n"
            "2. Each scene narration: {min_words}-{max_words} words\n"
            "3. Each scene needs an English image generation prompt\n"
            "4. Image prompts: {min_img_words}-{max_img_words} English words\n"
            "5. Total {n_scenes} scenes\n"
            "6. Output in strict JSON format\n\n"
            "Topic: {topic}\n\n"
            "Output JSON format:\n"
            '{{"title": "Video Title", "scenes": ['
            '{{"narration": "Narration text", "image_prompt": "English image description", "keywords": ["keyword"], "mood": "mood"}}'
            ']}}'
        ),
    },
}


class LLMEngine:
    """LLM interaction engine supporting OpenAI-compatible APIs."""

    def __init__(self, config: LLMConfig):
        self.config = config
        self._client = None

    def _get_client(self) -> OpenAI:
        """Lazy-initialize OpenAI client."""
        if self._client is None:
            self._client = OpenAI(
                api_key=self.config.api_key,
                base_url=self.config.base_url,
            )
        return self._client

    def _get_prompt_template(self, style: str, language: str) -> str:
        """Get the appropriate prompt template for the given style and language."""
        if style in CONTENT_PROMPTS:
            if language in CONTENT_PROMPTS[style]:
                return CONTENT_PROMPTS[style][language]
            # Fallback to zh-CN
            return CONTENT_PROMPTS[style]["zh-CN"]
        # Fallback to knowledge style
        return CONTENT_PROMPTS["knowledge"].get(language, CONTENT_PROMPTS["knowledge"]["zh-CN"])

    def generate_storyboard(self, topic: str, n_scenes: int = 5,
                           style: str = "knowledge", language: str = "zh-CN",
                           min_words: int = 10, max_words: int = 30,
                           min_img_words: int = 20, max_img_words: int = 60) -> Dict[str, Any]:
        """
        Generate a video storyboard using LLM.

        Args:
            topic: The video topic/theme
            n_scenes: Number of scenes to generate
            style: Content style (knowledge, story, emotional, tech, lifestyle)
            language: Output language (zh-CN, en-US)
            min_words: Minimum narration words per scene
            max_words: Maximum narration words per scene
            min_img_words: Minimum image prompt words
            max_img_words: Maximum image prompt words

        Returns:
            Dictionary with 'title' and 'scenes' list
        """
        logger.info(f"Generating storyboard for topic: {topic} (style={style}, scenes={n_scenes})")

        template = self._get_prompt_template(style, language)
        prompt = template.format(
            topic=topic,
            n_scenes=n_scenes,
            min_words=min_words,
            max_words=max_words,
            min_img_words=min_img_words,
            max_img_words=max_img_words,
        )

        try:
            client = self._get_client()
            response = client.chat.completions.create(
                model=self.config.model,
                messages=[
                    {"role": "system", "content": "You are a professional video scriptwriter. Always respond with valid JSON only."},
                    {"role": "user", "content": prompt},
                ],
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
            )

            content = response.choices[0].message.content.strip()

            # Try to extract JSON from the response
            result = self._parse_json_response(content)
            if result:
                logger.success(f"Storyboard generated: {result.get('title', 'Untitled')} ({len(result.get('scenes', []))} scenes)")
                return result
            else:
                logger.error("Failed to parse LLM response as JSON")
                return {"title": topic, "scenes": []}

        except Exception as e:
            logger.error(f"LLM API call failed: {e}")
            raise

    def _parse_json_response(self, content: str) -> Optional[Dict[str, Any]]:
        """Parse JSON from LLM response, handling various formats."""
        # Try direct parse first
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass

        # Try to extract JSON from markdown code blocks
        import re
        json_match = re.search(r'```(?:json)?\s*\n?(.*?)\n?\s*```', content, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1).strip())
            except json.JSONDecodeError:
                pass

        # Try to find JSON object in the text
        brace_match = re.search(r'\{.*\}', content, re.DOTALL)
        if brace_match:
            try:
                return json.loads(brace_match.group(0))
            except json.JSONDecodeError:
                pass

        return None
