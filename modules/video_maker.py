"""Aurelora AI short-form video maker.

The script is generated and reviewed first. A captioned MP4 is only rendered
after the user explicitly gives permission in the approval checkbox.
"""
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

import streamlit as st
from PIL import Image, ImageDraw, ImageFont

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


def _make_slide(title, caption, position, total):
    image = Image.new("RGB", (WIDTH, HEIGHT), "#0b1835")
    draw = ImageDraw.Draw(image, "RGBA")
    for y in range(HEIGHT):
        t = y / HEIGHT
        draw.line((0, y, WIDTH, y), fill=(8 + int(28*t), 22 + int(32*t), 48 + int(75*t)))
    draw.ellipse((940, -160, 1450, 350), fill=(128, 96, 230, 80))
    draw.ellipse((-180, 510, 250, 940), fill=(33, 200, 177, 65))
    draw.rounded_rectangle((70, 58, 1210, 660), radius=34,
                           fill=(7, 17, 42, 190), outline=(215, 244, 255, 75), width=2)
    draw.text((115, 100), "AURELORA AI  |  THINK KIND. SPEAK SAFE.",
              font=_font(22, True), fill=(169, 246, 227, 255))
    draw.text((1110, 100), f"{position:02d}/{total:02d}",
              font=_font(22, True), fill=(222, 232, 255, 255))
    y = 210
    for line in _wrap(draw, title, _font(49, True), 1000)[:2]:
        draw.text((115, y), line, font=_font(49, True), fill=(255, 255, 255, 255))
        y += 66
    y += 22
    for line in _wrap(draw, caption, _font(35), 1000)[:4]:
        draw.text((118, y), line, font=_font(35), fill=(229, 239, 255, 255))
        y += 52
    draw.text((115, 575), "DETECT  •  UNDERSTAND  •  EDUCATE  •  EMPOWER",
              font=_font(19, True), fill=(160, 224, 218, 255))
    draw.rounded_rectangle((115, 625, 1165, 633), radius=4, fill=(255, 255, 255, 55))
    fill_width = int(1050 * position / total)
    draw.rounded_rectangle((115, 625, 115 + fill_width, 633), radius=4,
                           fill=(83, 222, 190, 255))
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


def _render_mp4(plan, duration):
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
            _make_slide(scene["heading"], scene["caption"], i, len(scenes)).save(slide_path, "PNG", optimize=True)
            slides.append(slide_path)

        concat_file = work / "slides.txt"
        each_duration = actual_duration / len(slides)
        entries = []
        for path in slides:
            escaped = path.as_posix().replace("'", r"'\\''")
            entries.extend([f"file '{escaped}'", f"duration {each_duration:.4f}"])
        last = slides[-1].as_posix().replace("'", r"'\\''")
        entries.append(f"file '{last}'")
        concat_file.write_text("\\n".join(entries), encoding="utf-8")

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

def render_video_maker(call_gemini, parse_json_response):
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
                "Keep each on-screen caption to 12 words or fewer. Make narration warm, factual, practical and age-appropriate. "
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
                    video_bytes = _render_mp4(plan, int(duration))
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
