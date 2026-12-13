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
    """Render a cinematic, premium 16:9 Aurelora presentation slide."""
    image = Image.new("RGB", (WIDTH, HEIGHT), "#07101f")
    draw = ImageDraw.Draw(image, "RGBA")

    # Deep midnight gradient with layered atmospheric lighting.
    for y in range(HEIGHT):
        t = y / HEIGHT
        draw.line((0, y, WIDTH, y),
                  fill=(int(5 + 9*t), int(12 + 13*t), int(28 + 25*t), 255))
    draw.ellipse((820, -420, 1510, 270), fill=(101, 76, 220, 48))
    draw.ellipse((-330, 470, 460, 1160), fill=(14, 190, 168, 24))
    draw.ellipse((790, 160, 1330, 700), fill=(42, 111, 164, 15))
    draw.rectangle((0, 0, 9, HEIGHT), fill=(91, 231, 196, 255))

    # Hairline frame and editorial masthead.
    draw.rounded_rectangle((35, 28, 1245, 692), radius=28,
                           outline=(197, 220, 249, 42), width=2)
    draw.ellipse((68, 52, 108, 92), fill=(91, 231, 196, 255))
    draw.ellipse((79, 63, 97, 81), fill=(7, 22, 39, 255))
    draw.text((124, 51), "AURELORA", font=_font(22, True),
              fill=(249, 251, 255, 255))
    draw.text((125, 78), "LEARNING STUDIO  /  IDEAS THAT MATTER",
              font=_font(10, True), fill=(139, 164, 195, 255))
    deck_label = str(video_title).strip().upper()[:42]
    draw.text((440, 64), deck_label, font=_font(13, True),
              fill=(168, 188, 216, 255))
    draw.rounded_rectangle((1090, 48, 1198, 94), radius=18,
                           fill=(255, 255, 255, 14),
                           outline=(210, 228, 250, 48), width=1)
    counter = f"{position:02d} / {total:02d}"
    bbox = draw.textbbox((0, 0), counter, font=_font(14, True))
    draw.text((1144 - (bbox[2]-bbox[0])/2, 64), counter,
              font=_font(14, True), fill=(235, 243, 255, 255))

    # Large content canvas with a subtle inner border.
    draw.rounded_rectangle((58, 122, 1222, 626), radius=28,
                           fill=(12, 26, 47, 244),
                           outline=(177, 208, 241, 42), width=1)
    draw.rounded_rectangle((82, 146, 1198, 602), radius=22,
                           outline=(185, 215, 245, 22), width=1)

    # Left editorial column: clear hierarchy, generous spacing, readable type.
    draw.rounded_rectangle((108, 174, 330, 216), radius=20,
                           fill=(39, 191, 165, 34),
                           outline=(91, 231, 196, 130), width=1)
    draw.ellipse((126, 189, 138, 201), fill=(104, 244, 211, 255))
    draw.text((153, 184), f"KEY IDEA  {position:02d}",
              font=_font(14, True), fill=(153, 248, 222, 255))

    # Ghosted section number adds depth without competing with the title.
    draw.text((102, 235), f"{position:02d}",
              font=_font(112, True), fill=(255, 255, 255, 13))

    heading_size = 57
    heading_font = _font(heading_size, True)
    heading_lines = _wrap(draw, title, heading_font, 490)
    while len(heading_lines) > 3 and heading_size > 42:
        heading_size -= 3
        heading_font = _font(heading_size, True)
        heading_lines = _wrap(draw, title, heading_font, 490)
    heading_lines = heading_lines[:3]
    y = 270
    for line in heading_lines:
        draw.text((118, y), line, font=heading_font,
                  fill=(250, 252, 255, 255), stroke_width=0)
        y += heading_size + 9

    rule_y = min(max(y + 8, 455), 492)
    draw.rounded_rectangle((118, rule_y, 226, rule_y + 6), radius=3,
                           fill=(91, 231, 196, 255))
    caption_font = _font(25)
    caption_lines = _wrap(draw, caption, caption_font, 490)[:3]
    caption_y = rule_y + 25
    for line in caption_lines:
        draw.text((118, caption_y), line, font=caption_font,
                  fill=(195, 211, 234, 255))
        caption_y += 37

    # Right visual stage: use generated art when available; otherwise create
    # a clean topic-aware vector illustration with layered depth.
    art_box = (690, 165, 1168, 570)
    draw.rounded_rectangle(art_box, radius=26,
                           fill=(20, 42, 70, 255),
                           outline=(136, 180, 224, 65), width=2)
    draw.ellipse((775, 220, 1085, 530),
                 fill=(73, 203, 180, 14),
                 outline=(98, 224, 204, 55), width=2)
    if visual is not None:
        try:
            fitted = ImageOps.fit(visual.convert("RGB"), (478, 405),
                                  method=Image.Resampling.LANCZOS)
            mask = Image.new("L", (478, 405), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, 477, 404),
                                                    radius=25, fill=255)
            image.paste(fitted, (690, 165), mask)
            shade = Image.new("RGBA", (478, 54), (4, 14, 29, 150))
            image.paste(shade, (690, 516), shade)
            draw = ImageDraw.Draw(image, "RGBA")
            draw.text((716, 535), "AURELORA  /  VISUAL EXPLAINER",
                      font=_font(12, True), fill=(246, 250, 255, 245))
        except Exception:
            visual = None

    if visual is None:
        key = (title + " " + caption).lower()
        cx, cy = 930, 365
        # Topic-led, layered illustrations; each family has its own visual language.
        if any(word in key for word in ("safe", "protect", "shield", "cyber", "privacy", "secure")):
            draw.ellipse((805, 235, 1055, 485), fill=(56, 207, 177, 22),
                         outline=(94, 231, 196, 90), width=3)
            pts = [(cx, 245), (1022, 287), (1007, 402), (cx, 488), (853, 402), (838, 287)]
            draw.polygon(pts, fill=(77, 216, 186, 255))
            draw.line((875, 365, 918, 408, 989, 326),
                      fill=(7, 43, 59, 255), width=18)
        elif any(word in key for word in ("talk", "communicat", "kind", "bully", "chat", "speak", "friend")):
            draw.rounded_rectangle((770, 255, 1040, 390), radius=34,
                                   fill=(82, 222, 194, 255))
            draw.polygon([(830, 380), (802, 426), (880, 389)],
                         fill=(82, 222, 194, 255))
            for yy in (294, 327, 360):
                draw.rounded_rectangle((818, yy, 990, yy + 8), radius=4,
                                       fill=(12, 61, 74, 220))
            draw.rounded_rectangle((870, 405, 1100, 500), radius=30,
                                   fill=(145, 128, 244, 250))
            draw.polygon([(1055, 490), (1090, 525), (1092, 482)],
                         fill=(145, 128, 244, 250))
        elif any(word in key for word in ("learn", "idea", "think", "understand", "brain", "knowledge")):
            draw.ellipse((835, 245, 1030, 440), fill=(255, 202, 103, 255))
            draw.rounded_rectangle((892, 424, 974, 482), radius=15,
                                   fill=(255, 202, 103, 255))
            draw.rounded_rectangle((902, 488, 964, 505), radius=8,
                                   fill=(233, 242, 255, 230))
            for x1, y1, x2, y2 in ((932, 205, 932, 232), (800, 275, 828, 290),
                                   (1040, 275, 1068, 290), (845, 210, 866, 234),
                                   (1000, 210, 1020, 234)):
                draw.line((x1, y1, x2, y2), fill=(255, 215, 130, 240), width=8)
        elif any(word in key for word in ("heart", "emotion", "feel", "wellbeing", "kindness")):
            draw.ellipse((835, 285, 955, 405), fill=(246, 112, 150, 255))
            draw.ellipse((925, 285, 1045, 405), fill=(246, 112, 150, 255))
            draw.polygon([(837, 350), (1043, 350), (940, 510)],
                         fill=(246, 112, 150, 255))
            draw.ellipse((875, 322, 904, 351), fill=(255, 224, 234, 160))
        else:
            # Premium layered cards with shadow-like offset panels.
            draw.rounded_rectangle((795, 265, 1035, 455), radius=27,
                                   fill=(63, 211, 185, 255))
            draw.rounded_rectangle((830, 235, 1070, 425), radius=27,
                                   fill=(135, 121, 239, 255),
                                   outline=(230, 228, 255, 130), width=2)
            draw.rounded_rectangle((865, 205, 1105, 395), radius=27,
                                   fill=(243, 248, 255, 255))
            draw.rounded_rectangle((895, 248, 1070, 264), radius=7,
                                   fill=(34, 68, 108, 255))
            draw.rounded_rectangle((895, 292, 1048, 302), radius=5,
                                   fill=(132, 153, 183, 230))
            draw.rounded_rectangle((895, 322, 1060, 332), radius=5,
                                   fill=(132, 153, 183, 230))
            draw.rounded_rectangle((895, 353, 990, 369), radius=8,
                                   fill=(45, 190, 159, 255))

    # Premium footer, progress line and understated brand signature.
    draw.text((76, 646), "LEARN  /  REFLECT  /  GROW",
              font=_font(12, True), fill=(139, 166, 197, 255))
    draw.text((1000, 646), "AURELORA AI  •  LEARNING STUDIO",
              font=_font(11, True), fill=(139, 166, 197, 255))
    draw.rounded_rectangle((76, 670, 1204, 676), radius=3,
                           fill=(255, 255, 255, 28))
    progress_width = int(1128 * position / max(total, 1))
    draw.rounded_rectangle((76, 670, 76 + progress_width, 676), radius=3,
                           fill=(91, 231, 196, 255))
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


def _render_fallback_pptx(plan):
    """Build a PowerPoint backup using Aurelora's existing slide renderer."""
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
            _make_slide(
                scene["heading"], scene["caption"], index, len(plan["scenes"]),
                plan.get("title", "Aurelora AI")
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
                    pptx_bytes = _render_fallback_pptx(plan)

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
