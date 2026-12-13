"""Aurelora AI presentation-style video creator with polished slides and AI narration."""
import hashlib
import io
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from PIL import Image, ImageDraw, ImageFont, ImageOps

from modules.history import add_message, get_active_conversation
from modules.canva_integration import (
    CanvaError, create_presentation, handle_oauth_callback,
    is_configured as canva_is_configured, start_oauth,
)
from modules.slide_library import get_relevant_learning_sources, render_library_panel

ALLOWED_DURATIONS = tuple(range(30, 61))
WIDTH, HEIGHT = 1280, 720
VIDEO_ENGINE_VERSION = "2026.12.13-canva-github-v5"


def _font(size, bold=False):
    candidates = []
    if os.name == "nt":
        candidates.extend([
            r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        ])
    candidates.extend([
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ])
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            pass
    return ImageFont.load_default()


def _wrap(draw, text, font, max_width):
    lines, current = [], ""
    for word in str(text).split():
        candidate = (current + " " + word).strip()
        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


def _make_slide(title, caption, position, total, video_title="Aurelora AI", visual=None, sources=None):
    """Create varied, polished 16:9 slides with an editorial presentation system."""
    image = Image.new("RGB", (WIDTH, HEIGHT), "#081426")
    draw = ImageDraw.Draw(image, "RGBA")

    # Atmospheric background and consistent brand frame.
    for y in range(HEIGHT):
        t = y / HEIGHT
        draw.line((0, y, WIDTH, y),
                  fill=(int(6 + 8*t), int(14 + 12*t), int(31 + 20*t), 255))
    draw.ellipse((850, -430, 1510, 240), fill=(113, 78, 220, 42))
    draw.ellipse((-350, 470, 420, 1120), fill=(17, 190, 166, 24))
    draw.rectangle((0, 0, 8, HEIGHT), fill=(86, 224, 194, 255))
    draw.rounded_rectangle((34, 26, 1246, 694), radius=28,
                           outline=(194, 218, 247, 42), width=2)

    # Header.
    draw.ellipse((67, 48, 106, 87), fill=(86, 224, 194, 255))
    draw.ellipse((78, 59, 95, 76), fill=(7, 22, 39, 255))
    draw.text((122, 47), "AURELORA", font=_font(21, True),
              fill=(249, 251, 255, 255))
    draw.text((123, 74), "LEARNING STUDIO", font=_font(10, True),
              fill=(139, 164, 195, 255))
    deck_label = str(video_title).strip().upper()[:42]
    draw.text((440, 60), deck_label, font=_font(12, True),
              fill=(168, 188, 216, 255))
    counter = f"{position:02d} / {total:02d}"
    draw.rounded_rectangle((1090, 45, 1198, 91), radius=18,
                           fill=(255, 255, 255, 14),
                           outline=(210, 228, 250, 45), width=1)
    bbox = draw.textbbox((0, 0), counter, font=_font(14, True))
    draw.text((1144 - (bbox[2]-bbox[0])/2, 60), counter,
              font=_font(14, True), fill=(235, 243, 255, 255))

    # Select a different composition for each scene, rather than repeating
    # the same two-column card on every page.
    layout = (position - 1) % 5
    accent = (86, 224, 194, 255)
    pale = (242, 247, 255, 255)
    muted = (190, 207, 230, 255)

    def draw_heading(x, y, max_width, max_lines=3, size=58, color=pale):
        local_size = size
        font = _font(local_size, True)
        lines = _wrap(draw, title, font, max_width)
        while len(lines) > max_lines and local_size > 38:
            local_size -= 3
            font = _font(local_size, True)
            lines = _wrap(draw, title, font, max_width)
        y0 = y
        for line in lines[:max_lines]:
            draw.text((x, y0), line, font=font, fill=color)
            y0 += local_size + 10
        return y0

    def draw_caption(x, y, max_width, size=24, max_lines=4):
        font = _font(size)
        lines = _wrap(draw, caption, font, max_width)[:max_lines]
        for line in lines:
            draw.text((x, y), line, font=font, fill=muted)
            y += size + 13
        return y

    def draw_art(x, y, w, h):
        # A generated image fills the art panel; vector fallback remains crisp.
        draw.rounded_rectangle((x, y, x+w, y+h), radius=26,
                               fill=(20, 43, 72, 255),
                               outline=(136, 180, 224, 62), width=2)
        if visual is not None:
            try:
                fitted = ImageOps.fit(visual.convert("RGB"), (w, h),
                                      method=Image.Resampling.LANCZOS)
                mask = Image.new("L", (w, h), 0)
                ImageDraw.Draw(mask).rounded_rectangle((0, 0, w-1, h-1),
                                                        radius=25, fill=255)
                image.paste(fitted, (x, y), mask)
                return
            except Exception:
                pass
        # Topic-aware vector illustration.
        key = (title + " " + caption).lower()
        cx, cy = x + w//2, y + h//2
        if any(word in key for word in ("safe", "protect", "shield", "cyber", "privacy", "secure")):
            draw.ellipse((cx-112, cy-112, cx+112, cy+112),
                         fill=(56, 207, 177, 24), outline=(94, 231, 196, 110), width=3)
            pts = [(cx, cy-122), (cx+96, cy-78), (cx+82, cy+38),
                   (cx, cy+130), (cx-82, cy+38), (cx-96, cy-78)]
            draw.polygon(pts, fill=(77, 216, 186, 255))
            draw.line((cx-48, cy+2, cx-8, cy+43, cx+58, cy-36),
                      fill=(7, 43, 59, 255), width=16)
        elif any(word in key for word in ("talk", "communicat", "kind", "bully", "chat", "friend")):
            draw.rounded_rectangle((cx-145, cy-92, cx+105, cy+26), radius=30,
                                   fill=(82, 222, 194, 255))
            draw.polygon([(cx-90, cy+18), (cx-125, cy+58), (cx-43, cy+24)],
                         fill=(82, 222, 194, 255))
            for yy in (cy-52, cy-22, cy+8):
                draw.rounded_rectangle((cx-100, yy, cx+62, yy+7), radius=4,
                                       fill=(12, 61, 74, 220))
            draw.rounded_rectangle((cx-30, cy+52, cx+150, cy+128), radius=24,
                                   fill=(145, 128, 244, 250))
        elif any(word in key for word in ("heart", "emotion", "feel", "wellbeing", "kindness")):
            draw.ellipse((cx-100, cy-48, cx+4, cy+56), fill=(246, 112, 150, 255))
            draw.ellipse((cx-4, cy-48, cx+100, cy+56), fill=(246, 112, 150, 255))
            draw.polygon([(cx-98, cy+8), (cx+98, cy+8), (cx, cy+148)],
                         fill=(246, 112, 150, 255))
        else:
            draw.ellipse((cx-145, cy-145, cx+145, cy+145),
                         fill=(73, 203, 180, 18), outline=(98, 224, 204, 60), width=2)
            draw.rounded_rectangle((cx-120, cy-100, cx+95, cy+80), radius=25,
                                   fill=(63, 211, 185, 255))
            draw.rounded_rectangle((cx-82, cy-133, cx+132, cy+47), radius=25,
                                   fill=(135, 121, 239, 255))
            draw.rounded_rectangle((cx-44, cy-166, cx+170, cy+14), radius=25,
                                   fill=(243, 248, 255, 255))
            draw.rounded_rectangle((cx-12, cy-123, cx+130, cy-111), radius=6,
                                   fill=(34, 68, 108, 255))
            draw.rounded_rectangle((cx-12, cy-88, cx+110, cy-80), radius=4,
                                   fill=(132, 153, 183, 230))
            draw.rounded_rectangle((cx-12, cy-58, cx+120, cy-50), radius=4,
                                   fill=(132, 153, 183, 230))

    # Layout 1: editorial split with large typography and hero art.
    if layout == 0:
        draw.rounded_rectangle((58, 124, 1222, 624), radius=28,
                               fill=(12, 27, 49, 235),
                               outline=(177, 208, 241, 35), width=1)
        draw.rounded_rectangle((92, 164, 290, 202), radius=18,
                               fill=(39, 191, 165, 34),
                               outline=(91, 231, 196, 110), width=1)
        draw.text((111, 174), f"KEY IDEA  {position:02d}",
                  font=_font(13, True), fill=(153, 248, 222, 255))
        draw_heading(100, 245, 500, size=58)
        draw.rounded_rectangle((101, 445, 196, 451), radius=3, fill=accent)
        draw_caption(101, 474, 500, size=23)
        draw_art(690, 158, 480, 430)

    # Layout 2: full-bleed visual with an editorial text overlay panel.
    elif layout == 1:
        draw_art(650, 132, 548, 486)
        draw.rounded_rectangle((86, 160, 735, 566), radius=28,
                               fill=(8, 20, 38, 238),
                               outline=(185, 215, 245, 42), width=1)
        draw.text((124, 197), "THE BIG PICTURE",
                  font=_font(14, True), fill=accent)
        draw_heading(122, 250, 535, size=64)
        draw.rounded_rectangle((124, 455, 220, 461), radius=3, fill=accent)
        draw_caption(124, 484, 520, size=22)

    # Layout 3: bold statement slide with oversized typographic hierarchy.
    elif layout == 2:
        draw.text((94, 150), f"{position:02d}",
                  font=_font(170, True), fill=(255, 255, 255, 15))
        draw.text((112, 190), "REMEMBER THIS",
                  font=_font(15, True), fill=accent)
        draw_heading(105, 250, 780, max_lines=3, size=72)
        draw.rounded_rectangle((108, 500, 230, 507), radius=3, fill=accent)
        draw_caption(108, 530, 770, size=24, max_lines=3)
        draw.ellipse((925, 180, 1160, 415), fill=(75, 215, 188, 20),
                     outline=(86, 224, 194, 85), width=3)
        draw.ellipse((970, 225, 1115, 370), fill=(135, 121, 239, 210))
        draw.ellipse((1014, 269, 1071, 326), fill=(243, 248, 255, 255))

    # Layout 4: process / journey with a visual progression.
    elif layout == 3:
        draw.text((100, 150), "A SIMPLE WAY FORWARD",
                  font=_font(14, True), fill=accent)
        draw_heading(98, 194, 930, max_lines=2, size=57)
        draw_caption(102, 330, 990, size=21, max_lines=2)
        labels = ["NOTICE", "UNDERSTAND", "TAKE ACTION"]
        xs = [150, 520, 890]
        for j, (label, x) in enumerate(zip(labels, xs), start=1):
            draw.ellipse((x, 445, x+74, 519),
                         fill=(86, 224, 194, 34),
                         outline=(86, 224, 194, 190), width=2)
            num = str(j)
            nb = draw.textbbox((0, 0), num, font=_font(27, True))
            draw.text((x+37-(nb[2]-nb[0])/2, 465), num,
                      font=_font(27, True), fill=pale)
            draw.text((x-16, 535), label, font=_font(13, True), fill=muted)
            if j < 3:
                draw.line((x+82, 482, x+285, 482),
                          fill=(86, 224, 194, 125), width=3)
                draw.polygon([(x+285, 482), (x+270, 473), (x+270, 491)],
                             fill=(86, 224, 194, 180))

    # Layout 5: image-led showcase with compact caption and visual.
    else:
        draw_art(90, 138, 690, 470)
        draw.rounded_rectangle((815, 160, 1186, 584), radius=25,
                               fill=(15, 32, 56, 238),
                               outline=(177, 208, 241, 45), width=1)
        draw.text((850, 198), f"INSIGHT  {position:02d}",
                  font=_font(14, True), fill=accent)
        draw_heading(848, 255, 300, max_lines=4, size=48)
        draw.rounded_rectangle((850, 455, 930, 461), radius=3, fill=accent)
        draw_caption(850, 484, 290, size=20, max_lines=4)

    # Footer and progress bar.
    if sources:
        attribution = "Learning references: " + " · ".join(
            source.get("attribution", source.get("title", "")) for source in sources
        )
        draw.text((76, 620), attribution[:180], font=_font(9),
                  fill=(139, 166, 197, 255))
    draw.text((76, 646), "LEARN  /  REFLECT  /  GROW",
              font=_font(12, True), fill=(139, 166, 197, 255))
    draw.text((1000, 646), "AURELORA AI  •  LEARNING STUDIO",
              font=_font(11, True), fill=(139, 166, 197, 255))
    draw.rounded_rectangle((76, 670, 1204, 676), radius=3,
                           fill=(255, 255, 255, 28))
    progress_width = int(1128 * position / max(total, 1))
    draw.rounded_rectangle((76, 670, 76 + progress_width, 676), radius=3,
                           fill=accent)
    return image

def _validate_plan(raw_data, duration):
    if not isinstance(raw_data, dict):
        raise ValueError("The AI did not return a valid script. Please try again.")
    expected = 4 + (duration - 30) // 15
    scenes = raw_data.get("scenes")
    if not isinstance(scenes, list) or len(scenes) < 3:
        raise ValueError("The script needs at least three scenes. Please generate it again.")
    clean = []
    for item in scenes[:expected]:
        if not isinstance(item, dict):
            continue
        heading = str(item.get("heading", "")).strip()[:90]
        caption = str(item.get("caption", "")).strip()[:220]
        narration = str(item.get("narration", "")).strip()[:600]
        if heading and caption and narration:
            clean.append({"heading": heading, "caption": caption, "narration": narration})
    if len(clean) < 3:
        raise ValueError("The script was incomplete. Please generate it again.")
    return {
        "title": str(raw_data.get("title") or "Aurelora AI Explainer").strip()[:100],
        "scenes": clean,
    }


def _render_mp4(
    plan, duration, generate_presentation_image=None, slide_images=None,
    canva_video=None, generate_speech_audio=None
):
    """Build the narrated MP4, preferring the actual Canva presentation export."""
    try:
        import imageio_ffmpeg
    except ImportError as exc:
        raise RuntimeError("The video encoder package is missing. Install imageio-ffmpeg and redeploy.") from exc

    scenes = plan["scenes"]
    narration = " ".join(scene["narration"].strip() for scene in scenes)
    spoken_seconds = max(1, len(narration.split())) / 2.35
    actual_duration = max(float(duration), spoken_seconds + 2.0)

    with tempfile.TemporaryDirectory(prefix="aurelora_video_") as folder:
        work = Path(folder)
        output = work / "aurelora_video.mp4"
        audio_path = work / "narration.mp3"
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

        audio_path = None
        audio_errors = []
        if generate_speech_audio is not None:
            try:
                audio_bytes = generate_speech_audio(narration)
                if not audio_bytes:
                    raise RuntimeError("Gemini returned an empty narration file.")
                audio_path = work / "narration.wav"
                audio_path.write_bytes(audio_bytes)
            except Exception as exc:
                audio_errors.append(f"Gemini voice: {str(exc)[:260]}")

        # Edge TTS remains a secondary provider. If both providers are unavailable,
        # continue with a silent MP4 rather than failing the whole presentation.
        if audio_path is None:
            try:
                import edge_tts
                import asyncio

                async def create_narration():
                    speech = edge_tts.Communicate(narration, "en-US-AriaNeural")
                    await speech.save(str(work / "narration.mp3"))

                asyncio.run(create_narration())
                audio_path = work / "narration.mp3"
            except Exception as exc:
                audio_errors.append(f"Backup voice: {str(exc)[:260]}")

        # Preferred path: use Canva's own MP4 export, preserving its real layouts,
        # fonts, imagery, graphic elements, transitions and animations.
        canva_error = None
        if canva_video:
            try:
                canva_video_path = work / "canva_presentation.mp4"
                canva_video_path.write_bytes(canva_video)
                probe = subprocess.run(
                    [ffmpeg, "-hide_banner", "-i", str(canva_video_path)],
                    capture_output=True, text=True, timeout=30,
                )
                probe_text = (probe.stderr or "") + (probe.stdout or "")
                match = re.search(
                    r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)",
                    probe_text,
                )
                if not match:
                    raise RuntimeError("Could not read the duration of Canva's exported MP4.")
                source_duration = (
                    int(match.group(1)) * 3600
                    + int(match.group(2)) * 60
                    + float(match.group(3))
                )
                if source_duration <= 0:
                    raise RuntimeError("Canva's exported MP4 has no playable duration.")
                speed_ratio = actual_duration / source_duration
                if audio_path:
                    mux_command = [
                        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                        "-i", str(canva_video_path), "-i", str(audio_path),
                        "-map", "0:v:0", "-map", "1:a:0",
                        "-vf",
                        f"setpts={speed_ratio:.8f}*PTS,fps=24,"
                        "scale=1280:720:force_original_aspect_ratio=decrease,"
                        "pad=1280:720:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                        "-c:a", "aac", "-b:a", "128k", "-af", "apad",
                        "-t", str(actual_duration), "-movflags", "+faststart",
                        str(output),
                    ]
                else:
                    mux_command = [
                        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                        "-i", str(canva_video_path), "-map", "0:v:0", "-an",
                        "-vf",
                        f"setpts={speed_ratio:.8f}*PTS,fps=24,"
                        "scale=1280:720:force_original_aspect_ratio=decrease,"
                        "pad=1280:720:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                        "-t", str(actual_duration), "-movflags", "+faststart",
                        str(output),
                    ]
                result = subprocess.run(
                    mux_command, capture_output=True, text=True, timeout=300
                )
                if result.returncode or not output.exists() or output.stat().st_size < 5000:
                    detail = (result.stderr or result.stdout or "FFmpeg could not combine the Canva video and narration.")[-900:]
                    raise RuntimeError(detail)
                if audio_path:
                    return output.read_bytes(), "Canva presentation MP4", None
                warning = "Narration could not be generated, so this MP4 has no voice-over. " + " | ".join(audio_errors)
                return output.read_bytes(), "Canva presentation MP4 (silent)", warning
            except Exception as exc:
                canva_error = f"Canva's MP4 export could not be combined with narration: {str(exc)[:260]}"

        # Secondary Canva path: render every exported Canva page as a frame.
        # Use all exported pages even if Canva generated a different page count
        # from the requested scene count; never silently switch to old Aurelora
        # slides just because the counts differ.
        frame_count = len(slide_images) if slide_images else len(scenes)
        slides = []
        for i in range(frame_count):
            scene_index = min(
                len(scenes) - 1,
                int(i * len(scenes) / max(frame_count, 1)),
            )
            scene = scenes[scene_index]
            slide_path = work / f"scene_{i + 1:02d}.png"
            if slide_images:
                with Image.open(io.BytesIO(slide_images[i])) as canva_slide:
                    frame = ImageOps.fit(
                        canva_slide.convert("RGB"), (WIDTH, HEIGHT),
                        method=Image.Resampling.LANCZOS,
                    )
                    if i == frame_count - 1 and plan.get("sources"):
                        attribution = "Learning references: " + " · ".join(
                            item.get("attribution", item.get("title", ""))
                            for item in plan["sources"]
                        )
                        credit_draw = ImageDraw.Draw(frame, "RGBA")
                        credit_draw.rectangle((0, 610, WIDTH, 645), fill=(8, 20, 38, 225))
                        credit_draw.text((76, 620), attribution[:180], font=_font(10),
                                         fill=(205, 220, 239, 255))
                    frame.save(slide_path, "PNG", optimize=True)
            else:
                visual = None
                if generate_presentation_image is not None:
                    try:
                        image_prompt = (
                            "Create a polished, premium educational presentation illustration. "
                            "No text, no letters, no watermarks, no logos. "
                            "Use a cohesive modern editorial 3D/2.5D illustration style, "
                            "cinematic soft lighting, refined depth, tasteful colors, clean composition. "
                            f"Overall presentation topic: {plan.get('title', 'Aurelora AI')}. "
                            f"This slide's idea: {scene['heading']}. Supporting context: {scene['caption']}. "
                            "Show one clear visual metaphor that explains this exact slide idea. "
                            "Keep the main subject centered and leave breathing room around it."
                        )
                        visual = generate_presentation_image(image_prompt)
                    except Exception:
                        visual = None
                _make_slide(
                    scene["heading"], scene["caption"], i + 1, frame_count,
                    plan.get("title", "Aurelora AI"), visual=visual,
                    sources=(plan.get("sources") if i == frame_count - 1 else None),
                ).save(slide_path, "PNG", optimize=True)
            slides.append(slide_path)

        concat_file = work / "slides.txt"
        each_duration = actual_duration / len(slides)
        entries = []
        for path in slides:
            escaped = path.as_posix()
            entries.extend([f"file '{escaped}'", f"duration {each_duration:.4f}"])
        last = slides[-1].as_posix()
        entries.append(f"file '{last}'")
        concat_file.write_text("\n".join(entries), encoding="utf-8")

        silent_video = work / "slides_silent.mp4"
        video_command = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_file),
            "-vf", "fps=24,scale=1280:720,format=yuv420p",
            "-t", str(actual_duration), "-an", "-c:v", "libx264",
            "-preset", "veryfast", "-crf", "24", "-movflags", "+faststart", str(silent_video),
        ]
        result = subprocess.run(video_command, capture_output=True, text=True, timeout=240)
        if result.returncode or not silent_video.exists():
            detail = (result.stderr or result.stdout or "FFmpeg could not render the slides.")[-1600:]
            raise RuntimeError(f"Slide rendering failed: {detail}")

        if audio_path:
            audio_command = [
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(silent_video), "-i", str(audio_path),
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
                "-af", "apad", "-t", str(actual_duration),
                "-movflags", "+faststart", str(output),
            ]
            result = subprocess.run(audio_command, capture_output=True, text=True, timeout=240)
            if result.returncode or not output.exists() or output.stat().st_size < 5000:
                audio_errors.append((result.stderr or result.stdout or "Could not mux narration.")[-900:])
                audio_path = None
        if audio_path:
            render_source = "Canva slide exports" if slide_images else "Aurelora slide renderer"
        else:
            output.write_bytes(silent_video.read_bytes())
            render_source = "Canva slide exports (silent)" if slide_images else "Aurelora slide renderer (silent)"
        warnings = [item for item in [canva_error, "Narration unavailable: " + " | ".join(audio_errors) if not audio_path and audio_errors else None] if item]
        return output.read_bytes(), render_source, " | ".join(warnings) or None

def _render_fallback_pptx(plan, generate_presentation_image=None):
    """Create a genuinely editable PowerPoint with native text, shapes and scene artwork."""
    try:
        from pptx import Presentation
        from pptx.dml.color import RGBColor
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
        from pptx.util import Inches, Pt
    except ImportError as exc:
        raise RuntimeError("PowerPoint export package is missing. Install python-pptx.") from exc

    presentation = Presentation()
    presentation.slide_width = Inches(13.333)
    presentation.slide_height = Inches(7.5)
    blank = presentation.slide_layouts[6]
    navy = RGBColor(8, 20, 38)
    panel = RGBColor(17, 37, 63)
    white = RGBColor(246, 249, 255)
    muted = RGBColor(187, 204, 228)
    teal = RGBColor(86, 224, 194)
    purple = RGBColor(135, 121, 239)

    def shape(slide, kind, x, y, w, h, fill, transparency=0, line=None):
        item = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
        item.fill.solid()
        item.fill.fore_color.rgb = fill
        if transparency:
            item.fill.transparency = transparency
        if line:
            item.line.color.rgb = line
            item.line.width = Pt(1)
        else:
            item.line.fill.background()
        return item

    def text(slide, value, x, y, w, h, size, color, bold=False,
             font="Aptos Display", align=None):
        box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        frame = box.text_frame
        frame.clear()
        frame.word_wrap = True
        frame.margin_left = Inches(0.02)
        frame.margin_right = Inches(0.02)
        frame.margin_top = Inches(0.02)
        frame.margin_bottom = Inches(0.02)
        frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = frame.paragraphs[0]
        p.text = str(value)
        p.font.name = font
        p.font.size = Pt(size)
        p.font.bold = bold
        p.font.color.rgb = color
        if align is not None:
            p.alignment = align
        return box

    for index, scene in enumerate(plan["scenes"], start=1):
        slide = presentation.slides.add_slide(blank)
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = navy
        shape(slide, MSO_SHAPE.RECTANGLE, 0, 0, 0.08, 7.5, teal)
        shape(slide, MSO_SHAPE.OVAL, 9.4, -2.2, 5.3, 4.2, purple, 78)
        shape(slide, MSO_SHAPE.OVAL, -2.3, 5.5, 5.2, 3.0, teal, 88)
        shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 0.35, 0.28, 12.6, 6.95,
              navy, 0, RGBColor(44, 65, 91))

        shape(slide, MSO_SHAPE.OVAL, 0.7, 0.53, 0.38, 0.38, teal)
        shape(slide, MSO_SHAPE.OVAL, 0.81, 0.64, 0.16, 0.16, navy)
        text(slide, "AURELORA", 1.22, 0.48, 1.5, 0.25, 13, white, True)
        text(slide, "LEARNING STUDIO", 1.23, 0.75, 1.7, 0.18, 7, muted, True)
        text(slide, plan.get("title", "AURELORA AI").upper()[:44],
             4.0, 0.53, 4.8, 0.28, 9, muted, True, align=PP_ALIGN.CENTER)
        shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 11.42, 0.48, 1.08, 0.44,
              panel, 0, RGBColor(54, 78, 106))
        text(slide, f"{index:02d} / {len(plan['scenes']):02d}",
             11.48, 0.52, 0.96, 0.32, 9, white, True, align=PP_ALIGN.CENTER)

        # Five distinct slide compositions; every text element remains editable.
        layout = (index - 1) % 5
        visual = None
        if generate_presentation_image is not None:
            try:
                prompt = (
                    "Premium editorial 3D educational presentation illustration, no text, "
                    "no letters, no logos, no watermark. Cinematic soft lighting, refined depth, "
                    "clean art direction and a clear single visual metaphor. "
                    f"Topic: {plan.get('title', 'Aurelora AI')}. "
                    f"Slide idea: {scene['heading']}. Context: {scene['caption']}."
                )
                visual = generate_presentation_image(prompt)
            except Exception:
                visual = None

        if layout in (0, 1):
            # Editorial split: large editable headline and a large visual canvas.
            shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 0.75, 1.35, 11.85, 5.15, panel)
            text(slide, "KEY IDEA", 1.05, 1.68, 1.6, 0.32, 10, teal, True)
            text(slide, scene["heading"], 1.02, 2.15, 5.05, 1.55,
                 30 if layout == 0 else 27, white, True)
            shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 1.05, 3.95, 0.95, 0.06, teal)
            text(slide, scene["caption"], 1.05, 4.25, 4.95, 1.15, 17, muted)
            vx, vy, vw, vh = 6.55, 1.68, 5.55, 4.45
        elif layout == 2:
            # Statement slide: oversized editable title, no repetitive card grid.
            text(slide, f"{index:02d}", 0.9, 1.3, 2.0, 1.6, 88,
                 RGBColor(42, 62, 87), True)
            text(slide, "REMEMBER THIS", 1.15, 2.0, 3.0, 0.35, 11, teal, True)
            text(slide, scene["heading"], 1.12, 2.55, 8.2, 1.45, 38, white, True)
            shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 1.15, 4.25, 1.0, 0.06, teal)
            text(slide, scene["caption"], 1.15, 4.55, 8.0, 1.0, 19, muted)
            vx, vy, vw, vh = 9.55, 2.0, 2.5, 2.7
        elif layout == 3:
            # Three-step journey with editable labels and connecting arrows.
            text(slide, "A SIMPLE WAY FORWARD", 1.0, 1.45, 4.0, 0.35, 11, teal, True)
            text(slide, scene["heading"], 1.0, 1.9, 10.8, 0.95, 32, white, True)
            text(slide, scene["caption"], 1.0, 2.95, 10.7, 0.7, 17, muted)
            labels = ("NOTICE", "UNDERSTAND", "TAKE ACTION")
            for j, (label, x) in enumerate(zip(labels, (1.35, 5.2, 9.05)), start=1):
                shape(slide, MSO_SHAPE.OVAL, x, 4.35, 0.72, 0.72, teal, 8)
                text(slide, str(j), x+0.08, 4.47, 0.56, 0.42, 18, navy, True,
                     align=PP_ALIGN.CENTER)
                text(slide, label, x-0.25, 5.22, 1.25, 0.32, 9, muted, True,
                     align=PP_ALIGN.CENTER)
                if j < 3:
                    shape(slide, MSO_SHAPE.RECTANGLE, x+0.9, 4.68, 2.0, 0.025, teal)
            vx = vy = vw = vh = None
        else:
            # Image-led layout with editable title/caption sidebar.
            vx, vy, vw, vh = 0.85, 1.55, 7.0, 4.8
            shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 8.15, 1.55, 4.0, 4.8, panel)
            text(slide, f"INSIGHT {index:02d}", 8.55, 1.95, 2.5, 0.35, 10, teal, True)
            text(slide, scene["heading"], 8.55, 2.55, 3.15, 1.6, 26, white, True)
            shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 8.55, 4.45, 0.75, 0.06, teal)
            text(slide, scene["caption"], 8.55, 4.78, 3.1, 1.15, 15, muted)

        if visual is not None and vx is not None:
            try:
                img_stream = io.BytesIO()
                visual.convert("RGB").save(img_stream, format="PNG")
                img_stream.seek(0)
                slide.shapes.add_picture(img_stream, Inches(vx), Inches(vy),
                                         width=Inches(vw), height=Inches(vh))
            except Exception:
                visual = None
        if vx is not None and visual is None:
            # Clean, editable abstract illustration fallback.
            shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, vx, vy, vw, vh, panel,
                  0, RGBColor(52, 81, 111))
            shape(slide, MSO_SHAPE.OVAL, vx+vw*0.28, vy+vh*0.12,
                  vw*0.44, vh*0.72, teal, 78, teal)
            shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, vx+vw*0.33, vy+vh*0.30,
                  vw*0.42, vh*0.35, purple, 5)
            text(slide, "IDEA  →  INSIGHT", vx+0.25, vy+vh-0.55,
                 vw-0.5, 0.28, 10, white, True, align=PP_ALIGN.CENTER)

        # Retain source credits on the final editable slide.
        if index == len(plan["scenes"]) and plan.get("sources"):
            source_credit = "Learning references: " + " · ".join(
                item.get("attribution", item.get("title", "")) for item in plan["sources"]
            )
            text(slide, source_credit[:180], 0.82, 6.23, 11.8, 0.20, 6, muted)

        # Footer progress track and subtle brand line.
        shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 0.78, 6.95, 11.8, 0.045,
              RGBColor(43, 61, 83))
        shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 0.78, 6.95,
              11.8 * index / max(1, len(plan["scenes"])), 0.045, teal)
        text(slide, "LEARN  /  REFLECT  /  GROW", 0.78, 6.58, 3.5, 0.2,
             8, muted, True)
        text(slide, "AURELORA AI", 10.8, 6.58, 1.7, 0.2, 8, muted, True,
             align=PP_ALIGN.RIGHT)

    # Make extracted GitHub teaching material visible in the downloadable PPTX.
    for reference in [item for item in plan.get("reference_slides", []) if item.get("title")][:3]:
        points = [str(point).strip() for point in reference.get("points", []) if str(point).strip()][:4]
        if not points:
            continue
        slide = presentation.slides.add_slide(blank)
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = navy
        shape(slide, MSO_SHAPE.RECTANGLE, 0, 0, 0.08, 7.5, teal)
        text(slide, "GITHUB LEARNING REFERENCE", 0.85, 0.62, 6.0, 0.3, 10, teal, True)
        text(slide, str(reference.get("title", "Learning reference"))[:90],
             0.85, 1.18, 11.2, 0.95, 30, white, True)
        text(slide, str(reference.get("source_title", "Open learning resource"))[:150],
             0.88, 2.12, 10.8, 0.35, 12, muted, True)
        y = 2.82
        for point in points:
            text(slide, "• " + point[:260], 1.0, y, 11.0, 0.72, 16, white)
            y += 0.82
        credit = (
            str(reference.get("attribution", reference.get("source_title", "")))
            + " · " + str(reference.get("license", ""))
            + " · " + str(reference.get("url", ""))
        )
        text(slide, credit[:260], 0.88, 6.55, 11.5, 0.32, 7, muted)

    output = io.BytesIO()
    presentation.save(output)
    return output.getvalue()

def render_video_maker(call_gemini, parse_json_response, generate_presentation_image=None, generate_speech_audio=None):
    conversation = get_active_conversation()
    conversation_id = conversation["id"]
    video_state_key = f"aur_video_state_{conversation_id}"
    video_state = st.session_state.setdefault(video_state_key, {})
    previous_version = video_state.get("_video_engine_version")
    had_old_video = bool(video_state.get("video"))
    if previous_version != VIDEO_ENGINE_VERSION:
        # Old MP4s are cached in Streamlit session state; never show an old
        # renderer's output as if it were generated by the upgraded pipeline.
        video_state.clear()
        video_state["_video_engine_version"] = VIDEO_ENGINE_VERSION

    st.markdown("# 🎬 Aurelora PPT Video Creator")
    st.write("Turn any topic into a presentation-style video with AI voice narration.")
    st.caption(f"Video engine build: {VIDEO_ENGINE_VERSION} · Canva full-page export · GitHub slide extraction")
    if previous_version != VIDEO_ENGINE_VERSION and had_old_video:
        st.info("Aurelora's video engine has been upgraded. The previous video was cleared; create a new video to use the updated Canva and GitHub slide integrations.")
    render_library_panel()

    # Canva is the primary presentation engine; Aurelora's built-in renderer is the
    # automatic backup when Canva is not connected or a Canva operation fails.
    try:
        connected_now = handle_oauth_callback()
        if connected_now:
            st.success("Canva connected successfully. New presentations will use Canva by default.")
    except CanvaError as exc:
        st.warning(str(exc))

    if canva_is_configured() and not st.session_state.get("canva_access_token"):
        try:
            st.link_button("Connect Canva", start_oauth(), type="primary")
            st.caption("Connect once to let Aurelora create editable Canva presentations and export them as PowerPoint.")
        except CanvaError as exc:
            st.info(str(exc))
    elif not canva_is_configured():
        st.caption("Canva connection setup is pending. Video Maker will use its built-in PowerPoint backup until Canva is configured.")
    elif st.session_state.get("canva_access_token"):
        st.caption("✨ Canva is connected — it is the default presentation engine.")

    # Reuse the exact same active conversation used by Aurelora's other tools.
    for message in conversation["messages"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    st.markdown("### What would you like your video to be about?")
    duration = st.select_slider(
        "Video length",
        options=list(ALLOWED_DURATIONS),
        value=video_state.get("duration", 45),
        format_func=lambda x: f"{x} sec",
        key=f"aur_video_duration_{conversation_id}",
    )
    video_state["duration"] = int(duration)
    use_github_library = st.checkbox(
        "Use matching GitHub learning slides as reference material",
        value=True,
        key=f"aur_video_github_library_{conversation_id}",
        help="Aurelora selects relevant digital-civility, online-safety and trust-and-safety teaching material automatically."
    )
    topic = st.chat_input(
        "Message Aurelora…",
        max_chars=180,
        key=f"aur_video_chat_input_{conversation_id}",
    )

    focus_chat = st.session_state.pop("ks_focus_chat_input", False)
    scroll_to_workspace = st.session_state.pop("ks_scroll_to_workspace", False)
    scroll_chat_bottom = st.session_state.pop("ks_scroll_chat_bottom", False)
    if focus_chat or scroll_to_workspace or scroll_chat_bottom:
        components.html(
            """
            <script>
            const doc = window.parent.document;
            const jumpToFullPageBottom = () => {
              const elements = [doc.documentElement, doc.body, ...doc.querySelectorAll('*')];
              elements.forEach((element) => {
                if (element.scrollHeight > element.clientHeight + 2) {
                  element.scrollTo({top: element.scrollHeight, behavior: 'smooth'});
                }
              });
              window.parent.scrollTo({
                top: Math.max(
                  doc.documentElement.scrollHeight,
                  doc.body ? doc.body.scrollHeight : 0
                ),
                behavior: 'smooth'
              });
              const input = doc.querySelector('[data-testid="stChatInput"] textarea');
              if (input) input.focus({preventScroll: true});
            };
            jumpToFullPageBottom();
            </script>
            """,
            height=0,
        )

    if topic and topic.strip():
        add_message("user", topic.strip())
        scene_count = 4 + (int(duration) - 30) // 15
        prompt = (
            "You are Aurelora AI's student-friendly educational video script writer. "
            f"Topic: {json.dumps(topic.strip(), ensure_ascii=False)}. "
            f"Create a script for a {duration}-second presentation-style video with exactly {scene_count} scenes. "
            "Return only JSON with keys title and scenes. Each scene must contain heading, caption, narration. "
            "Keep each on-screen caption to 12 words or fewer. Make every slide communicate one clear idea with a short, visually strong heading and concise caption. Vary the ideas across scenes and avoid repeating points. Make narration warm, factual, practical and age-appropriate. "
            "Finish with one helpful takeaway. Do not include dangerous instructions, graphic content, shaming, "
            "diagnoses, unsupported claims, or personal data."
        )
        learning_library = {
            "context": "", "sources": [], "reference_slides": [],
            "failures": [], "matched_resources": [],
        }
        if use_github_library:
            try:
                with st.spinner("Matching and extracting actual GitHub teaching slides..."):
                    learning_library = get_relevant_learning_sources(topic.strip())
            except Exception as library_error:
                learning_library = {
                    "context": "", "sources": [], "reference_slides": [],
                    "failures": [{"title": "GitHub learning library", "error": str(library_error)[:200]}],
                    "matched_resources": [],
                }
        if learning_library.get("context"):
            extracted_slides = learning_library.get("reference_slides", [])
            slide_outline = "\n".join(
                f"- {item['source_title']} / {item['title']}: "
                + "; ".join(item.get("points", [])[:3])
                for item in extracted_slides[:12]
            )
            prompt += (
                "\n\nMANDATORY GITHUB LEARNING-SLIDE INPUT: These are real slide titles and "
                "teaching points extracted from the matched public GitHub decks. Use them as "
                "the factual and educational backbone of the requested Aurelora video. At least "
                "two of the generated scenes must clearly teach relevant points from these slides. "
                "Do not merely mention that a source exists. Transform the source points into "
                "concise, student-friendly Aurelora headings, captions and narration. Do not copy "
                "source wording at length or reproduce unsafe examples. Do not invent facts.\n"
                + slide_outline
                + "\n\nFull extracted reference material:\n"
                + learning_library["context"]
            )
        try:
            with st.spinner("Aurelora is writing your slide outline and narration..."):
                raw = call_gemini(prompt, json_mode=True)
                plan = _validate_plan(parse_json_response(raw), int(duration))
                plan["sources"] = learning_library.get("sources", [])
                plan["reference_slides"] = learning_library.get("reference_slides", [])
                plan["learning_context"] = learning_library.get("context", "")

            pptx_bytes = None
            canva_url = None
            canva_slide_images = None
            canva_video_bytes = None
            presentation_engine = "Aurelora backup"
            canva_warning = None
            if st.session_state.get("canva_access_token"):
                try:
                    with st.spinner("✨ Canva is designing your presentation and exporting every page for video..."):
                        pptx_bytes, canva_url, canva_slide_images, canva_video_bytes = create_presentation(topic.strip(), plan)
                    presentation_engine = "Canva"
                except Exception as canva_error:
                    canva_warning = (
                        "Canva export failed for this video. Aurelora used its backup renderer instead. "
                        f"Canva reported: {str(canva_error)[:350]}"
                    )
            elif canva_is_configured():
                canva_warning = (
                    "Canva is configured but is not connected in this browser session. "
                    "Select Connect Canva above, finish authorisation, then create a new video."
                )

            # A PowerPoint download remains available even when Canva's PPTX export
            # fails; this does not change the fact that MP4 visuals may come from Canva.
            if pptx_bytes is None:
                with st.spinner("Creating an editable Aurelora PowerPoint file..."):
                    pptx_bytes = _render_fallback_pptx(plan, generate_presentation_image)
                    if presentation_engine == "Canva":
                        presentation_engine = "Canva video + Aurelora editable PPTX backup"

            with st.spinner("🎙️ Adding Aurelora narration to the Canva presentation video..."):
                video_bytes, video_render_source, video_render_warning = _render_mp4(
                    plan, int(duration), generate_presentation_image,
                    canva_slide_images, canva_video_bytes, generate_speech_audio,
                )
            filename = re.sub(
                r"[^A-Za-z0-9_-]+", "_", plan["title"]
            ).strip("_")[:60] or "aurelora_video"
            video_state.update({
                "_video_engine_version": VIDEO_ENGINE_VERSION,
                "plan": plan,
                "video": video_bytes,
                "filename": filename,
                "pptx": pptx_bytes,
                "presentation_engine": presentation_engine,
                "video_render_source": video_render_source,
                "video_render_warning": video_render_warning,
                "presentation_warning": canva_warning,
                "canva_video_used": bool(canva_video_bytes and video_render_source.startswith("Canva presentation MP4")),
                "audio_available": "silent" not in video_render_source.lower(),
                "last_error": None,
                "sources": learning_library.get("sources", []),
                "reference_slides": learning_library.get("reference_slides", []),
                "library_failures": learning_library.get("failures", []),
                "canva_url": canva_url,
                "duration": int(duration),
            })
            slide_titles = "; ".join(scene["heading"] for scene in plan["scenes"])
            add_message(
                "assistant",
                f"Your video **{plan['title']}** is ready! "
                f"Duration selected: **{duration} seconds**. "
                f"Slides: {slide_titles}. "
                f"Presentation engine: **{presentation_engine}**. "
                f"Video visuals: **{video_render_source}**. "
                f"GitHub learning decks matched: **{len(learning_library.get('sources', []))}**; "
                f"extracted source slides: **{len(learning_library.get('reference_slides', []))}**. "
                "Download the available presentation and narrated MP4 below."
            )
            st.session_state["ks_scroll_chat_bottom"] = True
        except Exception as generation_error:
            detail = f"{type(generation_error).__name__}: {str(generation_error)[:900]}"
            video_state["last_error"] = detail
            add_message(
                "assistant",
                "I couldn't finish this video. Aurelora kept the diagnostic below so the issue can be fixed: " + detail
            )
            st.session_state["ks_scroll_chat_bottom"] = True
        st.rerun()

    plan = video_state.get("plan")
    video_bytes = video_state.get("video")
    if video_state.get("last_error") and not video_bytes:
        st.error("Video generation failed: " + str(video_state["last_error"]))
    if video_bytes:
        st.divider()
        st.subheader("📊 Your presentation")
        pptx_bytes = video_state.get("pptx")
        if pptx_bytes:
            st.download_button(
                "⬇️ Download PowerPoint (.pptx)",
                data=pptx_bytes,
                file_name=video_state.get("filename", "aurelora_presentation") + ".pptx",
                mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
                type="primary",
                key=f"aur_pptx_download_{conversation_id}",
            )
        if video_state.get("canva_url"):
            st.link_button("Open editable Canva presentation", video_state["canva_url"])
        st.caption(f"Presentation created with: {video_state.get('presentation_engine', 'Aurelora backup')}")
        st.caption(f"Video visuals: {video_state.get('video_render_source', 'Aurelora slide renderer')}")
        if video_state.get("presentation_warning"):
            st.warning(video_state["presentation_warning"])
        if video_state.get("video_render_warning"):
            st.warning(video_state["video_render_warning"])
        if video_state.get("library_failures"):
            for library_error in video_state["library_failures"]:
                st.warning(
                    "GitHub source not loaded: "
                    + str(library_error.get("title", "Unknown source"))
                    + " — "
                    + str(library_error.get("error", "Unable to retrieve source"))
                )
        if video_state.get("presentation_engine") == "Canva" and not pptx_bytes:
            st.info("Canva created the presentation video, but its PowerPoint file export was unavailable in this run. Open the editable Canva design using the link above.")
        if video_state.get("sources"):
            with st.expander(
                f"GitHub learning slides used ({len(video_state.get('reference_slides', []))} extracted slide units)",
                expanded=True,
            ):
                for source in video_state["sources"]:
                    st.markdown(
                        f"**[{source['title']}]({source['url']})** · {source['license']} "
                        f"· {source.get('slides_extracted', 0)} source slides scanned"
                    )
                    relevant = [
                        item for item in video_state.get("reference_slides", [])
                        if item.get("source_id") == source.get("id")
                    ]
                    for item in relevant[:4]:
                        st.markdown(f"- **{item['title']}**")
                        if item.get("points"):
                            st.caption(" · ".join(item["points"][:2]))
        elif use_github_library:
            st.info("No matching GitHub teaching deck was retrieved for this topic. This video was made using Aurelora's own learning content.")
        st.subheader("🎬 Your narrated video" if video_state.get("audio_available", True) else "🎬 Your video")
        st.video(video_bytes, format="video/mp4")
        st.download_button(
            "⬇️ Download video with audio (MP4)" if video_state.get("audio_available", True) else "⬇️ Download video (MP4 — no narration)",
            data=video_bytes,
            file_name=video_state.get("filename", "aurelora_video") + ".mp4",
            mime="video/mp4",
            type="primary",
            key=f"aur_video_download_{conversation_id}",
        )
        if plan:
            with st.expander("View the generated slide script"):
                for index, scene in enumerate(plan["scenes"], start=1):
                    st.markdown(f"**Slide {index}: {scene['heading']}**")
                    st.write(scene["caption"])
                    st.caption("Voice-over: " + scene["narration"])
