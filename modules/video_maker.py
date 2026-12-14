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
from modules.ui import render_aurelora_loader
from modules.slide_library import get_relevant_learning_sources
from modules.canva_integration import (
    CanvaError, canva_is_connected, canva_vault_status, create_presentation,
    get_missing_settings, get_setting_diagnostics, handle_oauth_callback,
    import_presentation_pptx,
    is_configured as canva_is_configured, start_oauth,
)

ALLOWED_DURATIONS = tuple(range(30, 61))
WIDTH, HEIGHT = 1280, 720
VIDEO_ENGINE_VERSION = "2026.12.14-canva-video-v20"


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


def _make_slide(title, caption, position, total, video_title="Aurelora AI", visual=None):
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

    def clean_list(value, limit, char_limit):
        if not isinstance(value, list):
            return []
        return [
            str(entry).strip()[:char_limit]
            for entry in value
            if str(entry).strip()
        ][:limit]

    clean = []
    for item in scenes[:expected]:
        if not isinstance(item, dict):
            continue
        heading = str(item.get("heading", "")).strip()[:90]
        caption = str(item.get("caption", "")).strip()[:170]
        narration = str(item.get("narration", "")).strip()[:480]
        key_points = clean_list(item.get("key_points"), 3, 92)
        example = str(item.get("example", "")).strip()[:130]
        interaction = str(item.get("interaction", "")).strip()[:120]
        choices = clean_list(item.get("choices"), 3, 36)
        visual_direction = str(item.get("visual_direction", "")).strip()[:220]

        # Keep a useful slide even when a model omits one optional field.
        if not key_points and caption:
            key_points = [caption]
        if heading and caption and narration:
            clean.append({
                "heading": heading,
                "caption": caption,
                "key_points": key_points,
                "example": example,
                "interaction": interaction,
                "choices": choices,
                "visual_direction": visual_direction,
                "narration": narration,
            })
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

        # Aurelora must never silently replace Canva-generated slides with its own
        # artwork. If Canva did not return a full-deck export, fail visibly.
        if not canva_video and not slide_images:
            raise RuntimeError(
                "Canva did not provide a complete presentation export. "
                "No substitute Aurelora slides were used. Check the Canva connection, "
                "design-generation permission, AI allowance, and export permissions."
            )

        # Preferred path: use Canva's own MP4 export when available.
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
                    frame.save(slide_path, "PNG", optimize=True)
            else:
                visual = None
                if generate_presentation_image is not None:
                    try:
                        image_prompt = (
                            "Create a rich, polished 16:9 educational slide illustration with a clear visual hierarchy. "
                            "No text, letters, numbers, watermarks or logos. Use a cohesive premium 3D/2.5D editorial "
                            "style, cinematic soft lighting, dimensional depth and the Aurelora navy, teal and violet palette. "
                            "Build one strong hero scene plus two smaller supporting visual moments or mini-vignettes "
                            "that clarify the idea (for example a sequence, comparison, objects or character reactions). "
                            "Keep each visual element distinct and readable; do not make a busy collage. "
                            f"Overall topic: {plan.get('title', 'Aurelora AI')}. Slide idea: {scene['heading']}. "
                            f"Context: {scene['caption']}. "
                            f"Visual direction: {scene.get('visual_direction', '')}. "
                            f"Supporting teaching points: {'; '.join(scene.get('key_points', [])[:3])}. "
                            "Use inclusive, age-appropriate characters and realistic details. Avoid generic stock-photo styling."
                        )
                        visual = generate_presentation_image(image_prompt)
                    except Exception:
                        visual = None
                _make_slide(
                    scene["heading"], scene["caption"], i + 1, frame_count,
                    plan.get("title", "Aurelora AI"), visual=visual,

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


def _build_canva_import_pptx(plan, generate_presentation_image=None):
    """Build an editable, branded PowerPoint deck for Canva's non-AI import API."""
    try:
        from pptx import Presentation
        from pptx.dml.color import RGBColor
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.util import Inches, Pt
    except Exception as exc:
        raise RuntimeError(
            "Aurelora's Canva quota fallback needs python-pptx. Redeploy after the dependency update."
        ) from exc

    deck = Presentation()
    deck.slide_width = Inches(13.333)
    deck.slide_height = Inches(7.5)
    blank = deck.slide_layouts[6]

    navy = RGBColor(8, 18, 38)
    panel = RGBColor(18, 38, 66)
    teal = RGBColor(75, 220, 190)
    violet = RGBColor(134, 115, 242)
    white = RGBColor(246, 249, 255)
    muted = RGBColor(190, 207, 228)

    def add_text(slide, text, x, y, w, h, size, color, bold=False, font="Aptos"):
        shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        frame = shape.text_frame
        frame.clear()
        frame.word_wrap = True
        frame.margin_left = Inches(0.02)
        frame.margin_right = Inches(0.02)
        frame.margin_top = Inches(0.02)
        frame.margin_bottom = Inches(0.02)
        paragraph = frame.paragraphs[0]
        paragraph.text = str(text)
        paragraph.font.name = font
        paragraph.font.size = Pt(size)
        paragraph.font.bold = bold
        paragraph.font.color.rgb = color
        return shape

    def add_shape(slide, kind, x, y, w, h, color):
        shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
        shape.fill.solid()
        shape.fill.fore_color.rgb = color
        shape.line.fill.background()
        return shape

    scenes = plan.get("scenes") or []
    if not scenes:
        raise RuntimeError("Aurelora did not create any slide scenes to import into Canva.")

    def add_bullet_list(slide, items, x, y, w, h, size=14):
        shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        frame = shape.text_frame
        frame.clear()
        frame.word_wrap = True
        frame.margin_left = Inches(0.03)
        frame.margin_right = Inches(0.03)
        frame.margin_top = Inches(0.02)
        frame.margin_bottom = Inches(0.02)
        for item_index, item in enumerate(items[:3]):
            paragraph = frame.paragraphs[0] if item_index == 0 else frame.add_paragraph()
            paragraph.text = "•  " + str(item)
            paragraph.font.name = "Aptos"
            paragraph.font.size = Pt(size)
            paragraph.font.color.rgb = white
            paragraph.space_after = Pt(7)

    for index, scene in enumerate(scenes, start=1):
        slide = deck.slides.add_slide(blank)
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = navy

        # A content-rich editorial layout: teaching points and an example on the
        # left, a substantial topic illustration and visual cue strip on the right.
        add_shape(slide, MSO_SHAPE.RECTANGLE, 0, 0, 0.09, 7.5, teal)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 7.25, 1.08, 5.25, 5.55, panel)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 0.72, 1.08, 2.1, 0.38, RGBColor(18, 67, 78))

        add_text(slide, "AURELORA  •  LEARNING STUDIO", 0.86, 0.42, 4.8, 0.35, 12, teal, True)
        add_text(slide, f"KEY IDEA  {index:02d}", 0.88, 1.16, 1.8, 0.2, 9, teal, True)
        add_text(slide, scene.get("heading", "Key idea"), 0.82, 1.68, 6.1, 0.92, 27, white, True, "Aptos Display")
        add_text(slide, scene.get("caption", ""), 0.86, 2.63, 5.98, 0.72, 15, muted, False)

        points = scene.get("key_points") or []
        if not points:
            points = [scene.get("caption", "Remember the key idea.")]
        add_bullet_list(slide, points, 0.90, 3.38, 5.98, 1.35, size=14)

        example = str(scene.get("example", "")).strip()
        if example:
            add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 0.82, 4.82, 6.08, 0.62, RGBColor(19, 56, 74))
            add_text(slide, "REAL-LIFE EXAMPLE  ·  " + example, 0.98, 4.94, 5.78, 0.39, 11, white, False)

        interaction = str(scene.get("interaction", "")).strip()
        choices = scene.get("choices") or []
        if interaction:
            interaction_text = "PAUSE & PARTICIPATE  ·  " + interaction
            if choices:
                interaction_text += "   " + "  |  ".join(
                    f"{chr(65 + choice_index)}. {choice}"
                    for choice_index, choice in enumerate(choices[:3])
                )
            add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 0.82, 5.57, 6.08, 0.88, RGBColor(26, 48, 82))
            add_text(slide, interaction_text, 0.98, 5.69, 5.78, 0.65, 11, teal, True)

        add_text(slide, str(plan.get("title") or "Aurelora AI")[:65], 0.86, 6.78, 5.9, 0.28, 10, muted, True)
        add_text(slide, f"{index:02d}  /  {len(scenes):02d}", 11.42, 6.82, 0.85, 0.25, 10, white, True)

        # Generate one rich topic image per slide. The illustration includes a
        # hero scene and smaller supporting moments rather than a lone icon.
        if callable(generate_presentation_image):
            visual_context = "; ".join(str(point) for point in points[:3])
            prompt = (
                "Create a polished 16:9 educational presentation illustration, with no text, "
                "letters, numbers, logos or watermarks. Make a visually rich but uncluttered "
                "editorial 3D/2.5D composition: one large hero scene plus two smaller supporting "
                "visual vignettes or mini-panels that explain the same idea. Use dimensional "
                "objects, characters, visual sequences and meaningful details rather than abstract "
                "decoration. Use an elegant navy, teal and violet palette with cinematic lighting. "
                "Keep all content age-appropriate and legible at presentation size. "
                + "Slide idea: " + str(scene.get("heading", ""))
                + ". Caption: " + str(scene.get("caption", ""))
                + ". Teaching points: " + visual_context
                + ". Visual direction: " + str(scene.get("visual_direction", ""))
            )
            try:
                visual = generate_presentation_image(prompt)
                if visual is not None:
                    import io as _io
                    visual_bytes = _io.BytesIO()
                    visual.convert("RGB").save(visual_bytes, format="PNG", optimize=True)
                    visual_bytes.seek(0)
                    slide.shapes.add_picture(
                        visual_bytes, Inches(7.48), Inches(1.32),
                        width=Inches(4.78), height=Inches(4.48)
                    )
            except Exception:
                # The designed vector composition remains the deliberate fallback.
                pass

        # Three editable visual cue tiles add a second layer of visual storytelling.
        cue_points = points[:3]
        for cue_index in range(3):
            cue = str(cue_points[cue_index]) if cue_index < len(cue_points) else ["NOTICE", "THINK", "CHOOSE"][cue_index]
            cue = re.sub(r"[^A-Za-z0-9 ]+", "", cue).strip().upper()[:18] or f"IDEA {cue_index + 1}"
            x = 7.48 + cue_index * 1.62
            add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, 5.94, 1.48, 0.43,
                      RGBColor(24, 70, 82) if cue_index != 1 else RGBColor(57, 48, 94))
            add_text(slide, cue, x + 0.07, 6.05, 1.34, 0.20, 8, teal, True)

    output = io.BytesIO()
    deck.save(output)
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

    st.markdown("# 🎬 Aurelora Video Creator")
    st.write("Create a video with Canva-designed visuals and Aurelora voice narration.")
    st.caption(f"Video engine build: {VIDEO_ENGINE_VERSION} · Canva design · AI voice narration")
    if previous_version != VIDEO_ENGINE_VERSION and had_old_video:
        st.info("Aurelora's video creator has been updated. Create a new video to use the latest Canva and narration workflow.")

    # Complete the one-time Canva callback and store rotating tokens in the
    # encrypted server-side vault. After this, the connection is automatic.
    try:
        connected_now = handle_oauth_callback()
        if connected_now:
            st.success("Canva connected and saved securely. Future videos will connect automatically.")
    except CanvaError as exc:
        st.warning(str(exc))

    vault_ready, vault_message = canva_vault_status()
    if not vault_ready:
        st.warning(vault_message)
        st.caption(
            "Run supabase/migrations/20261213_canva_oauth_vault.sql in your Supabase SQL Editor, "
            "then add the three server-side vault settings to Streamlit Secrets."
        )
        st.code(
            'SUPABASE_URL = "https://your-project.supabase.co"\\n'
            'SUPABASE_SECRET_KEY = "your-server-only-supabase-secret-key"\\n'
            'CANVA_TOKEN_ENCRYPTION_KEY = "your-generated-fernet-key"',
            language="toml",
        )
    elif canva_is_configured() and not canva_is_connected():
        try:
            st.link_button("Connect Canva", start_oauth(), type="primary")
            st.caption("Connect Canva to design your video slides with Canva AI. Aurelora will add voice narration and export one MP4 video.")
            st.caption(
                "Canva Developer Portal setup: open the same app whose Outside Canva "
                "Client ID is stored in Streamlit Secrets. Under Outside Canva, click "
                "'Start integrating' first if shown. This creates the OAuth client and "
                "reveals Configuration and Redirect URLs."
            )
            st.caption(
                "In Outside Canva → Configuration, enable Canva REST APIs and copy the "
                "Client ID / generate the Client secret from this section. In Outside "
                "Canva → Redirect URLs, register this exact URL:"
            )
            st.code("https://numberguessinggame-k54yvrmdximyeymanxav2o.streamlit.app/")
        except CanvaError as exc:
            st.info(str(exc))
    elif not canva_is_configured():
        missing_settings = get_missing_settings()
        diagnostics = get_setting_diagnostics()
        st.warning(
            "Canva connection is required. The running Aurelora app cannot read: "
            + ", ".join(missing_settings)
        )
        st.info(
            "Aurelora is already using the Client ID from your Canva Developer Portal "
            "screenshot. Only its matching Client Secret is required in Streamlit Secrets."
        )
        st.caption("Configuration visibility check (secret values are hidden):")
        for key, source in diagnostics.items():
            st.write(f"- {key}: {source}")
        st.code(
            'CANVA_CLIENT_SECRET = "your-matching-canva-client-secret"',
            language="toml",
        )
    elif canva_is_connected():
        st.caption("✨ Canva is connected securely. Aurelora will reconnect and refresh authorization automatically in the background.")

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
        video_loader = render_aurelora_loader(
            "Aurelora is creating your video…",
            "Writing the script · Designing visuals · Adding voice narration · Rendering your MP4",
        )
        add_message("user", topic.strip())
        scene_count = 4 + (int(duration) - 30) // 15
        prompt = (
            "You are Aurelora AI's student-friendly educational presentation writer and learning-experience designer. "
            f"Topic: {json.dumps(topic.strip(), ensure_ascii=False)}. "
            f"Create a script for a {duration}-second presentation-style video with exactly {scene_count} scenes. "
            "Return only valid JSON with keys title and scenes. Each scene must contain: heading, caption, "
            "key_points, example, interaction, choices, visual_direction and narration. "
            "Make the actual slide content noticeably more informative than a title and one short caption. "
            "For every slide, write 2–3 meaningful key_points (each under about 12 words), "
            "one relatable mini-example (under 20 words), and one short viewer interaction (under 16 words), "
            "choose-an-option moment, or 10-second mini-challenge. Add 2–3 short choices (under 5 words each) when they genuinely "
            "fit the interaction; otherwise return an empty choices array. Keep captions to 1–2 useful sentences and about 25 words. "
            "Use a natural learning progression: introduce the idea, explain how it works, show a real-life "
            "example, invite the viewer to participate, and finish with a memorable takeaway or recap. "
            "Do not repeat the same question or generic example across slides. Make key points concrete, "
            "accurate and useful, not filler. Write visual_direction as a specific art brief for that slide, "
            "describing people, objects, setting, action, comparison or process to illustrate in one sentence. "
            "Ask for rich, topic-specific images and diagrams, not generic decorative backgrounds. "
            "Keep narration concise at about 20–25 spoken words per slide so the richer on-screen content "
            "does not make the selected video duration excessively long. "
            "Keep the tone warm, factual, practical and age-appropriate. Finish with one memorable takeaway. "
            "Do not include dangerous instructions, graphic content, shaming, diagnoses, unsupported claims, "
            "invented statistics, or personal data."
        )

        # Automatically use curated GitHub teaching material in the background.
        # There is deliberately no library panel or user-facing checkbox.
        learning_library = {
            "context": "", "sources": [], "reference_slides": [],
            "failures": [], "matched_resources": [],
        }
        try:
            learning_library = get_relevant_learning_sources(topic.strip())
        except Exception:
            # Reference retrieval is optional: video creation continues even when
            # a public source repository is temporarily unavailable.
            pass

        if learning_library.get("context"):
            extracted_slides = learning_library.get("reference_slides", [])
            slide_outline = "\\n".join(
                f"- {item['source_title']} / {item['title']}: "
                + "; ".join(item.get("points", [])[:3])
                for item in extracted_slides[:12]
            )
            prompt += (
                "\\n\\nUse these curated educational references as background material "
                "when writing the Aurelora lesson. Incorporate relevant factual teaching points "
                "naturally into the narration and scenes, but keep the requested topic central. "
                "Do not mention the repository or copy source wording at length. "
                "Do not invent facts.\\n"
                + slide_outline
                + "\\n\\nReference context:\\n"
                + learning_library["context"]
            )

        try:
            raw = call_gemini(prompt, json_mode=True)
            plan = _validate_plan(parse_json_response(raw), int(duration))
            plan["sources"] = learning_library.get("sources", [])
            plan["reference_slides"] = learning_library.get("reference_slides", [])
            plan["learning_context"] = learning_library.get("context", "")

            if not st.session_state.get("canva_access_token"):
                if canva_is_configured():
                    raise CanvaError(
                        "Canva is configured but not connected in this browser session. "
                        "Select Connect Canva, finish authorisation, and create the video again."
                    )
                raise CanvaError(
                    "Canva is not configured. Add CANVA_CLIENT_ID, CANVA_CLIENT_SECRET "
                    "and CANVA_REDIRECT_URI to Streamlit Secrets before creating videos."
                )

            try:
                canva_url, canva_slide_images, canva_video_bytes = create_presentation(
                    topic.strip(), plan
                )
                presentation_engine = "Canva AI"
                canva_warning = None
            except CanvaError as canva_generation_error:
                quota_error = (
                    "402" in str(canva_generation_error)
                    and any(term in str(canva_generation_error).lower()
                            for term in ("credit quota", "quota_exceeded", "exceeded their credit"))
                )
                if not quota_error:
                    raise

                pptx_bytes = _build_canva_import_pptx(
                    plan, generate_presentation_image
                )
                canva_url, canva_slide_images = import_presentation_pptx(
                    pptx_bytes,
                    plan.get("title") or topic.strip(),
                    expected_pages=len(plan["scenes"]),
                )
                canva_video_bytes = None
                presentation_engine = "Canva (Aurelora-designed import)"
                canva_warning = None

            if not canva_slide_images and not canva_video_bytes:
                raise CanvaError(
                    "Canva did not return a complete slide or video export. "
                    "Aurelora did not create a substitute video."
                )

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
                "presentation_engine": presentation_engine,
                "video_render_source": video_render_source,
                "video_render_warning": video_render_warning,
                "presentation_warning": canva_warning,
                "canva_video_used": bool(canva_video_bytes and video_render_source.startswith("Canva presentation MP4")),
                "canva_slides_used": bool(canva_slide_images),
                "canva_slide_count": len(canva_slide_images or []),
                "audio_available": "silent" not in video_render_source.lower(),
                "last_error": None,
                "canva_url": canva_url,
                "duration": int(duration),
            })
            slide_titles = "; ".join(scene["heading"] for scene in plan["scenes"])
            add_message(
                "assistant",
                f"Your video **{plan['title']}** is ready! "
                f"Duration selected: **{duration} seconds**. "
                f"Slides: {slide_titles}. "
                f"Slide design: **{presentation_engine}**. "
                f"Video visuals: **{video_render_source}**. "
                + (f"Canva slides embedded: **{len(canva_slide_images)}**. " if canva_slide_images else "The full Canva presentation video was embedded. ")
                + "Open the Canva design and download the narrated MP4 below."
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
        video_loader.empty()
        st.rerun()

    plan = video_state.get("plan")
    video_bytes = video_state.get("video")
    if video_state.get("last_error") and not video_bytes:
        st.error("Video generation failed: " + str(video_state["last_error"]))
    if video_bytes:
        st.divider()
        st.subheader("🎬 Your video")
        if video_state.get("canva_url"):
            st.link_button("Open Canva design", video_state["canva_url"])
        st.caption(f"Slide design: {video_state.get('presentation_engine', 'Canva')}")
        if video_state.get("canva_slide_count"):
            st.caption(f"Canva slides embedded in this video: {video_state['canva_slide_count']}")
        st.caption(f"Video visuals: {video_state.get('video_render_source', 'Canva slide exports')}")
        if video_state.get("presentation_warning"):
            st.warning(video_state["presentation_warning"])
        if video_state.get("video_render_warning"):
            st.warning(video_state["video_render_warning"])
        st.subheader("🎬 Your narrated video" if video_state.get("audio_available", True) else "🎬 Your video")
        st.video(video_bytes, format="video/mp4")
        st.download_button(
            "⬇️ Download narrated video (MP4)" if video_state.get("audio_available", True) else "⬇️ Download video (MP4 — narration unavailable)",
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
