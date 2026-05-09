# 🎬 VideoForge

<p align="center">
  <strong>Lightweight AI Short Video Intelligent Creation Engine CLI</strong><br>
  轻量级AI短视频智能创作引擎
</p>

<p align="center">
  <a href="#-简体中文"><img src="https://img.shields.io/badge/简体中文-🇨🇳-red" alt="简体中文"></a>
  <a href="#-繁體中文"><img src="https://img.shields.io/badge/繁體中文-🇹🇼-orange" alt="繁體中文"></a>
  <a href="#-english"><img src="https://img.shields.io/badge/English-🇺🇸-blue" alt="English"></a>
  <br><br>
  <img src="https://img.shields.io/badge/Python-3.9+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/CLI-✅-brightgreen" alt="CLI">
  <img src="https://img.shields.io/badge/Cross_Platform-✅-brightgreen" alt="Cross Platform">
</p>

---

## 🇨🇳 简体中文

### 🎉 项目介绍

**VideoForge** 是一款轻量级的AI短视频智能创作引擎，只需输入一个主题，即可全自动完成**文案撰写 → 语音合成 → AI配图 → 视频合成**的全流程，零剪辑经验也能一键生成专业短视频。

**灵感来源**：受GitHub Trending热门AI视频项目启发，VideoForge采用完全不同的技术路线——**纯CLI工具、零ComfyUI依赖、直接API调用**，让视频创作更轻量、更灵活、更易于集成。

**差异化亮点**：
- 🚀 **CLI优先**：纯命令行工具，零GUI依赖，适合自动化和CI/CD集成
- 🔌 **零ComfyUI依赖**：无需安装ComfyUI，直接调用OpenAI/通义千问等API
- 🎨 **Pillow原生渲染**：用Python Pillow直接渲染视频帧，无需Playwright/HTML模板
- 🧩 **插件化架构**：LLM/TTS/图像后端均可独立替换
- 💰 **免费TTS方案**：内置Edge TTS支持，语音合成零成本
- 📐 **多分辨率支持**：竖屏1080×1920、方形1080×1080、横屏1920×1080

### ✨ 核心特性

- 🤖 **AI智能文案生成** — 支持知识科普、故事叙述、情感、科技、生活等多种内容风格
- 🔊 **多引擎语音合成** — 支持Edge TTS（免费）和OpenAI TTS，100+音色可选
- 🖼️ **AI图像生成** — 支持OpenAI DALL-E 3，也可使用占位符模式（零成本）
- 🎞️ **智能帧渲染** — 8种情绪配色方案，自动文字排版，关键词标签
- 🎬 **ffmpeg视频合成** — 自动拼接场景、混合音轨、添加背景音乐
- 📝 **脚本文件支持** — 可从预编写的JSON脚本直接生成视频
- 🌍 **多语言支持** — 中文、英文内容生成，双语提示词模板

### 🚀 快速开始

#### 环境要求

- **Python** >= 3.9
- **ffmpeg** >= 4.0（[下载地址](https://ffmpeg.org/download.html)）

#### 安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/VideoForge.git
cd VideoForge

# 安装依赖（含免费TTS）
pip install -e ".[tts-edge]"

# 验证安装
videoforge check
```

#### 快速使用

```bash
# 1. 初始化配置文件
videoforge init
# 编辑 videoforge.yaml，填入你的LLM API Key

# 2. 一键创建视频（使用占位图，零成本）
videoforge create "人工智能的未来发展" --no-image

# 3. 使用AI配图创建视频（需要OpenAI API Key）
videoforge create "探索深海世界" -n 5 -s knowledge -r 1080x1920

# 4. 从预编写脚本创建视频
videoforge from-script examples/ocean_wonders.json

# 5. 查看可用TTS音色
videoforge voices -l zh
```

### 📖 详细使用指南

#### 配置说明

配置文件支持YAML格式和环境变量两种方式：

```yaml
# videoforge.yaml
llm:
  provider: openai        # openai, deepseek, qwen, ollama
  api_key: "sk-xxx"       # 或设置环境变量 VIDEOFORGE_LLM_API_KEY
  model: gpt-4o-mini

tts:
  provider: edge          # edge (免费), openai
  voice: zh-CN-YunxiNeural

image:
  provider: openai        # openai, none (占位符模式)
  api_key: "sk-xxx"

video:
  resolution: "1080x1920" # 竖屏 / 1080x1080 方形 / 1920x1080 横屏
  accent_color: "#FF6B35"
```

#### CLI命令参考

| 命令 | 说明 |
|------|------|
| `videoforge create <TOPIC>` | 从主题创建视频 |
| `videoforge from-script <FILE>` | 从脚本文件创建视频 |
| `videoforge voices` | 列出可用TTS音色 |
| `videoforge init` | 初始化配置文件 |
| `videoforge check` | 检查系统依赖 |

#### create命令参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `-n, --scenes` | 分镜数量 | 5 |
| `-s, --style` | 内容风格 (knowledge/story/emotional/tech/lifestyle) | knowledge |
| `-r, --resolution` | 视频分辨率 | 1080x1920 |
| `--no-image` | 跳过AI生图（使用占位符） | false |
| `--tts-voice` | TTS音色名称 | zh-CN-YunxiNeural |
| `--bgm` | 背景音乐文件路径 | 无 |
| `-o, --output` | 输出文件路径 | auto |

#### 费用方案

| 方案 | LLM | 图像 | TTS | 费用 |
|------|-----|------|-----|------|
| 🆓 完全免费 | Ollama本地 | 占位符 | Edge TTS | 0元 |
| 💰 低成本 | 通义千问 | 占位符 | Edge TTS | 极低 |
| 🚀 完整体验 | GPT-4o | DALL-E 3 | Edge TTS | 中等 |

### 💡 设计思路与迭代规划

**设计理念**：VideoForge追求"最小依赖、最大灵活"。不同于需要ComfyUI等重量级依赖的方案，VideoForge通过直接API调用和Pillow渲染，实现了真正的轻量级视频创作。

**技术选型原因**：
- **Pillow** 替代 Playwright：无需浏览器引擎，帧渲染更轻量
- **Edge TTS** 作为默认TTS：免费、高质量、100+音色
- **ffmpeg** 作为视频引擎：成熟稳定、跨平台、功能强大
- **Click + Rich** 作为CLI框架：美观的终端输出和进度显示

**后续迭代计划**：
- [ ] Web UI界面（可选组件）
- [ ] 更多图像生成后端（Stable Diffusion、Flux）
- [ ] 视频模板自定义系统
- [ ] 批量视频生成
- [ ] 数字人口播支持
- [ ] 插件市场

### 🤝 贡献指南

欢迎贡献！请遵循以下步骤：

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'feat: add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

提交规范：`feat:` / `fix:` / `docs:` / `refactor:` / `test:` / `chore:`

### 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

---

## 🇹🇼 繁體中文

### 🎉 專案介紹

**VideoForge** 是一款輕量級的AI短視頻智慧創作引擎，只需輸入一個主題，即可全自動完成**文案撰寫 → 語音合成 → AI配圖 → 視頻合成**的全流程，零剪輯經驗也能一鍵生成專業短視頻。

**靈感來源**：受 GitHub Trending 熱門 AI 視頻專案啟發，VideoForge 採用完全不同的技術路線——**純 CLI 工具、零 ComfyUI 依賴、直接 API 呼叫**，讓視頻創作更輕量、更靈活、更易於整合。

**差異化亮點**：
- 🚀 **CLI 優先**：純命令列工具，零 GUI 依賴，適合自動化和 CI/CD 整合
- 🔌 **零 ComfyUI 依賴**：無需安裝 ComfyUI，直接呼叫 OpenAI/通義千問等 API
- 🎨 **Pillow 原生渲染**：用 Python Pillow 直接渲染視頻幀，無需 Playwright/HTML 模板
- 🧩 **插件化架構**：LLM/TTS/圖像後端均可獨立替換
- 💰 **免費 TTS 方案**：內建 Edge TTS 支援，語音合成零成本
- 📐 **多解析度支援**：直立 1080×1920、方形 1080×1080、橫向 1920×1080

### ✨ 核心特性

- 🤖 **AI 智慧文案生成** — 支援知識科普、故事敘述、情感、科技、生活等多種內容風格
- 🔊 **多引擎語音合成** — 支援 Edge TTS（免費）和 OpenAI TTS，100+ 音色可選
- 🖼️ **AI 圖像生成** — 支援 OpenAI DALL-E 3，也可使用佔位符模式（零成本）
- 🎞️ **智慧幀渲染** — 8 種情緒配色方案，自動文字排版，關鍵字標籤
- 🎬 **ffmpeg 視頻合成** — 自動拼接場景、混合音軌、添加背景音樂
- 📝 **腳本檔案支援** — 可從預編寫的 JSON 腳本直接生成視頻
- 🌍 **多語言支援** — 中文、英文內容生成，雙語提示詞模板

### 🚀 快速開始

#### 環境需求

- **Python** >= 3.9
- **ffmpeg** >= 4.0（[下載地址](https://ffmpeg.org/download.html)）

#### 安裝

```bash
# 克隆倉庫
git clone https://github.com/gitstq/VideoForge.git
cd VideoForge

# 安裝依賴（含免費 TTS）
pip install -e ".[tts-edge]"

# 驗證安裝
videoforge check
```

#### 快速使用

```bash
# 1. 初始化設定檔
videoforge init
# 編輯 videoforge.yaml，填入你的 LLM API Key

# 2. 一鍵建立視頻（使用佔位圖，零成本）
videoforge create "人工智能的未來發展" --no-image

# 3. 使用 AI 配圖建立視頻（需要 OpenAI API Key）
videoforge create "探索深海世界" -n 5 -s knowledge -r 1080x1920

# 4. 從預編寫腳本建立視頻
videoforge from-script examples/ocean_wonders.json

# 5. 查看可用 TTS 音色
videoforge voices -l zh
```

### 📖 詳細使用指南

#### 設定說明

設定檔支援 YAML 格式和環境變數兩種方式：

```yaml
# videoforge.yaml
llm:
  provider: openai        # openai, deepseek, qwen, ollama
  api_key: "sk-xxx"       # 或設定環境變數 VIDEOFORGE_LLM_API_KEY
  model: gpt-4o-mini

tts:
  provider: edge          # edge (免費), openai
  voice: zh-CN-YunxiNeural

image:
  provider: openai        # openai, none (佔位符模式)
  api_key: "sk-xxx"

video:
  resolution: "1080x1920" # 直立 / 1080x1080 方形 / 1920x1080 橫向
  accent_color: "#FF6B35"
```

#### CLI 命令參考

| 命令 | 說明 |
|------|------|
| `videoforge create <TOPIC>` | 從主題建立視頻 |
| `videoforge from-script <FILE>` | 從腳本檔案建立視頻 |
| `videoforge voices` | 列出可用 TTS 音色 |
| `videoforge init` | 初始化設定檔 |
| `videoforge check` | 檢查系統依賴 |

#### 費用方案

| 方案 | LLM | 圖像 | TTS | 費用 |
|------|-----|------|-----|------|
| 🆓 完全免費 | Ollama 本地 | 佔位符 | Edge TTS | 0 元 |
| 💰 低成本 | 通義千問 | 佔位符 | Edge TTS | 極低 |
| 🚀 完整體驗 | GPT-4o | DALL-E 3 | Edge TTS | 中等 |

### 💡 設計思路與迭代規劃

**設計理念**：VideoForge 追求「最小依賴、最大靈活」。不同於需要 ComfyUI 等重量級依賴的方案，VideoForge 透過直接 API 呼叫和 Pillow 渲染，實現了真正的輕量級視頻創作。

**後續迭代計畫**：
- [ ] Web UI 介面（可選元件）
- [ ] 更多圖像生成後端（Stable Diffusion、Flux）
- [ ] 視頻模板自訂系統
- [ ] 批量視頻生成
- [ ] 數位人口播支援
- [ ] 插件市場

### 🤝 貢獻指南

歡迎貢獻！請遵循以下步驟：

1. Fork 本倉庫
2. 建立特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交變更 (`git commit -m 'feat: add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 建立 Pull Request

### 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源。

---

## 🇺🇸 English

### 🎉 Introduction

**VideoForge** is a lightweight AI-powered short video creation engine. Simply input a topic, and it automatically handles the entire pipeline: **scriptwriting → text-to-speech → AI image generation → video composition**. Create professional short videos with a single command — no video editing experience required.

**Inspiration**: Inspired by trending AI video projects on GitHub, VideoForge takes a fundamentally different approach — **pure CLI tool, zero ComfyUI dependency, direct API calls** — making video creation lighter, more flexible, and easier to integrate.

**Differentiation Highlights**:
- 🚀 **CLI-First**: Pure command-line tool with zero GUI dependencies, ideal for automation and CI/CD
- 🔌 **Zero ComfyUI Dependency**: No need to install ComfyUI; directly calls OpenAI/Qwen and other APIs
- 🎨 **Native Pillow Rendering**: Renders video frames with Python Pillow — no Playwright or HTML templates needed
- 🧩 **Plugin Architecture**: LLM/TTS/Image backends are all independently replaceable
- 💰 **Free TTS**: Built-in Edge TTS support for zero-cost voice synthesis
- 📐 **Multi-Resolution**: Portrait 1080×1920, Square 1080×1080, Landscape 1920×1080

### ✨ Core Features

- 🤖 **AI Script Generation** — Supports knowledge, storytelling, emotional, tech, and lifestyle content styles
- 🔊 **Multi-Engine TTS** — Edge TTS (free) and OpenAI TTS with 100+ voices available
- 🖼️ **AI Image Generation** — OpenAI DALL-E 3 support, or placeholder mode (zero cost)
- 🎞️ **Smart Frame Rendering** — 8 mood-based color schemes, auto text layout, keyword tags
- 🎬 **ffmpeg Video Composition** — Auto scene concatenation, audio mixing, background music
- 📝 **Script File Support** — Create videos from pre-written JSON scripts
- 🌍 **Multi-Language** — Chinese and English content generation with bilingual prompt templates

### 🚀 Quick Start

#### Prerequisites

- **Python** >= 3.9
- **ffmpeg** >= 4.0 ([Download](https://ffmpeg.org/download.html))

#### Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/VideoForge.git
cd VideoForge

# Install dependencies (with free TTS)
pip install -e ".[tts-edge]"

# Verify installation
videoforge check
```

#### Quick Usage

```bash
# 1. Initialize configuration
videoforge init
# Edit videoforge.yaml and add your LLM API key

# 2. Create video with placeholder images (zero cost)
videoforge create "The Future of Artificial Intelligence" --no-image

# 3. Create video with AI-generated images (requires OpenAI API key)
videoforge create "Exploring the Deep Sea" -n 5 -s knowledge -r 1080x1920

# 4. Create video from a pre-written script
videoforge from-script examples/ocean_wonders.json

# 5. List available TTS voices
videoforge voices -l en
```

### 📖 Detailed Guide

#### Configuration

Configuration supports both YAML files and environment variables:

```yaml
# videoforge.yaml
llm:
  provider: openai        # openai, deepseek, qwen, ollama
  api_key: "sk-xxx"       # Or set env: VIDEOFORGE_LLM_API_KEY
  model: gpt-4o-mini

tts:
  provider: edge          # edge (free), openai
  voice: zh-CN-YunxiNeural

image:
  provider: openai        # openai, none (placeholder mode)
  api_key: "sk-xxx"

video:
  resolution: "1080x1920" # portrait / 1080x1080 square / 1920x1080 landscape
  accent_color: "#FF6B35"
```

#### CLI Commands

| Command | Description |
|---------|-------------|
| `videoforge create <TOPIC>` | Create video from a topic |
| `videoforge from-script <FILE>` | Create video from a script file |
| `videoforge voices` | List available TTS voices |
| `videoforge init` | Initialize configuration file |
| `videoforge check` | Check system dependencies |

#### create Command Options

| Option | Description | Default |
|--------|-------------|---------|
| `-n, --scenes` | Number of scenes | 5 |
| `-s, --style` | Content style (knowledge/story/emotional/tech/lifestyle) | knowledge |
| `-r, --resolution` | Video resolution | 1080x1920 |
| `--no-image` | Skip AI image generation (use placeholders) | false |
| `--tts-voice` | TTS voice name | zh-CN-YunxiNeural |
| `--bgm` | Background music file path | none |
| `-o, --output` | Output file path | auto |

#### Cost Plans

| Plan | LLM | Images | TTS | Cost |
|------|-----|--------|-----|------|
| 🆓 Free | Ollama (local) | Placeholders | Edge TTS | $0 |
| 💰 Budget | Qwen | Placeholders | Edge TTS | Very Low |
| 🚀 Full | GPT-4o | DALL-E 3 | Edge TTS | Medium |

### 💡 Design Philosophy & Roadmap

**Design Philosophy**: VideoForge pursues "minimum dependencies, maximum flexibility." Unlike solutions requiring heavy dependencies like ComfyUI, VideoForge achieves truly lightweight video creation through direct API calls and Pillow rendering.

**Technology Choices**:
- **Pillow** over Playwright: No browser engine needed, lighter frame rendering
- **Edge TTS** as default: Free, high quality, 100+ voices
- **ffmpeg** for video: Mature, stable, cross-platform, powerful
- **Click + Rich** for CLI: Beautiful terminal output and progress display

**Roadmap**:
- [ ] Web UI (optional component)
- [ ] More image backends (Stable Diffusion, Flux)
- [ ] Custom video template system
- [ ] Batch video generation
- [ ] Digital avatar narration
- [ ] Plugin marketplace

### 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork this repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'feat: add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Create a Pull Request

Commit convention: `feat:` / `fix:` / `docs:` / `refactor:` / `test:` / `chore:`

### 📄 License

This project is licensed under the [MIT License](LICENSE).
