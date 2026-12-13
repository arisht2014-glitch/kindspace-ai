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

ALLOWED_DURATIONS = tuple(range(30, 61))
WIDTH, HEIGHT = 1280, 720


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


def _render_mp4(plan, duration, generate_presentation_image=None, slide_images=None):
    try:
        import edge_tts
        import imageio_ffmpeg
    except ImportError as exc:
        raise RuntimeError("Audio/video packages are missing. Install edge-tts and imageio-ffmpeg, then redeploy.") from exc

    scenes = plan["scenes"]
    narration = " ".join(scene["narration"].strip() for scene in scenes)
    # Allow enough runtime for the spoken narration instead of cutting it off.
    spoken_seconds = max(1, len(narration.split())) / 2.35
    actual_duration = max(float(duration), spoken_seconds + 2.0)

    with tempfile.TemporaryDirectory(prefix="aurelora_video_") as folder:
        work = Path(folder)
        slides = []
        for i, scene in enumerate(scenes, start=1):
            slide_path = work / f"scene_{i:02d}.png"
            # When Canva is the presentation engine, use its actual exported page
            # artwork as the MP4 frame. This makes the video match the PPT exactly.
            if slide_images and i <= len(slide_images):
                with Image.open(io.BytesIO(slide_images[i - 1])) as canva_slide:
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
                    scene["heading"], scene["caption"], i, len(scenes),
                    plan.get("title", "Aurelora AI"), visual=visual
                ).save(slide_path, "PNG", optimize=True)
            slides.append(slide_path)

        concat_file = work / "slides.txt"
        each_duration = actual_duration / len(slides)
        entries = []
        for path in slides:
            escaped = path.as_posix().replace("'", r"'\''")
            entries.extend([f"file '{escaped}'", f"duration {each_duration:.4f}"])
        last = slides[-1].as_posix().replace("'", r"'\''")
        entries.append(f"file '{last}'")
        concat_file.write_text("\n".join(entries), encoding="utf-8")

        silent_video = work / "slides_silent.mp4"
        output = work / "aurelora_video.mp4"
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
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

        audio_path = work / "narration.mp3"
        async def create_narration():
            speech = edge_tts.Communicate(narration, "en-US-AriaNeural")
            await speech.save(str(audio_path))
        import asyncio
        asyncio.run(create_narration())

        audio_command = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(silent_video), "-i", str(audio_path),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
            "-af", "apad", "-shortest", "-movflags", "+faststart", str(output),
        ]
        result = subprocess.run(audio_command, capture_output=True, text=True, timeout=240)
        if result.returncode or not output.exists() or output.stat().st_size < 5000:
            detail = (result.stderr or result.stdout or "FFmpeg did not create an MP4 with audio.")[-1600:]
            raise RuntimeError(f"Audio/video export failed: {detail}")
        return output.read_bytes()


def _render_fallback_pptx(plan, generate_presentation_image=None):
    """Build a PowerPoint backup with scene-specific AI artwork and varied layouts."""
    try:
        from pptx import Presentation
        from pptx.util import Inches
    except ImportError as exc:
        raise RuntimeError("PowerPoint export package is missing. Install python-pptx.") from exc

    with tempfile.TemporaryDirectory(prefix="aurelora_pptx_") as folder:
        work = Path(folder)
        presentation = Presentation()
        presentation.slide_width = Inches(13.333)
        presentation.slide_height = Inches(7.5)
        blank = presentation.slide_layouts[6]
        for index, scene in enumerate(plan["scenes"], start=1):
            image_path = work / f"slide_{index:02d}.png"
            visual = None
            if generate_presentation_image is not None:
                try:
                    image_prompt = (
                        "Create one premium editorial 3D/2.5D illustration for a presentation slide. "
                        "No text, no letters, no watermark, no logo. Cohesive cinematic lighting, "
                        "refined depth, elegant composition, polished educational visual. "
                        f"Presentation topic: {plan.get('title', 'Aurelora AI')}. "
                        f"Specific slide idea: {scene['heading']}. Context: {scene['caption']}. "
                        "Depict this exact idea clearly, with one strong visual metaphor."
                    )
                    visual = generate_presentation_image(image_prompt)
                except Exception:
                    visual = None
            _make_slide(
                scene["heading"], scene["caption"], index, len(plan["scenes"]),
                plan.get("title", "Aurelora AI"), visual=visual
            ).save(image_path, "PNG", optimize=True)
            slide = presentation.slides.add_slide(blank)
            slide.shapes.add_picture(
                str(image_path), 0, 0,
                width=presentation.slide_width,
                height=presentation.slide_height,
            )
        output = work / "aurelora_presentation.pptx"
        presentation.save(output)
        return output.read_bytes()


def render_video_maker(call_gemini, parse_json_response, generate_presentation_image=None):
    conversation = get_active_conversation()
    conversation_id = conversation["id"]
    video_state_key = f"aur_video_state_{conversation_id}"
    video_state = st.session_state.setdefault(video_state_key, {})

    st.markdown("# 🎬 Aurelora PPT Video Creator")
    st.write("Turn any topic into a presentation-style video with AI voice narration.")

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
        try:
            with st.spinner("Aurelora is writing your slide outline and narration..."):
                raw = call_gemini(prompt, json_mode=True)
                plan = _validate_plan(parse_json_response(raw), int(duration))

            pptx_bytes = None
            canva_url = None
            canva_slide_images = None
            presentation_engine = "Aurelora backup"
            if st.session_state.get("canva_access_token"):
                try:
                    with st.spinner("✨ Canva is designing your editable presentation..."):
                        pptx_bytes, canva_url, canva_slide_images = create_presentation(topic.strip(), plan)
                    presentation_engine = "Canva"
                except Exception as canva_error:
                    st.warning(
                        "Canva could not complete this presentation, so Aurelora automatically "
                        f"switched to its built-in PowerPoint generator. Details: {str(canva_error)[:220]}"
                    )

            if pptx_bytes is None:
                with st.spinner("Creating the Aurelora PowerPoint backup..."):
                    pptx_bytes = _render_fallback_pptx(plan, generate_presentation_image)

            with st.spinner("🎙️ Creating AI narration and rendering your video..."):
                video_bytes = _render_mp4(plan, int(duration), generate_presentation_image, canva_slide_images)
            filename = re.sub(
                r"[^A-Za-z0-9_-]+", "_", plan["title"]
            ).strip("_")[:60] or "aurelora_video"
            video_state.update({
                "plan": plan,
                "video": video_bytes,
                "filename": filename,
                "pptx": pptx_bytes,
                "presentation_engine": presentation_engine,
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
                "Download the editable PowerPoint and the narrated MP4 below."
            )
            st.session_state["ks_scroll_chat_bottom"] = True
        except Exception:
            add_message(
                "assistant",
                "I couldn't create that video just now. Please try your prompt again in a moment."
            )
            st.session_state["ks_scroll_chat_bottom"] = True
        st.rerun()

    plan = video_state.get("plan")
    video_bytes = video_state.get("video")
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
        st.subheader("🎬 Your narrated video")
        st.video(video_bytes, format="video/mp4")
        st.download_button(
            "⬇️ Download video with audio (MP4)",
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
