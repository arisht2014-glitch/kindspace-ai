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
    """Render a premium editorial 16:9 slide for Aurelora's narrated videos."""
    image = Image.new("RGB", (WIDTH, HEIGHT), "#07111f")
    draw = ImageDraw.Draw(image, "RGBA")

    # Rich midnight gradient and restrained ambient lighting.
    for y in range(HEIGHT):
        t = y / HEIGHT
        draw.line((0, y, WIDTH, y),
                  fill=(int(6 + 8*t), int(15 + 12*t), int(31 + 25*t), 255))
    draw.ellipse((830, -350, 1450, 270), fill=(101, 75, 210, 42))
    draw.ellipse((900, 470, 1450, 1030), fill=(17, 190, 165, 25))
    draw.rectangle((0, 0, 8, HEIGHT), fill=(93, 229, 196, 255))

    # Fine framing and premium brand masthead.
    draw.rounded_rectangle((46, 34, 1234, 686), radius=30,
                           outline=(196, 220, 247, 30), width=2)
    draw.ellipse((76, 58, 111, 93), fill=(91, 231, 194, 255))
    draw.ellipse((86, 68, 101, 83), fill=(8, 30, 47, 255))
    draw.text((126, 58), "AURELORA", font=_font(23, True),
              fill=(247, 250, 255, 255))
    draw.text((127, 87), "LEARNING STUDIO", font=_font(11, True),
              fill=(129, 157, 190, 255))
    deck_label = str(video_title).strip().upper()[:38]
    draw.text((460, 70), deck_label, font=_font(14, True),
              fill=(160, 181, 208, 255))
    draw.rounded_rectangle((1090, 55, 1195, 99), radius=16,
                           fill=(255, 255, 255, 13),
                           outline=(205, 224, 248, 38), width=1)
    counter = f"{position:02d} / {total:02d}"
    bbox = draw.textbbox((0, 0), counter, font=_font(15, True))
    draw.text((1142 - (bbox[2]-bbox[0])/2, 69), counter,
              font=_font(15, True), fill=(222, 235, 250, 255))

    # Content and artwork surfaces.
    draw.rounded_rectangle((72, 132, 1208, 624), radius=27,
                           fill=(14, 29, 51, 238),
                           outline=(190, 218, 248, 35), width=1)
    draw.rounded_rectangle((96, 157, 655, 598), radius=22,
                           fill=(255, 255, 255, 7),
                           outline=(190, 218, 248, 24), width=1)
    draw.rounded_rectangle((686, 157, 1184, 598), radius=22,
                           fill=(22, 42, 69, 255),
                           outline=(148, 187, 226, 42), width=1)

    # Elegant section marker.
    draw.rounded_rectangle((124, 190, 310, 228), radius=18,
                           fill=(43, 190, 160, 28),
                           outline=(91, 231, 194, 105), width=1)
    draw.ellipse((140, 203, 151, 214), fill=(104, 239, 205, 255))
    draw.text((164, 199), f"INSIGHT  {position:02d}",
              font=_font(14, True), fill=(133, 244, 216, 255))

    # Responsive headline: long headings shrink gracefully rather than collide.
    heading_font_size = 46
    heading_font = _font(heading_font_size, True)
    heading_lines = _wrap(draw, title, heading_font, 480)
    while len(heading_lines) > 3 and heading_font_size > 34:
        heading_font_size -= 2
        heading_font = _font(heading_font_size, True)
        heading_lines = _wrap(draw, title, heading_font, 480)
    heading_lines = heading_lines[:3]
    y = 264
    line_gap = heading_font_size + 13
    for line in heading_lines:
        draw.text((124, y), line, font=heading_font,
                  fill=(250, 252, 255, 255), stroke_width=0)
        y += line_gap

    # Short accent rule separates title and supporting message.
    rule_y = min(y + 10, 440)
    draw.rounded_rectangle((124, rule_y, 202, rule_y + 5), radius=3,
                           fill=(94, 231, 196, 255))
    caption_font = _font(23)
    caption_lines = _wrap(draw, caption, caption_font, 480)[:4]
    caption_y = rule_y + 25
    for line in caption_lines:
        draw.text((124, caption_y), line, font=caption_font,
                  fill=(190, 208, 231, 255))
        caption_y += 34

    # Artwork is framed with a subtle glow; vector artwork remains the fallback.
    cx, cy = 935, 377
    draw.ellipse((790, 220, 1080, 520), fill=(73, 203, 180, 18),
                 outline=(98, 224, 204, 45), width=2)
    if visual is not None:
        try:
            visual = ImageOps.fit(visual.convert("RGB"), (498, 441),
                                  method=Image.Resampling.LANCZOS)
            mask = Image.new("L", (498, 441), 0)
            ImageDraw.Draw(mask).rounded_rectangle(
                (0, 0, 497, 440), radius=22, fill=255
            )
            image.paste(visual, (686, 157), mask)
            # Bottom gradient-like caption strip over generated artwork.
            overlay = Image.new("RGBA", (498, 58), (5, 15, 29, 170))
            image.paste(overlay, (686, 540), overlay)
            draw = ImageDraw.Draw(image, "RGBA")
            draw.text((713, 559), "AURELORA  •  VISUAL EXPLAINER",
                      font=_font(12, True), fill=(242, 248, 255, 245))
        except Exception:
            visual = None

    key = (title + " " + caption).lower()
    if visual is None and any(word in key for word in ("safe", "protect", "shield", "cyber", "privacy", "secure")):
        pts = [(cx, 258), (1010, 294), (995, 405), (cx, 486), (875, 405), (860, 294)]
        draw.polygon(pts, fill=(72, 206, 178, 238))
        draw.line((892, 374, 925, 408, 982, 337),
                  fill=(8, 42, 58, 255), width=16)
    elif visual is None and any(word in key for word in ("talk", "communicat", "kind", "bully", "chat", "speak")):
        draw.rounded_rectangle((790, 270, 1040, 390), radius=27,
                               fill=(93, 222, 194, 245))
        draw.polygon([(840, 382), (820, 420), (885, 390)],
                     fill=(93, 222, 194, 245))
        for yy in (305, 333, 361):
            draw.rounded_rectangle((830, yy, 985, yy + 7), radius=4,
                                   fill=(13, 57, 70, 210))
        draw.rounded_rectangle((875, 410, 1080, 490), radius=22,
                               fill=(147, 128, 239, 240))
        draw.polygon([(1040, 482), (1072, 510), (1074, 475)],
                     fill=(147, 128, 239, 240))
    elif visual is None and any(word in key for word in ("learn", "idea", "think", "understand", "brain", "knowledge")):
        draw.ellipse((855, 260, 1015, 420), fill=(255, 206, 102, 245))
        draw.rounded_rectangle((900, 404, 970, 457), radius=12,
                               fill=(255, 206, 102, 255))
        draw.rounded_rectangle((907, 462, 963, 477), radius=7,
                               fill=(232, 241, 255, 230))
        for x1, y1, x2, y2 in ((935, 220, 935, 246), (820, 280, 845, 295),
                               (1025, 280, 1050, 295), (850, 220, 870, 242),
                               (1000, 220, 1020, 242)):
            draw.line((x1, y1, x2, y2), fill=(255, 215, 130, 230), width=7)
    elif visual is None and any(word in key for word in ("heart", "emotion", "feel", "wellbeing", "kindness")):
        draw.ellipse((850, 292, 950, 392), fill=(245, 111, 145, 245))
        draw.ellipse((920, 292, 1020, 392), fill=(245, 111, 145, 245))
        draw.polygon([(852, 350), (1018, 350), (935, 482)],
                     fill=(245, 111, 145, 245))
        draw.ellipse((883, 322, 907, 346), fill=(255, 220, 230, 150))
    elif visual is None:
        draw.rounded_rectangle((805, 275, 1030, 455), radius=22,
                               fill=(91, 222, 190, 240))
        draw.rounded_rectangle((835, 248, 1060, 428), radius=22,
                               fill=(132, 119, 232, 245),
                               outline=(223, 224, 255, 110), width=2)
        draw.rounded_rectangle((865, 220, 1090, 400), radius=22,
                               fill=(242, 247, 255, 245))
        draw.rounded_rectangle((895, 263, 1060, 278), radius=6,
                               fill=(35, 67, 104, 255))
        draw.rounded_rectangle((895, 302, 1038, 311), radius=5,
                               fill=(126, 150, 181, 220))
        draw.rounded_rectangle((895, 329, 1050, 338), radius=5,
                               fill=(126, 150, 181, 220))
        draw.rounded_rectangle((895, 360, 985, 375), radius=7,
                               fill=(55, 190, 159, 255))

    # Footer with a restrained progress indicator.
    draw.text((78, 645), "LEARN  /  REFLECT  /  GROW",
              font=_font(13, True), fill=(132, 160, 190, 255))
    draw.text((1002, 645), "AURELORA AI",
              font=_font(12, True), fill=(132, 160, 190, 255))
    draw.rounded_rectangle((78, 670, 1202, 676), radius=3,
                           fill=(255, 255, 255, 25))
    progress_width = int(1124 * position / max(total, 1))
    draw.rounded_rectangle((78, 670, 78 + progress_width, 676), radius=3,
                           fill=(91, 231, 194, 255))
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
