"""Aurelora AI presentation-style video creator with polished slides and AI narration."""
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

import streamlit as st
from PIL import Image, ImageDraw, ImageFont, ImageOps

ALLOWED_DURATIONS = (30, 45, 60)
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
    """Render a polished 16:9 presentation slide with a topic-inspired vector visual."""
    image = Image.new("RGB", (WIDTH, HEIGHT), "#081426")
    draw = ImageDraw.Draw(image, "RGBA")

    # Deep navy gradient with soft ambient colour fields.
    for y in range(HEIGHT):
        t = y / HEIGHT
        draw.line((0, y, WIDTH, y),
                  fill=(int(7 + 7*t), int(17 + 15*t), int(37 + 24*t), 255))
    draw.ellipse((820, -310, 1450, 320), fill=(103, 75, 210, 48))
    draw.ellipse((850, 470, 1430, 1050), fill=(16, 190, 166, 30))
    draw.rectangle((0, 0, 14, HEIGHT), fill=(79, 224, 190, 255))

    # Top brand bar.
    draw.rounded_rectangle((62, 42, 1218, 112), radius=20,
                           fill=(255, 255, 255, 13),
                           outline=(210, 231, 255, 35), width=1)
    draw.ellipse((86, 62, 116, 92), fill=(91, 231, 194, 255))
    draw.text((132, 60), "AURELORA", font=_font(24, True), fill=(245, 250, 255, 255))
    draw.text((284, 65), "AI PRESENTATION", font=_font(16, True), fill=(155, 178, 211, 255))
    draw.text((1080, 65), f"{position:02d}  /  {total:02d}",
              font=_font(19, True), fill=(208, 224, 247, 255))

    # Main content card and visual panel.
    draw.rounded_rectangle((62, 142, 1218, 632), radius=30,
                           fill=(14, 29, 56, 220),
                           outline=(195, 220, 255, 35), width=2)
    draw.rounded_rectangle((92, 181, 655, 590), radius=24,
                           fill=(255, 255, 255, 8),
                           outline=(205, 225, 255, 24), width=1)

    # Section marker and headline.
    draw.rounded_rectangle((124, 211, 300, 250), radius=18,
                           fill=(44, 194, 164, 35),
                           outline=(91, 231, 194, 100), width=1)
    draw.text((145, 220), f"KEY IDEA  {position:02d}",
              font=_font(15, True), fill=(119, 245, 213, 255))

    heading_font = _font(43, True)
    heading_lines = _wrap(draw, title, heading_font, 475)[:3]
    y = 284
    for line in heading_lines:
        draw.text((124, y), line, font=heading_font, fill=(250, 252, 255, 255))
        y += 57

    caption_font = _font(25)
    caption_lines = _wrap(draw, caption, caption_font, 475)[:5]
    y = min(max(y + 16, 440), 465)
    for line in caption_lines:
        draw.text((126, y), line, font=caption_font, fill=(194, 211, 235, 255))
        y += 36

    # Right-side visual: a topic-sensitive vector illustration, not a stock image.
    cx, cy = 920, 382
    draw.rounded_rectangle((704, 181, 1178, 590), radius=26,
                           fill=(25, 47, 83, 190),
                           outline=(160, 199, 244, 48), width=2)
    draw.ellipse((790, 245, 1050, 505), fill=(80, 207, 184, 24),
                 outline=(102, 235, 207, 95), width=3)

    if visual is not None:
        try:
            visual = ImageOps.fit(visual.convert("RGB"), (474, 409), method=Image.Resampling.LANCZOS)
            mask = Image.new("L", (474, 409), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, 473, 408), radius=26, fill=255)
            image.paste(visual, (704, 181), mask)
            overlay = Image.new("RGBA", (474, 66), (5, 16, 34, 150))
            image.paste(overlay, (704, 524), overlay)
            draw = ImageDraw.Draw(image, "RGBA")
            draw.text((730, 545), "VISUAL STORY", font=_font(14, True), fill=(240, 249, 255, 240))
        except Exception:
            visual = None

    key = (title + " " + caption).lower()
    if visual is None and any(word in key for word in ("safe", "protect", "shield", "cyber", "privacy", "secure")):
        # Shield with a check mark.
        pts = [(cx, 270), (1000, 300), (990, 405), (cx, 470), (850, 405), (840, 300)]
        draw.polygon(pts, fill=(72, 206, 178, 235))
        draw.line((875, 372, 910, 407, 970, 335), fill=(8, 42, 58, 255), width=15)
    elif visual is None and any(word in key for word in ("talk", "communicat", "kind", "bully", "chat", "speak")):
        # Conversation cards.
        draw.rounded_rectangle((790, 285, 1005, 390), radius=25,
                               fill=(93, 222, 194, 245))
        draw.polygon([(835, 382), (820, 416), (875, 390)], fill=(93, 222, 194, 245))
        for yy in (315, 340, 365):
            draw.rounded_rectangle((830, yy, 955, yy + 7), radius=4, fill=(13, 57, 70, 210))
        draw.rounded_rectangle((880, 400, 1050, 472), radius=20,
                               fill=(147, 128, 239, 235))
        draw.polygon([(1015, 465), (1042, 491), (1044, 458)], fill=(147, 128, 239, 235))
    elif visual is None and any(word in key for word in ("learn", "idea", "think", "understand", "brain", "knowledge")):
        # Lightbulb.
        draw.ellipse((850, 265, 1000, 415), fill=(255, 206, 102, 245))
        draw.rounded_rectangle((890, 395, 960, 445), radius=12, fill=(255, 206, 102, 255))
        draw.rounded_rectangle((898, 450, 952, 465), radius=7, fill=(232, 241, 255, 230))
        for x1, y1, x2, y2 in [(925, 225, 925, 250), (820, 285, 845, 300),
                               (1005, 285, 1030, 300), (845, 225, 865, 245),
                               (985, 225, 1005, 245)]:
            draw.line((x1, y1, x2, y2), fill=(255, 215, 130, 230), width=7)
    elif visual is None and any(word in key for word in ("heart", "emotion", "feel", "wellbeing", "kindness")):
        # Heart motif.
        draw.ellipse((840, 290, 940, 395), fill=(245, 111, 145, 245))
        draw.ellipse((910, 290, 1010, 395), fill=(245, 111, 145, 245))
        draw.polygon([(842, 350), (1008, 350), (925, 475)], fill=(245, 111, 145, 245))
        draw.ellipse((875, 325, 900, 350), fill=(255, 220, 230, 150))
    elif visual is None:
        # Layered presentation tiles for general topics.
        draw.rounded_rectangle((810, 275, 1015, 445), radius=22,
                               fill=(91, 222, 190, 240))
        draw.rounded_rectangle((835, 250, 1040, 420), radius=22,
                               fill=(132, 119, 232, 245),
                               outline=(223, 224, 255, 110), width=2)
        draw.rounded_rectangle((860, 225, 1065, 395), radius=22,
                               fill=(242, 247, 255, 245))
        draw.rounded_rectangle((890, 265, 1035, 279), radius=6,
                               fill=(35, 67, 104, 255))
        draw.rounded_rectangle((890, 300, 1015, 309), radius=5,
                               fill=(126, 150, 181, 220))
        draw.rounded_rectangle((890, 325, 1028, 334), radius=5,
                               fill=(126, 150, 181, 220))
        draw.rounded_rectangle((890, 355, 965, 370), radius=7,
                               fill=(55, 190, 159, 255))

    # Bottom footer and progress.
    draw.text((92, 655), "LEARN  •  REFLECT  •  GROW",
              font=_font(15, True), fill=(145, 177, 208, 255))
    draw.rounded_rectangle((930, 661, 1185, 670), radius=5,
                           fill=(255, 255, 255, 35))
    draw.rounded_rectangle((930, 661, 930 + int(255 * position / total), 670),
                           radius=5, fill=(91, 231, 194, 255))
    return image


def _validate_plan(raw_data, duration):
    if not isinstance(raw_data, dict):
        raise ValueError("The AI did not return a valid script. Please try again.")
    expected = {30: 4, 45: 5, 60: 6}[duration]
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


def _render_mp4(plan, duration, generate_presentation_image=None):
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

def render_video_maker(call_gemini, parse_json_response, generate_presentation_image=None):
    st.markdown("# 🎬 Aurelora PPT Video Creator")
    st.write("Turn any topic into a presentation-style video with AI voice narration.")
    st.info("Aurelora automatically writes the slides, creates the voice-over and renders your MP4. No approval step is required.")

    with st.form("aurelora_video_topic_form"):
        topic = st.text_input("Enter your video topic", max_chars=180,
                              placeholder="Example: How to stop cyberbullying")
        duration = st.select_slider("Choose video length", options=list(ALLOWED_DURATIONS),
                                     value=45, format_func=lambda x: f"{x} seconds")
        make_video = st.form_submit_button("✨ Create my video", type="primary")

    if make_video:
        if not topic.strip():
            st.warning("Please enter a topic first.")
        else:
            scene_count = {30: 4, 45: 5, 60: 6}[int(duration)]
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
                with st.spinner("Aurelora is writing your slides and preparing the voice-over..."):
                    raw = call_gemini(prompt, json_mode=True)
                    plan = _validate_plan(parse_json_response(raw), int(duration))
                st.session_state["aur_video_plan"] = plan
                st.session_state["aur_video_topic"] = topic.strip()
                st.session_state["aur_video_duration"] = int(duration)
                with st.spinner("🎙️ Creating AI narration and rendering your video. This may take a minute..."):
                    video_bytes = _render_mp4(plan, int(duration), generate_presentation_image)
                st.session_state["aur_video_ready"] = video_bytes
                st.session_state["aur_video_filename"] = re.sub(
                    r"[^A-Za-z0-9_-]+", "_", plan["title"]
                ).strip("_")[:60] or "aurelora_video"
                st.success("Your video with AI voice narration is ready!")
            except Exception as exc:
                st.error(f"Could not create the video: {exc}")

    plan = st.session_state.get("aur_video_plan")
    video_bytes = st.session_state.get("aur_video_ready")
    if video_bytes:
        st.divider()
        st.subheader("🎬 Your video is ready")
        st.video(video_bytes, format="video/mp4")
        st.download_button(
            "⬇️ Download video with audio (MP4)",
            data=video_bytes,
            file_name=st.session_state.get("aur_video_filename", "aurelora_video") + ".mp4",
            mime="video/mp4",
            type="primary",
        )
        if plan:
            with st.expander("View the generated slide script"):
                for index, scene in enumerate(plan["scenes"], start=1):
                    st.markdown(f"**Slide {index}: {scene['heading']}**")
                    st.write(scene["caption"])
                    st.caption("Voice-over: " + scene["narration"])
    else:
        st.markdown("#### How it works")
        st.markdown("1. Enter a topic and choose a video length.\\n2. Aurelora writes the presentation slides and narration.\\n3. It automatically creates the voice-over and renders the MP4.\\n4. Preview and download your video.")
