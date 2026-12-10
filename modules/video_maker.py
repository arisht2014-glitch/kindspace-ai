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


def _render_mp4(plan, duration, narration_audio):
    """Render the visual slides and mix in the generated spoken narration."""
    try:
        import imageio_ffmpeg
    except ImportError as exc:
        raise RuntimeError("Video rendering package is missing. Add imageio-ffmpeg and redeploy.") from exc

    if not narration_audio:
        raise RuntimeError("Aurelora did not receive narration audio. Please approve voice generation again.")

    import io
    import wave

    with wave.open(io.BytesIO(narration_audio), "rb") as wav_file:
        audio_duration = wav_file.getnframes() / float(wav_file.getframerate())
    if audio_duration <= 0:
        raise RuntimeError("The generated voice track was empty. Please try again.")

    # Keep the chosen video length. Slightly speed up an overlong read, but
    # stop rather than heavily distorting speech if the script is much too long.
    tempo = max(1.0, audio_duration / float(duration))
    if tempo > 1.5:
        raise RuntimeError(
            "The narration is too long for the selected video length. "
            "Please shorten the scene narration and approve the video again."
        )

    with tempfile.TemporaryDirectory(prefix="aurelora_video_") as folder:
        work = Path(folder)
        slides = []
        scenes = plan["scenes"]
        for i, scene in enumerate(scenes, start=1):
            slide_path = work / f"scene_{i:02d}.png"
            _make_slide(scene["heading"], scene["caption"], i, len(scenes)).save(slide_path, "PNG", optimize=True)
            slides.append(slide_path)

        concat_file = work / "slides.txt"
        voice_file = work / "narration.wav"
        voice_file.write_bytes(narration_audio)
        each_duration = duration / len(slides)
        entries = []
        for path in slides:
            escaped = path.as_posix().replace("'", r"'\\''")
            entries.extend([f"file '{escaped}'", f"duration {each_duration:.4f}"])
        last = slides[-1].as_posix().replace("'", r"'\\''")
        entries.append(f"file '{last}'")
        concat_file.write_text(chr(10).join(entries), encoding="utf-8")

        output = work / "aurelora_video.mp4"
        audio_filters = []
        if tempo > 1.02:
            audio_filters.append(f"atempo={tempo:.3f}")
        # Keep the video at the selected length even when the speech finishes early.
        audio_filters.append(f"apad=pad_dur={duration}")
        command = [
            imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_file),
            "-i", str(voice_file),
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", "fps=24,scale=1280:720,format=yuv420p",
            "-af", ",".join(audio_filters),
            "-t", str(duration),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
            str(output),
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=300)
        if result.returncode or not output.exists() or output.stat().st_size < 5000:
            detail = (result.stderr or result.stdout or "FFmpeg did not create an MP4.")[-1600:]
            raise RuntimeError(f"Video rendering failed: {detail}")
        return output.read_bytes()

def render_video_maker(
    call_gemini,
    parse_json_response,
    generate_voice_audio,
    transcribe_voice_recording,
):
    st.markdown("# 🎬 Aurelora Video Maker")
    st.write("Create a 30–60 second educational video with spoken narration.")
    st.info(
        "Choose a length, then tell Aurelora what you want your video to be about. "
        "**Review the script before pressing “Approve & create video”.**"
    )

    duration = st.select_slider(
        "Choose video length",
        options=list(ALLOWED_DURATIONS),
        value=st.session_state.get("aur_video_duration_picker", 45),
        format_func=lambda x: f"{x} seconds",
        key="aur_video_duration_picker",
    )
    st.caption("Your message can be typed or recorded with the microphone.")

    chat_submission = st.chat_input(
        "Tell Aurelora what video you'd like to create…",
        max_chars=500,
        key="aur_video_topic_chat_input",
        accept_audio=True,
        audio_sample_rate=16000,
    )

    if chat_submission is not None:
        topic = (getattr(chat_submission, "text", "") or "").strip()
        audio_recording = getattr(chat_submission, "audio", None)

        if audio_recording is not None:
            try:
                with st.spinner("Transcribing your idea…"):
                    transcript = transcribe_voice_recording(audio_recording)
                topic = chr(10).join(part for part in [topic, transcript] if part).strip()
            except ValueError as exc:
                st.warning(str(exc))
                topic = ""
            except Exception:
                st.error("I couldn't understand that recording. Please try again or type your idea.")
                topic = ""

        if not topic:
            if audio_recording is None:
                st.warning("Please type or record a video idea first.")
        else:
            st.session_state["aur_video_topic"] = topic
            st.session_state["aur_video_duration"] = int(duration)
            st.session_state["aur_video_plan"] = None
            st.session_state["aur_video_ready"] = None
            st.session_state.pop("aur_video_output_signature", None)
            messages = st.session_state.setdefault("aur_video_chat_messages", [])
            messages.append({"role": "user", "content": topic})
            st.session_state["aur_video_chat_messages"] = messages[-10:]

            scene_count = _scene_count(duration)
            target_words = int(duration * 2.0)
            words_per_scene = max(12, round(target_words / scene_count))
            prompt = (
                "You are Aurelora AI's student-friendly educational video script writer. "
                f"Topic: {json.dumps(topic, ensure_ascii=False)}. "
                f"Create a spoken educational video script for exactly {duration} seconds with exactly {scene_count} scenes. "
                f"Aim for about {target_words} spoken narration words in total, roughly {words_per_scene} words per scene, "
                "so the voice can comfortably fit the selected duration. "
                "Return only JSON with keys title and scenes. Each scene must contain heading, caption, narration. "
                "Keep each on-screen caption to 12 words or fewer. Narration should sound natural when spoken aloud, "
                "with clear sentences and punctuation. Make it warm, factual, practical and age-appropriate. "
                "Finish with one helpful takeaway. Do not include dangerous instructions, graphic content, shaming, "
                "diagnoses, unsupported claims, personal data, or instructions to reveal private information."
            )
            try:
                with st.spinner("Aurelora is preparing your video script…"):
                    raw = call_gemini(prompt, json_mode=True)
                    plan = _validate_plan(parse_json_response(raw), int(duration))
                st.session_state["aur_video_plan"] = plan
                messages = st.session_state.get("aur_video_chat_messages", [])
                messages.append({
                    "role": "assistant",
                    "content": (
                        f"I've prepared a script for a {duration}-second video. "
                        "Review the scenes below, make any edits, then approve it to create the narrated video."
                    ),
                })
                st.session_state["aur_video_chat_messages"] = messages[-10:]
                st.success("Your video script is ready for review.")
            except Exception as exc:
                st.error(f"Could not create the script: {exc}")

    for message in st.session_state.get("aur_video_chat_messages", []):
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    plan = st.session_state.get("aur_video_plan")
    if not plan:
        st.markdown("#### What happens next")
        st.markdown(chr(10).join([
            "1. Choose any length from 30 to 60 seconds.",
            "2. Tell Aurelora your video idea in the chat box above.",
            "3. Review the generated scenes and narration.",
            "4. Approve the script to create a video with spoken voice audio.",
        ]))
        return

    revision = st.session_state.get("aur_video_revision", 0) + 1
    if st.session_state.get("aur_video_plan_revision") != revision:
        st.session_state["aur_video_revision"] = revision
        st.session_state["aur_video_plan_revision"] = revision
    revision = st.session_state.get("aur_video_revision", 1)

    st.divider()
    st.subheader("1. Review and edit the script")
    st.caption(
        f"Topic: {st.session_state.get('aur_video_topic', '')} · "
        f"Length: {st.session_state.get('aur_video_duration', 45)} seconds"
    )
    title = st.text_input("Video title", value=plan["title"], key=f"aur_video_title_{revision}")
    edited_scenes = []
    for index, scene in enumerate(plan["scenes"]):
        with st.expander(f"Scene {index + 1}: {scene['heading']}", expanded=(index == 0)):
            heading = st.text_input(
                "Scene heading", value=scene["heading"],
                key=f"aur_video_heading_{revision}_{index}",
            )
            caption = st.text_area(
                "On-screen caption", value=scene["caption"],
                height=80, key=f"aur_video_caption_{revision}_{index}",
            )
            narration = st.text_area(
                "Spoken narration", value=scene["narration"],
                height=90, key=f"aur_video_narration_{revision}_{index}",
            )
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
        "Pressing the button confirms that you have reviewed the script and gives "
        "Aurelora permission to generate the voice narration and create the video."
    )
    create_clicked = st.button(
        "Approve & create video",
        type="primary",
        key=f"aur_video_create_{revision}_{signature}",
    )
    if create_clicked:
        if not edited_plan["title"] or any(
            not scene["heading"] or not scene["caption"] or not scene["narration"]
            for scene in edited_scenes
        ):
            st.error("Please complete the title, scene headings, captions and narration before creating the video.")
        else:
            try:
                narration_text = " ".join(scene["narration"] for scene in edited_scenes)
                with st.spinner("Generating the voice narration…"):
                    narration_audio = generate_voice_audio(narration_text)
                with st.spinner("Creating your narrated MP4…"):
                    video_bytes = _render_mp4(
                        edited_plan,
                        int(st.session_state["aur_video_duration"]),
                        narration_audio,
                    )
                st.session_state["aur_video_ready"] = video_bytes
                st.session_state["aur_video_filename"] = re.sub(
                    r"[^A-Za-z0-9_-]+", "_", edited_plan["title"]
                ).strip("_")[:60] or "aurelora_video"
                st.session_state["aur_video_output_signature"] = signature
            except Exception as exc:
                st.error(f"Could not create the narrated video: {exc}")

    if (
        st.session_state.get("aur_video_ready")
        and st.session_state.get("aur_video_output_signature") == signature
    ):
        st.divider()
        st.subheader("3. Your video is ready")
        video_bytes = st.session_state["aur_video_ready"]
        st.video(video_bytes, format="video/mp4")
        st.download_button(
            "⬇️ Download narrated MP4",
            data=video_bytes,
            file_name=st.session_state.get("aur_video_filename", "aurelora_video") + ".mp4",
            mime="video/mp4",
            type="primary",
        )
        st.caption(
            "Your 16:9 video includes spoken narration and on-screen captions. "
            "The voice is generated from the narration you reviewed above."
        )
