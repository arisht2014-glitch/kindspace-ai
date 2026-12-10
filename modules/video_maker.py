"""Aurelora AI short-form video maker.

The script is generated and reviewed first. A captioned MP4 is only rendered
after the user explicitly approves creation with the final button.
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


def _scene_count(duration):
    """Use 4–6 scenes depending on the selected 30–60 second duration."""
    duration = int(duration)
    if duration < 30 or duration > 60:
        raise ValueError("Choose a video length between 30 and 60 seconds.")
    return min(6, 4 + (duration - 30) // 15)


def _validate_plan(raw_data, duration):
    if not isinstance(raw_data, dict):
        raise ValueError("The AI did not return a valid script. Please try again.")
    expected = _scene_count(duration)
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
        import imageio_ffmpeg
    except ImportError as exc:
        raise RuntimeError("Video rendering package is missing. Add imageio-ffmpeg and redeploy.") from exc

    with tempfile.TemporaryDirectory(prefix="aurelora_video_") as folder:
        work = Path(folder)
        slides = []
        scenes = plan["scenes"]
        for i, scene in enumerate(scenes, start=1):
            slide_path = work / f"scene_{i:02d}.png"
            _make_slide(scene["heading"], scene["caption"], i, len(scenes)).save(slide_path, "PNG", optimize=True)
            slides.append(slide_path)

        concat_file = work / "slides.txt"
        each_duration = duration / len(slides)
        entries = []
        for path in slides:
            escaped = path.as_posix().replace("'", r"'\''")
            entries.extend([f"file '{escaped}'", f"duration {each_duration:.4f}"])
        last = slides[-1].as_posix().replace("'", r"'\''")
        entries.append(f"file '{last}'")
        concat_file.write_text("\n".join(entries), encoding="utf-8")

        output = work / "aurelora_video.mp4"
        command = [
            imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_file),
            "-vf", "fps=24,scale=1280:720,format=yuv420p",
            "-t", str(duration), "-an", "-c:v", "libx264",
            "-preset", "veryfast", "-crf", "24", "-movflags", "+faststart", str(output),
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=240)
        if result.returncode or not output.exists() or output.stat().st_size < 5000:
            detail = (result.stderr or result.stdout or "FFmpeg did not create an MP4.")[-1600:]
            raise RuntimeError(f"Video rendering failed: {detail}")
        return output.read_bytes()


def render_video_maker(call_gemini, parse_json_response):
    st.markdown("# 🎬 Aurelora Video Maker")
    st.write("Create a 30–60 second educational explainer from a topic you choose.")
    st.info(
        "Aurelora creates a script preview first. **Review it, then press “Approve & create video” "
        "to give permission and start rendering.**"
    )

    with st.form("aurelora_video_topic_form"):
        topic = st.text_input("Enter your video topic", max_chars=180,
                              placeholder="Example: How to stop cyberbullying")
        duration = st.select_slider("Choose video length", options=list(ALLOWED_DURATIONS),
                                     value=45, format_func=lambda x: f"{x} seconds")
        make_script = st.form_submit_button("Generate script for review", type="primary")

    if make_script:
        if not topic.strip():
            st.warning("Please enter a topic first.")
        else:
            scene_count = _scene_count(duration)
            prompt = (
                "You are Aurelora AI's student-friendly educational video script writer. "
                f"Topic: {json.dumps(topic.strip(), ensure_ascii=False)}. "
                f"Create a script for a {duration}-second video with exactly {scene_count} scenes. "
                "Return only JSON with keys title and scenes. Each scene must contain heading, caption, narration. "
                "Keep each on-screen caption to 12 words or fewer. Make narration warm, factual, practical and age-appropriate. "
                "Finish with one helpful takeaway. Do not include dangerous instructions, graphic content, shaming, "
                "diagnoses, unsupported claims, or personal data."
            )
            try:
                with st.spinner("Aurelora is preparing your script..."):
                    raw = call_gemini(prompt, json_mode=True)
                    plan = _validate_plan(parse_json_response(raw), int(duration))
                st.session_state["aur_video_plan"] = plan
                st.session_state["aur_video_topic"] = topic.strip()
                st.session_state["aur_video_duration"] = int(duration)
                st.session_state["aur_video_ready"] = None
                st.session_state["aur_video_revision"] = st.session_state.get("aur_video_revision", 0) + 1
                st.success("Script created. Please review each scene before approving.")
            except Exception as exc:
                st.error(f"Could not create the script: {exc}")

    plan = st.session_state.get("aur_video_plan")
    if not plan:
        st.markdown("#### How it works")
        st.markdown("1. Enter a topic and choose 30, 45 or 60 seconds.\n2. Review and edit the AI-generated scenes.\n3. Press “Approve & create video” to give permission.\n4. Download the captioned MP4.")
        return

    revision = st.session_state.get("aur_video_revision", 1)
    st.divider()
    st.subheader("1. Review and edit the script")
    st.caption(f"Topic: {st.session_state.get('aur_video_topic', '')} · "
               f"Length: {st.session_state.get('aur_video_duration', 45)} seconds")
    title = st.text_input("Video title", value=plan["title"], key=f"aur_video_title_{revision}")
    edited_scenes = []
    for index, scene in enumerate(plan["scenes"]):
        with st.expander(f"Scene {index + 1}: {scene['heading']}", expanded=(index == 0)):
            heading = st.text_input("Scene heading", value=scene["heading"],
                                    key=f"aur_video_heading_{revision}_{index}")
            caption = st.text_area("On-screen caption", value=scene["caption"],
                                   height=80, key=f"aur_video_caption_{revision}_{index}")
            narration = st.text_area("Narration script (review copy)", value=scene["narration"],
                                     height=90, key=f"aur_video_narration_{revision}_{index}")
            edited_scenes.append({
                "heading": heading.strip(),
                "caption": caption.strip(),
                "narration": narration.strip(),
            })

    edited_plan = {"title": title.strip(), "scenes": edited_scenes}
    signature = hashlib.sha256(
        json.dumps(edited_plan, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()[:12]

    st.subheader("2. Permission before video creation")
    st.caption(
        "Pressing the button below confirms that you have reviewed this script "
        "and gives Aurelora AI permission to create the video."
    )
    create_clicked = st.button(
        "Approve & create video",
        type="primary",
        key=f"aur_video_create_{revision}_{signature}",
    )
    if create_clicked:
        if not edited_plan["title"] or any(not s["heading"] or not s["caption"] for s in edited_scenes):
            st.error("Please complete the title, scene headings and captions before creating the video.")
        else:
            try:
                with st.spinner("Creating your captioned MP4..."):
                    video_bytes = _render_mp4(edited_plan, int(st.session_state["aur_video_duration"]))
                st.session_state["aur_video_ready"] = video_bytes
                st.session_state["aur_video_filename"] = re.sub(
                    r"[^A-Za-z0-9_-]+", "_", edited_plan["title"]
                ).strip("_")[:60] or "aurelora_video"
                st.session_state["aur_video_output_signature"] = signature
            except Exception as exc:
                st.error(str(exc))

    if st.session_state.get("aur_video_ready") and st.session_state.get("aur_video_output_signature") == signature:
        st.divider()
        st.subheader("3. Your video is ready")
        video_bytes = st.session_state["aur_video_ready"]
        st.video(video_bytes, format="video/mp4")
        st.download_button(
            "⬇️ Download MP4",
            data=video_bytes,
            file_name=st.session_state.get("aur_video_filename", "aurelora_video") + ".mp4",
            mime="video/mp4",
            type="primary",
        )
        st.caption("This first version exports a captioned 16:9 MP4 without voice audio. The narration script is included above for review.")
