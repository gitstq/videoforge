"""
CLI interface for VideoForge.
Provides command-line interface for video creation and management.
"""

import os
import sys
import json
import click
from pathlib import Path
from loguru import logger

from . import __version__
from .config import load_config, save_example_config, Config
from .core.pipeline import VideoPipeline
from .engines.tts_engine import TTSEngine
from .models import VideoResolution, ContentStyle


def _setup_logging(verbose: bool = False):
    """Configure logging."""
    logger.remove()
    level = "DEBUG" if verbose else "INFO"
    logger.add(sys.stderr, level=level, format=(
        "<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | "
        "<cyan>{message}</cyan>"
    ))


def _validate_config(config: Config) -> bool:
    """Validate configuration and report issues."""
    issues = []

    if not config.llm.api_key and config.llm.provider != "ollama":
        issues.append("LLM API key not set. Set VIDEOFORGE_LLM_API_KEY or configure in config file.")

    if config.image.provider == "openai" and not config.image.api_key:
        issues.append("Image API key not set. Images will use placeholder mode.")

    if issues:
        logger.warning("Configuration issues:")
        for issue in issues:
            logger.warning(f"  - {issue}")
        return False

    return True


@click.group()
@click.version_option(version=__version__, prog_name="videoforge")
@click.option("-v", "--verbose", is_flag=True, help="Enable verbose output")
@click.option("-c", "--config", "config_path", default=None, help="Path to config file")
@click.pass_context
def main(ctx, verbose, config_path):
    """🎬 VideoForge - Lightweight AI Short Video Intelligent Creation Engine CLI"""
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose
    ctx.obj["config_path"] = config_path
    _setup_logging(verbose)


@main.command()
@click.argument("topic")
@click.option("-o", "--output", default=None, help="Output video file path")
@click.option("-n", "--scenes", default=None, type=int, help="Number of scenes")
@click.option("-s", "--style", default=None, type=click.Choice([s.value for s in ContentStyle]),
              help="Content style")
@click.option("-r", "--resolution", default=None, type=click.Choice([r.value for r in VideoResolution]),
              help="Video resolution")
@click.option("--no-image", is_flag=True, help="Skip AI image generation (use placeholders)")
@click.option("--tts-voice", default=None, help="TTS voice name")
@click.option("--bgm", default=None, help="Background music file path")
@click.pass_context
def create(ctx, topic, output, scenes, style, resolution, no_image, tts_voice, bgm):
    """Create a video from a topic. 🎬

    TOPIC: The video topic or theme to create a video about.
    """
    from rich.console import Console
    console = Console()

    console.print(f"\n[bold cyan]🎬 VideoForge v{__version__}[/bold cyan]")
    console.print(f"[yellow]Topic:[/yellow] {topic}\n")

    # Load config
    overrides = {}
    if scenes:
        overrides["pipeline"] = {"n_scenes": scenes}
    if style:
        overrides["pipeline"] = overrides.get("pipeline", {})
        overrides["pipeline"]["content_style"] = style
    if resolution:
        overrides["video"] = {"resolution": resolution}
    if no_image:
        overrides["image"] = {"provider": "none"}
    if tts_voice:
        overrides["tts"] = {"voice": tts_voice}
    if bgm:
        overrides["video"] = overrides.get("video", {})
        overrides["video"]["bgm_path"] = bgm

    config = load_config(ctx.obj["config_path"], **overrides)
    _validate_config(config)

    # Create pipeline and generate video
    pipeline = VideoPipeline(config)

    try:
        project = pipeline.create_video_with_rich_progress(topic, output)

        if project.status == "done":
            console.print(f"\n[bold green]✅ Video created successfully![/bold green]")
            console.print(f"[yellow]📁 Output:[/yellow] {project.output_path}")
            console.print(f"[yellow]⏱  Duration:[/yellow] {project.total_duration:.1f}s")
            console.print(f"[yellow]📊 Size:[/yellow] {project.file_size / 1024 / 1024:.1f} MB")
            console.print(f"[yellow]🎬 Scenes:[/yellow] {project.total_scenes}")
            console.print(f"[yellow]📐 Resolution:[/yellow] {project.resolution}")
        else:
            console.print(f"\n[bold red]❌ Video creation failed:[/bold red] {project.error_message}")
            sys.exit(1)

    except KeyboardInterrupt:
        console.print("\n[yellow]⚠ Video creation cancelled by user[/yellow]")
        sys.exit(130)
    except Exception as e:
        console.print(f"\n[bold red]❌ Error:[/bold red] {e}")
        sys.exit(1)


@main.command()
@click.option("-l", "--language", default="", help="Filter voices by language (e.g., 'zh', 'en')")
def voices(language):
    """List available TTS voices. 🔊"""
    from rich.console import Console
    from rich.table import Table

    console = Console()
    config = load_config()

    if config.tts.provider != "edge":
        console.print("[yellow]Voice listing is only available for Edge TTS provider.[/yellow]")
        return

    console.print("[bold cyan]🔊 Available Edge TTS Voices[/bold cyan]\n")

    voice_list = TTSEngine.list_edge_voices(language)

    if not voice_list:
        console.print("[yellow]No voices found.[/yellow]")
        return

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Voice Name", style="cyan")
    table.add_column("Locale", style="green")
    table.add_column("Gender", style="yellow")

    for v in voice_list:
        table.add_row(v["name"], v["locale"], v["gender"])

    console.print(table)
    console.print(f"\n[dim]Total: {len(voice_list)} voices[/dim]")


@main.command()
def init():
    """Initialize example configuration file. ⚙️"""
    from rich.console import Console
    console = Console()

    config_file = "config.example.yaml"
    if os.path.exists(config_file):
        console.print(f"[yellow]⚠ {config_file} already exists.[/yellow]")
        if not click.confirm("Overwrite?"):
            return

    save_example_config(config_file)
    console.print(f"[green]✅ Example config saved to {config_file}[/green]")
    console.print("[dim]Copy it to 'videoforge.yaml' and fill in your API keys.[/dim]")


@main.command()
def check():
    """Check system dependencies and configuration. 🔍"""
    from rich.console import Console
    console = Console()

    console.print("[bold cyan]🔍 VideoForge System Check[/bold cyan]\n")

    # Check Python version
    py_version = sys.version_info
    console.print(f"  Python: {'[green]✅[/green]' if py_version >= (3, 9) else '[red]❌[/red]'} {py_version.major}.{py_version.minor}.{py_version.micro}")

    # Check ffmpeg
    import subprocess
    try:
        result = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            version_line = result.stdout.split("\n")[0]
            console.print(f"  ffmpeg: [green]✅[/green] {version_line}")
        else:
            console.print("  ffmpeg: [red]❌[/red] Not working properly")
    except FileNotFoundError:
        console.print("  ffmpeg: [red]❌[/red] Not installed. Install from https://ffmpeg.org")
    except Exception:
        console.print("  ffmpeg: [yellow]⚠[/yellow] Check failed")

    # Check Pillow
    try:
        from PIL import Image
        console.print(f"  Pillow: [green]✅[/green] {Image.__version__}")
    except ImportError:
        console.print("  Pillow: [red]❌[/red] Not installed. Run: pip install Pillow")

    # Check Rich
    try:
        import rich
        from importlib.metadata import version
        console.print(f"  Rich: [green]✅[/green] {version('rich')}")
    except ImportError:
        console.print("  Rich: [red]❌[/red] Not installed. Run: pip install rich")

    # Check OpenAI
    try:
        import openai
        console.print(f"  OpenAI: [green]✅[/green] {openai.__version__}")
    except ImportError:
        console.print("  OpenAI: [red]❌[/red] Not installed. Run: pip install openai")

    # Check Edge TTS
    try:
        import edge_tts
        console.print(f"  edge-tts: [green]✅[/green] Installed")
    except ImportError:
        console.print("  edge-tts: [yellow]⚠[/yellow] Not installed (optional, for free TTS). Run: pip install edge-tts")

    # Check config
    config = load_config()
    console.print("\n[bold]Configuration:[/bold]")
    console.print(f"  LLM Provider: [cyan]{config.llm.provider}[/cyan]")
    console.print(f"  LLM Model: [cyan]{config.llm.model}[/cyan]")
    console.print(f"  LLM API Key: {'[green]✅ Set[/green]' if config.llm.api_key else '[red]❌ Not set[/red]'}")
    console.print(f"  TTS Provider: [cyan]{config.tts.provider}[/cyan]")
    console.print(f"  Image Provider: [cyan]{config.image.provider}[/cyan]")
    console.print(f"  Resolution: [cyan]{config.video.resolution}[/cyan]")
    console.print(f"  Output Dir: [cyan]{config.pipeline.output_dir}[/cyan]")

    console.print()


@main.command()
@click.argument("input_file", type=click.Path(exists=True))
@click.option("-o", "--output", default=None, help="Output video file path")
@click.option("-r", "--resolution", default=None, type=click.Choice([r.value for r in VideoResolution]),
              help="Video resolution")
@click.pass_context
def from_script(ctx, input_file, output, resolution):
    """Create video from a pre-written script file. 📝

    INPUT_FILE: Path to a JSON script file with scenes.
    """
    from rich.console import Console
    console = Console()

    with open(input_file, "r", encoding="utf-8") as f:
        script = json.load(f)

    topic = script.get("title", "Custom Script")
    console.print(f"\n[bold cyan]📝 Creating video from script:[/bold cyan] {topic}\n")

    overrides = {}
    if resolution:
        overrides["video"] = {"resolution": resolution}

    config = load_config(ctx.obj["config_path"], **overrides)
    _validate_config(config)

    pipeline = VideoPipeline(config)

    # Override storyboard with script data
    try:
        from .models import Storyboard, Scene
        storyboard = Storyboard(
            title=script.get("title", "Custom"),
            topic=topic,
            style=config.pipeline.content_style,
            language=config.pipeline.language,
        )
        for i, scene_data in enumerate(script.get("scenes", [])):
            scene = Scene(
                index=i,
                narration=scene_data.get("narration", ""),
                image_prompt=scene_data.get("image_prompt", ""),
                keywords=scene_data.get("keywords", []),
                mood=scene_data.get("mood", "neutral"),
            )
            storyboard.add_scene(scene)

        pipeline.project.storyboard = storyboard
        pipeline.project.topic = topic
        pipeline.project.status = "generating"
        pipeline.project.resolution = config.video.resolution
        pipeline.project.fps = config.video.fps

        if not output:
            safe_name = "".join(c for c in topic[:30] if c.isalnum() or c in "_ -")[:30].strip()
            timestamp = __import__("time").strftime("%Y%m%d_%H%M%S")
            output = os.path.join(config.pipeline.output_dir, f"{safe_name}_{timestamp}.mp4")

        pipeline.project.output_path = output

        # Generate audio
        pipeline._generate_audio(storyboard)
        # Generate images
        pipeline._generate_images(storyboard)
        # Render frames
        frame_paths = pipeline._render_frames(storyboard)
        # Compose
        pipeline._compose_video(storyboard, frame_paths, output)

        pipeline.project.status = "done"
        pipeline.project.total_duration = storyboard.get_total_duration()
        pipeline.project.file_size = os.path.getsize(output)

        console.print(f"\n[bold green]✅ Video created successfully![/bold green]")
        console.print(f"[yellow]📁 Output:[/yellow] {output}")

    except Exception as e:
        console.print(f"\n[bold red]❌ Error:[/bold red] {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
