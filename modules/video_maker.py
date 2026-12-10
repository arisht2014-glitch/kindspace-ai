"""Aurelora AI short-form video maker.

The script is generated and reviewed first. A narrated, captioned MP4 is only rendered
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



def _stable_colour(label, offset=0):
    digest = hashlib.sha256((str(label) + str(offset)).encode("utf-8")).digest()
    palette = [(64, 142, 218), (151, 92, 197), (36, 160, 130), (224, 139, 73), (80, 116, 190)]
    return palette[digest[0] % len(palette)]


def _draw_story_character(draw, x, ground_y, colour, phase, action, label, scale=1.0, facing=1):
    """Draw a friendly 2D character with a continuously animated walk/gesture cycle."""
    import math

    bob = math.sin(phase * 2.0) * 4 * scale
    x = int(x)
    ground_y = int(ground_y + bob)
    skin = (246, 194, 158)
    dark = (36, 48, 72)
    head_x, head_y = x, ground_y - int(128 * scale)
    head_r = int(29 * scale)

    draw.ellipse(
        (x - 35*scale, ground_y - 4*scale, x + 35*scale, ground_y + 9*scale),
        fill=(20, 37, 54, 50),
    )
    # Legs move in opposite phases to create a visible walking cycle.
    stride = math.sin(phase * 2.0) * 15 * scale
    hip_y = ground_y - int(48 * scale)
    draw.line((x - 9*scale, hip_y, x - 11*scale - stride, ground_y - 1*scale),
              fill=dark, width=max(4, int(8*scale)))
    draw.line((x + 9*scale, hip_y, x + 11*scale + stride, ground_y - 1*scale),
              fill=dark, width=max(4, int(8*scale)))
    draw.ellipse((x - 24*scale - stride, ground_y - 7*scale, x - 4*scale - stride, ground_y + 3*scale),
                 fill=(38, 48, 66))
    draw.ellipse((x + 4*scale + stride, ground_y - 7*scale, x + 24*scale + stride, ground_y + 3*scale),
                 fill=(38, 48, 66))

    torso_top = ground_y - int(112 * scale)
    torso_bottom = ground_y - int(43 * scale)
    draw.rounded_rectangle(
        (x - 25*scale, torso_top, x + 25*scale, torso_bottom),
        radius=int(16*scale), fill=colour, outline=(255, 255, 255), width=max(1, int(2*scale)),
    )

    swing = math.sin(phase * 2.0) * 19 * scale
    shoulder_y = ground_y - int(98 * scale)
    if action == "wave":
        left_elbow = (x - 48*scale, shoulder_y - 8*scale)
        left_hand = (x - 58*scale, shoulder_y - 39*scale - abs(swing))
        right_elbow = (x + 42*scale, shoulder_y - 23*scale)
        right_hand = (x + 48*scale, shoulder_y - 48*scale - abs(swing))
    elif action in ("celebrate", "surprise"):
        left_elbow = (x - 41*scale, shoulder_y - 31*scale)
        left_hand = (x - 55*scale, shoulder_y - 58*scale - abs(swing))
        right_elbow = (x + 41*scale, shoulder_y - 31*scale)
        right_hand = (x + 55*scale, shoulder_y - 58*scale - abs(swing))
    elif action == "think":
        left_elbow = (x - 43*scale, shoulder_y - 3*scale)
        left_hand = (x - 50*scale, shoulder_y + 8*scale)
        right_elbow = (x + 27*scale, shoulder_y - 33*scale)
        right_hand = (x + 35*scale, head_y + 4*scale)
    elif action == "help":
        left_elbow = (x - 43*scale, shoulder_y - 13*scale)
        left_hand = (x - 64*scale, shoulder_y - 20*scale)
        right_elbow = (x + 43*scale, shoulder_y - 13*scale)
        right_hand = (x + 64*scale, shoulder_y - 20*scale)
    else:
        left_elbow = (x - 40*scale, shoulder_y + swing*0.5)
        left_hand = (x - 48*scale, shoulder_y + 19*scale + swing)
        right_elbow = (x + 40*scale, shoulder_y - swing*0.5)
        right_hand = (x + 48*scale, shoulder_y + 19*scale - swing)

    for elbow, hand in ((left_elbow, left_hand), (right_elbow, right_hand)):
        shoulder = (x + ( -22 if elbow[0] < x else 22)*scale, shoulder_y)
        draw.line((shoulder, elbow, hand), fill=skin, width=max(4, int(9*scale)), joint="curve")
        hx, hy = hand
        draw.ellipse((hx - 7*scale, hy - 7*scale, hx + 7*scale, hy + 7*scale), fill=skin)

    draw.ellipse((head_x-head_r, head_y-head_r, head_x+head_r, head_y+head_r),
                 fill=skin, outline=(255, 255, 255), width=max(1, int(2*scale)))
    # Simple hair cap and facial features make the figure read as a cartoon character.
    draw.arc((head_x-head_r, head_y-head_r-5*scale, head_x+head_r, head_y+head_r*0.55),
             start=180, end=355, fill=(53, 45, 67), width=max(4, int(9*scale)))
    eye_y = head_y - 2*scale
    draw.ellipse((head_x - 11*scale, eye_y, head_x - 6*scale, eye_y + 6*scale), fill=dark)
    draw.ellipse((head_x + 6*scale, eye_y, head_x + 11*scale, eye_y + 6*scale), fill=dark)
    smile = 9*scale if action not in ("think", "surprise") else 4*scale
    draw.arc((head_x - 10*scale, head_y + 5*scale, head_x + 10*scale, head_y + 5*scale + smile*2),
             start=10, end=170, fill=(130, 65, 67), width=max(2, int(2*scale)))
    if label:
        label_font = _font(max(12, int(15*scale)), True)
        label_width = draw.textbbox((0, 0), label, font=label_font)[2]
        draw.rounded_rectangle(
            (x - label_width/2 - 12, ground_y + 9, x + label_width/2 + 12, ground_y + 34),
            radius=10, fill=(255, 255, 255, 225),
        )
        draw.text((x - label_width/2, ground_y + 12), label, font=label_font, fill=(38, 53, 75))


def _make_animated_story_frame(scene, position, total, frame_index, frames_per_scene):
    """Create one frame of a moving 2D story animation."""
    import math

    width, height = 960, 540
    local = (frame_index % frames_per_scene) / max(1, frames_per_scene - 1)
    phase = local * math.tau
    setting = (scene.get("setting") or "").lower()
    action_text = (scene.get("visual_action") or scene.get("heading") or "").lower()
    action = "walk"
    if any(word in action_text for word in ("wave", "greet", "hello")):
        action = "wave"
    elif any(word in action_text for word in ("think", "wonder", "decide", "question")):
        action = "think"
    elif any(word in action_text for word in ("celebrate", "success", "win", "happy", "smile")):
        action = "celebrate"
    elif any(word in action_text for word in ("surprise", "discover", "realise", "realize")):
        action = "surprise"
    elif any(word in action_text for word in ("help", "support", "share", "together", "comfort")):
        action = "help"

    image = Image.new("RGB", (width, height), (139, 207, 235))
    draw = ImageDraw.Draw(image, "RGBA")
    # Storybook sky, softly drifting clouds and a gently pulsing sun.
    for y in range(0, 330, 3):
        blend = y / 330
        colour = (int(126 + 78*blend), int(190 + 43*blend), int(236 - 25*blend))
        draw.rectangle((0, y, width, y+3), fill=colour)
    cloud_x = int((local * 100) % 1150) - 100
    for offset in (0, 220, 500):
        cx = (cloud_x + offset) % 1100 - 80
        cy = 80 + (offset % 3) * 17
        draw.ellipse((cx, cy, cx+85, cy+34), fill=(255, 255, 255, 220))
        draw.ellipse((cx+18, cy-17, cx+61, cy+34), fill=(255, 255, 255, 230))
        draw.ellipse((cx+48, cy-10, cx+95, cy+34), fill=(255, 255, 255, 220))
    sun_pulse = int(4 + 3*math.sin(phase))
    draw.ellipse((805-sun_pulse, 45-sun_pulse, 865+sun_pulse, 105+sun_pulse), fill=(255, 218, 111, 240))

    if any(word in setting for word in ("school", "class", "library", "lesson")):
        draw.rectangle((48, 190, 315, 373), fill=(244, 224, 181), outline=(255, 255, 255), width=4)
        draw.polygon([(28, 194), (182, 105), (337, 194)], fill=(196, 104, 93))
        for wx in (88, 205):
            draw.rectangle((wx, 232, wx+62, 298), fill=(119, 190, 221), outline=(255, 255, 255), width=4)
        draw.rectangle((135, 310, 218, 373), fill=(117, 82, 72))
    elif any(word in setting for word in ("online", "digital", "computer", "phone", "internet")):
        draw.rounded_rectangle((65, 190, 300, 340), radius=16, fill=(43, 66, 104), outline=(235, 248, 255), width=5)
        draw.rounded_rectangle((82, 207, 283, 319), radius=9, fill=(105, 184, 209))
        draw.ellipse((155, 238, 211, 294), fill=(255, 255, 255, 100))
        draw.rectangle((169, 338, 198, 368), fill=(43, 66, 104))
        draw.rounded_rectangle((127, 366, 242, 378), radius=7, fill=(43, 66, 104))
    else:
        # Park/home setting with trees, grass and a simple path.
        draw.ellipse((42, 190, 190, 390), fill=(68, 147, 100))
        draw.rectangle((101, 285, 130, 414), fill=(117, 82, 60))
        draw.ellipse((715, 190, 865, 394), fill=(83, 161, 109))
        draw.rectangle((778, 285, 806, 416), fill=(117, 82, 60))

    draw.rectangle((0, 380, width, height), fill=(96, 173, 115))
    draw.ellipse((340, 385, 680, 500), fill=(178, 205, 143, 160))
    # Add a small relevant prop that floats/bobs to make the story visually legible.
    prop_label = "IDEA"
    if any(word in action_text for word in ("phone", "message", "online", "chat", "screen")):
        prop_label = "CHAT"
    elif any(word in action_text for word in ("kind", "care", "friend", "help", "feel")):
        prop_label = "HEART"
    elif any(word in action_text for word in ("safe", "protect", "bully", "privacy")):
        prop_label = "SAFE"
    elif any(word in action_text for word in ("learn", "read", "book", "school")):
        prop_label = "LEARN"
    prop_y = int(150 + 8*math.sin(phase))
    draw.rounded_rectangle((710, prop_y, 860, prop_y+58), radius=18, fill=(255, 255, 255, 230), outline=(255, 255, 255), width=2)
    prop_font = _font(18, True)
    pbox = draw.textbbox((0, 0), prop_label, font=prop_font)
    draw.text((785-(pbox[2]-pbox[0])/2, prop_y+17), prop_label, font=prop_font, fill=(45, 75, 103))

    primary_name = scene.get("main_character") or "Alex"
    companion_name = scene.get("supporting_character") or ""
    main_colour = _stable_colour(primary_name)
    companion_colour = _stable_colour(companion_name or "Friend", 4)
    x_walk = 305 + int(85*local) + int(9*math.sin(phase))
    _draw_story_character(draw, x_walk, 385, main_colour, phase, action, primary_name, scale=1.15)
    if companion_name:
        companion_action = "wave" if action in ("wave", "celebrate") else "help"
        _draw_story_character(
            draw, 655 - int(28*local), 385, companion_colour, phase + 1.4,
            companion_action, companion_name, scale=0.92, facing=-1,
        )

    # Story title and caption stay readable while the illustration moves behind them.
    draw.rounded_rectangle((28, 18, 932, 83), radius=17, fill=(10, 27, 52, 190))
    draw.text((52, 31), f"STORY SCENE {position}/{total}", font=_font(17, True), fill=(170, 246, 224))
    title = str(scene.get("heading", "The next moment"))
    for i, line in enumerate(_wrap(draw, title, _font(24, True), 690)[:2]):
        draw.text((270, 28 + i*28), line, font=_font(24, True), fill=(255, 255, 255))
    draw.rounded_rectangle((28, 444, 932, 518), radius=17, fill=(10, 27, 52, 218))
    for i, line in enumerate(_wrap(draw, str(scene.get("caption", "")), _font(21, True), 850)[:2]):
        draw.text((52, 458 + i*27), line, font=_font(21, True), fill=(250, 251, 255))
    draw.rounded_rectangle((52, 524, 908, 531), radius=4, fill=(255, 255, 255, 80))
    fill = int(856 * ((position - 1 + local) / total))
    draw.rounded_rectangle((52, 524, 52 + fill, 531), radius=4, fill=(89, 230, 189))

    # Brief fade-through-dark at scene boundaries creates a clear story transition.
    fade_in = max(0.0, (0.08 - local) / 0.08)
    fade_out = max(0.0, (local - 0.92) / 0.08)
    fade_alpha = int(145 * max(fade_in, fade_out))
    if fade_alpha:
        draw.rectangle((0, 0, width, height), fill=(7, 16, 36, fade_alpha))
    return image


def _render_animated_story_video(plan, duration, output_path, ffmpeg_exe):
    """Stream animated 2D frames to FFmpeg without storing hundreds of image files."""
    import subprocess

    fps = 12
    width, height = 960, 540
    scenes = plan["scenes"]
    total_frames = int(duration * fps)
    frames_per_scene = max(1, total_frames // len(scenes))
    command = [
        ffmpeg_exe, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
        "-r", str(fps), "-i", "-", "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output_path),
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for frame_no in range(total_frames):
            scene_index = min(len(scenes)-1, frame_no // frames_per_scene)
            scene_frame = frame_no - scene_index * frames_per_scene
            frame = _make_animated_story_frame(
                scenes[scene_index], scene_index + 1, len(scenes),
                scene_frame, frames_per_scene,
            )
            process.stdin.write(frame.tobytes())
        process.stdin.close()
        error_text = process.stderr.read().decode("utf-8", errors="replace")
        return_code = process.wait(timeout=300)
        if return_code != 0 or not output_path.exists() or output_path.stat().st_size < 5000:
            raise RuntimeError(f"Animated story rendering failed: {error_text[-1600:]}")
    except Exception:
        process.kill()
        process.wait()
        raise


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
        setting = str(item.get("setting", "A bright, welcoming story setting")).strip()[:140]
        visual_action = str(item.get("visual_action", heading)).strip()[:220]
        main_character = str(item.get("main_character", "Alex")).strip()[:60]
        supporting_character = str(item.get("supporting_character", "")).strip()[:60]
        if heading and caption and narration:
            clean.append({
                "heading": heading,
                "caption": caption,
                "narration": narration,
                "setting": setting,
                "visual_action": visual_action,
                "main_character": main_character,
                "supporting_character": supporting_character,
            })
    if len(clean) < 3:
        raise ValueError("The script was incomplete. Please generate it again.")
    return {
        "title": str(raw_data.get("title") or "Aurelora AI Explainer").strip()[:100],
        "scenes": clean,
    }



def _render_mp4(plan, duration, narration_audio, story_mode=False):
    """Render slides or animated story scenes, then mix in the spoken narration."""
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
        voice_file = work / "narration.wav"
        voice_file.write_bytes(narration_audio)
        output = work / "aurelora_video.mp4"
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

        if story_mode:
            # Story mode renders 2D character animation frame-by-frame.
            visual_video = work / "aurelora_story_animation.mp4"
            _render_animated_story_video(plan, duration, visual_video, ffmpeg_exe)
            video_input = str(visual_video)
        else:
            # Standard Video Maker keeps its original scene-card visual style.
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
                escaped = path.as_posix().replace("'", r"'\\''")
                entries.extend([f"file '{escaped}'", f"duration {each_duration:.4f}"])
            last = slides[-1].as_posix().replace("'", r"'\\''")
            entries.append(f"file '{last}'")
            concat_file.write_text(chr(10).join(entries), encoding="utf-8")
            video_input = str(concat_file)

        audio_filters = []
        if tempo > 1.02:
            audio_filters.append(f"atempo={tempo:.3f}")
        # Keep the video at the selected length even when the speech finishes early.
        audio_filters.append(f"apad=pad_dur={duration}")

        if story_mode:
            video_args = ["-i", video_input]
        else:
            video_args = ["-f", "concat", "-safe", "0", "-i", video_input]
        command = [
            ffmpeg_exe, "-y", "-hide_banner", "-loglevel", "error",
            *video_args,
            "-i", str(voice_file),
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", "fps=24,scale=1280:720,format=yuv420p",
            "-af", ",".join(audio_filters),
            "-t", str(duration),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
            str(output),
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=360)
        if result.returncode or not output.exists() or output.stat().st_size < 5000:
            detail = (result.stderr or result.stdout or "FFmpeg did not create an MP4.")[-1600:]
            raise RuntimeError(f"Video rendering failed: {detail}")
        return output.read_bytes()

def _render_video_maker(
    call_gemini,
    parse_json_response,
    generate_voice_audio,
    transcribe_voice_recording,
    story_mode=False,
):
    """Render either a standard explainer video or a story-led concept video."""
    mode_prefix = "aur_story_video" if story_mode else "aur_video"
    state_key = lambda name: f"{mode_prefix}_{name}"

    if story_mode:
        st.markdown("# 🎭 Aurelora Story Video Maker")
        st.write("Explain a concept through a detailed, easy-to-follow story with spoken narration.")
        st.info(
            "Aurelora will turn your concept into a connected story with characters, a challenge, "
            "a turning point, a resolution and a clear lesson — within your selected 30–60 seconds."
        )
        chat_placeholder = "Tell Aurelora which concept you want explained as a story…"
    else:
        st.markdown("# 🎬 Aurelora Video Maker")
        st.write("Create a 30–60 second educational video with spoken narration.")
        st.info(
            "Choose a length, then tell Aurelora what you want your video to be about. "
            "**Review the script before pressing “Approve & create video”.**"
        )
        chat_placeholder = "Tell Aurelora what video you would like to create…"

    duration = st.select_slider(
        "Choose video length",
        options=list(ALLOWED_DURATIONS),
        value=st.session_state.get(state_key("duration_picker"), 45),
        format_func=lambda x: f"{x} seconds",
        key=state_key("duration_picker"),
    )
    st.caption("Type your idea or use the microphone to dictate it.")

    chat_submission = st.chat_input(
        chat_placeholder,
        max_chars=500,
        key=state_key("topic_chat_input"),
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
                st.error("I could not understand that recording. Please try again or type your idea.")
                topic = ""

        if not topic:
            if audio_recording is None:
                st.warning("Please type or record an idea first.")
        else:
            st.session_state[state_key("topic")] = topic
            st.session_state[state_key("duration")] = int(duration)
            st.session_state[state_key("plan")] = None
            st.session_state[state_key("ready")] = None
            st.session_state.pop(state_key("output_signature"), None)
            messages = st.session_state.setdefault(state_key("chat_messages"), [])
            messages.append({"role": "user", "content": topic})
            st.session_state[state_key("chat_messages")] = messages[-10:]

            scene_count = _scene_count(duration)
            target_words = int(duration * 2.0)
            words_per_scene = max(12, round(target_words / scene_count))
            if story_mode:
                script_style = (
                    "Explain the requested concept through one cohesive story, not a list of facts. "
                    "Create one memorable, age-appropriate main character and a simple setting. "
                    "Show the character facing a realistic challenge that makes the concept matter. "
                    "Let the character make a thoughtful choice, show the consequences, and resolve the problem. "
                    "Weave a detailed but clear explanation of the concept naturally into the events and dialogue. "
                    "Use a clear beginning, developing problem, turning point, resolution and memorable takeaway. "
                    "Keep the same characters and story thread from scene to scene. "
                    "Make the idea understandable within the selected runtime without rushing the narration."
                )
            else:
                script_style = (
                    "Create a clear educational explainer with a logical progression, practical examples "
                    "and one helpful takeaway. Make it warm, factual and age-appropriate."
                )

            prompt = (
                "You are Aurelora AI's student-friendly educational video script writer. "
                f"Topic or concept: {json.dumps(topic, ensure_ascii=False)}. "
                f"Create a spoken video script for exactly {duration} seconds with exactly {scene_count} scenes. "
                f"Aim for about {target_words} spoken narration words in total, roughly {words_per_scene} words per scene, "
                "so the voice can comfortably fit the selected duration. "
                f"{script_style} "
                "Return only JSON with keys title and scenes. Each scene must contain heading, caption and narration. "
                + (
                    "For every story scene, also include setting, visual_action, main_character and supporting_character. "
                    "Describe a clear visual action that can be animated; when suitable, use walk, wave, think, celebrate, surprise or help. "
                    "Keep the same main character name and appearance throughout, "
                    "and use a supporting character only when the scene needs one. "
                    if story_mode else ""
                )
                + "Keep each on-screen caption to 12 words or fewer. Narration should sound natural when spoken aloud, "
                "with clear sentences and punctuation. Avoid dangerous instructions, graphic content, shaming, "
                "diagnoses, unsupported claims, personal data, or instructions to reveal private information."
            )
            try:
                with st.spinner("Aurelora is creating your story…" if story_mode else "Aurelora is preparing your video script…"):
                    raw = call_gemini(prompt, json_mode=True)
                    plan = _validate_plan(parse_json_response(raw), int(duration))
                st.session_state[state_key("plan")] = plan
                st.session_state[state_key("revision")] = st.session_state.get(state_key("revision"), 0) + 1
                messages = st.session_state.get(state_key("chat_messages"), [])
                if story_mode:
                    reply = (
                        f"I have created a {duration}-second story that explains your concept. "
                        "Review the characters, scenes and narration below, then approve it to create the narrated story video."
                    )
                else:
                    reply = (
                        f"I have prepared a script for a {duration}-second video. "
                        "Review the scenes below, make any edits, then approve it to create the narrated video."
                    )
                messages.append({"role": "assistant", "content": reply})
                st.session_state[state_key("chat_messages")] = messages[-10:]
                st.success("Your story script is ready for review." if story_mode else "Your video script is ready for review.")
            except Exception as exc:
                st.error(f"Could not create the script: {exc}")

    for message in st.session_state.get(state_key("chat_messages"), []):
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    plan = st.session_state.get(state_key("plan"))
    if not plan:
        st.markdown("#### What happens next")
        if story_mode:
            steps = [
                "1. Choose any length from 30 to 60 seconds.",
                "2. Tell Aurelora which concept should be explained as a story.",
                "3. Review the characters, story scenes and narration.",
                "4. Approve the story to create a narrated story video.",
            ]
        else:
            steps = [
                "1. Choose any length from 30 to 60 seconds.",
                "2. Tell Aurelora your video idea in the chat composer.",
                "3. Review the generated scenes and narration.",
                "4. Approve the script to create a video with spoken voice audio.",
            ]
        st.markdown(chr(10).join(steps))
        return

    revision = st.session_state.get(state_key("revision"), 1)
    st.divider()
    st.subheader("1. Review and edit the story" if story_mode else "1. Review and edit the script")
    topic_label = "Concept" if story_mode else "Topic"
    st.caption(
        f"{topic_label}: {st.session_state.get(state_key('topic'), '')} · "
        f"Length: {st.session_state.get(state_key('duration'), 45)} seconds"
    )
    title = st.text_input(
        "Story title" if story_mode else "Video title",
        value=plan["title"],
        key=f"{mode_prefix}_title_{revision}",
    )
    edited_scenes = []
    for index, scene in enumerate(plan["scenes"]):
        with st.expander(f"Scene {index + 1}: {scene['heading']}", expanded=(index == 0)):
            heading = st.text_input(
                "Scene heading",
                value=scene["heading"],
                key=f"{mode_prefix}_heading_{revision}_{index}",
            )
            caption = st.text_area(
                "On-screen caption",
                value=scene["caption"],
                height=80,
                key=f"{mode_prefix}_caption_{revision}_{index}",
            )
            narration = st.text_area(
                "Spoken narration",
                value=scene["narration"],
                height=90,
                key=f"{mode_prefix}_narration_{revision}_{index}",
            )
            edited_scene = {
                "heading": heading.strip(),
                "caption": caption.strip(),
                "narration": narration.strip(),
            }
            if story_mode:
                setting = st.text_input(
                    "Animated setting",
                    value=scene.get("setting", "A bright, welcoming story setting"),
                    key=f"{mode_prefix}_setting_{revision}_{index}",
                )
                visual_action = st.text_area(
                    "Character action and animation",
                    value=scene.get("visual_action", scene["heading"]),
                    height=70,
                    key=f"{mode_prefix}_visual_action_{revision}_{index}",
                )
                main_character = st.text_input(
                    "Main character",
                    value=scene.get("main_character", "Alex"),
                    key=f"{mode_prefix}_main_character_{revision}_{index}",
                )
                supporting_character = st.text_input(
                    "Supporting character (optional)",
                    value=scene.get("supporting_character", ""),
                    key=f"{mode_prefix}_supporting_character_{revision}_{index}",
                )
                edited_scene.update({
                    "setting": setting.strip(),
                    "visual_action": visual_action.strip(),
                    "main_character": main_character.strip(),
                    "supporting_character": supporting_character.strip(),
                })
            edited_scenes.append(edited_scene)

    edited_plan = {"title": title.strip(), "scenes": edited_scenes}
    signature = hashlib.sha256(
        json.dumps(edited_plan, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()[:12]

    st.subheader("2. Permission before video creation")
    st.caption(
        "Pressing the button confirms that you have reviewed the "
        + ("story" if story_mode else "script")
        + " and gives Aurelora permission to generate the voice narration and create the video."
    )
    create_clicked = st.button(
        "Approve & create story video" if story_mode else "Approve & create video",
        type="primary",
        key=f"{mode_prefix}_create_{revision}_{signature}",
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
                with st.spinner("Generating the story narration…" if story_mode else "Generating the voice narration…"):
                    narration_audio = generate_voice_audio(narration_text)
                with st.spinner("Creating your narrated story MP4…" if story_mode else "Creating your narrated MP4…"):
                    video_bytes = _render_mp4(
                        edited_plan,
                        int(st.session_state[state_key("duration")]),
                        narration_audio,
                        story_mode=story_mode,
                    )
                st.session_state[state_key("ready")] = video_bytes
                safe_title = re.sub(r"[^A-Za-z0-9_-]+", "_", edited_plan["title"]).strip("_")[:60] or "output"
                file_prefix = "aurelora_story_" if story_mode else "aurelora_video_"
                st.session_state[state_key("filename")] = file_prefix + safe_title
                st.session_state[state_key("output_signature")] = signature
            except Exception as exc:
                st.error(f"Could not create the narrated video: {exc}")

    if (
        st.session_state.get(state_key("ready"))
        and st.session_state.get(state_key("output_signature")) == signature
    ):
        st.divider()
        st.subheader("3. Your story video is ready" if story_mode else "3. Your video is ready")
        video_bytes = st.session_state[state_key("ready")]
        st.video(video_bytes, format="video/mp4")
        st.download_button(
            "⬇️ Download story MP4" if story_mode else "⬇️ Download narrated MP4",
            data=video_bytes,
            file_name=st.session_state.get(state_key("filename"), "aurelora_video") + ".mp4",
            mime="video/mp4",
            type="primary",
        )
        st.caption(
            "Your 16:9 story video includes moving 2D characters, animated actions, spoken narration and on-screen captions."
            if story_mode
            else "Your 16:9 video includes spoken narration and on-screen captions. "
                 "The voice is generated from the narration you reviewed above."
        )


def render_video_maker(call_gemini, parse_json_response, generate_voice_audio, transcribe_voice_recording):
    """Standard educational video maker."""
    _render_video_maker(
        call_gemini, parse_json_response, generate_voice_audio, transcribe_voice_recording,
        story_mode=False,
    )


def render_story_video_maker(call_gemini, parse_json_response, generate_voice_audio, transcribe_voice_recording):
    """Separate story-led concept explainer video maker."""
    _render_video_maker(
        call_gemini, parse_json_response, generate_voice_audio, transcribe_voice_recording,
        story_mode=True,
    )

