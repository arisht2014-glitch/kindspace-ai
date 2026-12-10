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
from PIL import Image, ImageDraw, ImageFont, ImageOps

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
    """Use four to six illustrated scenes for any selected 30–60 second duration."""
    duration = int(duration)
    if duration < 30 or duration > 60:
        raise ValueError("Choose a video length between 30 and 60 seconds.")
    return min(6, 4 + (duration - 30) // 15)


def _validate_plan(raw_data, duration):
    """Validate a generated plan and preserve story-specific illustration directions."""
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
        setting = str(item.get("setting", "A bright, welcoming story setting")).strip()[:180]
        visual_action = str(item.get("visual_action", heading)).strip()[:260]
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

    character_guide = str(raw_data.get("character_guide") or "").strip()[:1200]
    return {
        "title": str(raw_data.get("title") or "Aurelora AI Explainer").strip()[:100],
        "character_guide": character_guide,
        "scenes": clean,
    }


def _make_ai_story_frame(scene, scene_image_bytes, position, total, frame_index, frames_per_scene):
    """Apply gentle camera motion and readable overlays to a FLUX-generated cartoon scene."""
    import io
    import math

    source = Image.open(io.BytesIO(scene_image_bytes)).convert("RGB")
    local = frame_index / max(1, frames_per_scene - 1)
    # Smooth Ken Burns movement: slow push-in with a subtle alternating pan.
    zoom = 1.02 + 0.08 * (0.5 - 0.5 * math.cos(math.pi * local))
    scaled_w = int(WIDTH * zoom)
    scaled_h = int(HEIGHT * zoom)
    scaled = ImageOps.fit(source, (scaled_w, scaled_h), method=Image.Resampling.LANCZOS)

    extra_x = max(0, scaled_w - WIDTH)
    extra_y = max(0, scaled_h - HEIGHT)
    direction = 1 if position % 2 else -1
    pan = 0.5 - 0.5 * math.cos(math.pi * local)
    left = int(extra_x * (pan if direction > 0 else 1 - pan))
    top = int(extra_y * (0.35 + 0.3 * pan))
    frame = scaled.crop((left, top, left + WIDTH, top + HEIGHT))

    draw = ImageDraw.Draw(frame, "RGBA")
    # Soft translucent title and caption panels preserve readability without covering the art.
    draw.rounded_rectangle((28, 18, 932, 83), radius=17, fill=(10, 27, 52, 172))
    draw.text((52, 29), f"STORY SCENE {position}/{total}", font=_font(17, True), fill=(170, 246, 224))
    heading = str(scene.get("heading", "The next moment"))
    for line_index, line in enumerate(_wrap(draw, heading, _font(24, True), 700)[:2]):
        draw.text((270, 26 + line_index * 28), line, font=_font(24, True), fill=(255, 255, 255))

    draw.rounded_rectangle((28, 444, 932, 518), radius=17, fill=(10, 27, 52, 190))
    for line_index, line in enumerate(_wrap(draw, str(scene.get("caption", "")), _font(21, True), 850)[:2]):
        draw.text((52, 458 + line_index * 27), line, font=_font(21, True), fill=(250, 251, 255))

    # Fade at scene boundaries for a cinematic transition.
    fade_in = max(0.0, (0.08 - local) / 0.08)
    fade_out = max(0.0, (local - 0.92) / 0.08)
    fade_alpha = int(120 * max(fade_in, fade_out))
    if fade_alpha:
        draw.rectangle((0, 0, WIDTH, HEIGHT), fill=(7, 16, 36, fade_alpha))
    return frame



def _render_animated_story_video(plan, scene_images, duration, output_path, ffmpeg_exe):
    """Create a 12-fps cartoon story video from AI-generated illustrated scenes."""
    import subprocess

    if len(scene_images) != len(plan["scenes"]):
        raise RuntimeError("The story illustrations are incomplete. Please regenerate the story scenes.")

    fps = 12
    width, height = 960, 540
    scenes = plan["scenes"]
    total_frames = int(duration * fps)
    frames_per_scene = max(1, total_frames // len(scenes))
    command = [
        ffmpeg_exe, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
        "-r", str(fps), "-i", "-", "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output_path),
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for frame_no in range(total_frames):
            scene_index = min(len(scenes) - 1, frame_no // frames_per_scene)
            scene_frame = frame_no - scene_index * frames_per_scene
            frame = _make_ai_story_frame(
                scenes[scene_index], scene_images[scene_index],
                scene_index + 1, len(scenes), scene_frame, frames_per_scene,
            )
            process.stdin.write(frame.tobytes())
        process.stdin.close()
        error_text = process.stderr.read().decode("utf-8", errors="replace")
        return_code = process.wait(timeout=360)
        if return_code != 0 or not output_path.exists() or output_path.stat().st_size < 5000:
            raise RuntimeError(f"Animated story rendering failed: {error_text[-1600:]}")
    except Exception:
        process.kill()
        process.wait()
        raise



def _render_mp4(plan, duration, narration_audio, story_mode=False, story_images=None):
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
            # Story mode animates AI-generated cartoon illustrations with cinematic camera movement.
            visual_video = work / "aurelora_story_animation.mp4"
            _render_animated_story_video(plan, story_images or [], duration, visual_video, ffmpeg_exe)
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

def _friendly_illustration_error(exc):
    """Turn image-model quota failures into an actionable, non-technical message."""
    detail = str(exc)
    lowered = detail.lower()
    if "cloudflare_account_id" in lowered or "cloudflare_api_token" in lowered:
        return (
            "Your story script is ready. To create the cartoon artwork, connect Cloudflare Workers AI "
            "by adding CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN to Streamlit Secrets."
        )
    if "429" in lowered or "daily free allocation" in lowered or "temporarily busy" in lowered:
        return (
            "Your story script is ready, but Cloudflare Workers AI has reached its free daily image "
            "allocation or is temporarily busy. Its free allocation resets daily at 00:00 UTC. "
            "Please retry later."
        )
    if "401" in lowered or "403" in lowered or "workers ai read" in lowered:
        return (
            "Your story script is ready, but Cloudflare rejected the API token. Check that the token "
            "has Workers AI Read and Workers AI Edit permissions and belongs to the configured account."
        )
    return f"Your story script is ready, but cartoon illustration generation failed: {detail[:500]}"


def _render_video_maker(
    call_gemini,
    parse_json_response,
    generate_voice_audio,
    transcribe_voice_recording,
    generate_story_illustrations=None,
    story_mode=False,
):
    """Render either a standard explainer video or a story-led concept video."""
    mode_prefix = "aur_story_video" if story_mode else "aur_video"
    state_key = lambda name: f"{mode_prefix}_{name}"

    if story_mode:
        st.markdown("# 🎭 Aurelora Story Video Maker")
        st.write("Explain a concept through a detailed story with AI-made cartoon illustrations and spoken narration.")
        st.info(
            "Aurelora creates polished cartoon-style story artwork with FLUX.2 Klein 4B and reference-guided recurring characters, "
            "then adds gentle camera movement, scene transitions and voice narration — all within 30–60 seconds."
        )
        st.caption(
            "Story illustrations use Cloudflare Workers AI FLUX.2 Klein 4B with a recurring character reference image. "
            "Connect your Cloudflare Account ID and API token in Streamlit Secrets. The Cloudflare Free plan includes "
            "10,000 AI neurons per day."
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
            st.session_state[state_key("illustrations")] = None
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
                    "Make the idea understandable within the selected runtime without rushing the narration. "
                    "Also return a top-level character_guide with a detailed visual description of the recurring lead character "
                    "and any recurring supporting character, including face, hair, age-appropriate clothing, colours and proportions. "
                    "Keep those designs consistent in every scene."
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
                # Script generation is independent of image generation. Save the script first
                # so an image-model quota error never makes a successful script look lost.
                with st.spinner("Aurelora is creating your story…" if story_mode else "Aurelora is preparing your video script…"):
                    raw = call_gemini(prompt, json_mode=True)
                    plan = _validate_plan(parse_json_response(raw), int(duration))

                st.session_state[state_key("plan")] = plan
                st.session_state[state_key("revision")] = st.session_state.get(state_key("revision"), 0) + 1
                st.session_state[state_key("ready")] = None
                st.session_state.pop(state_key("output_signature"), None)

                illustration_error = None
                if story_mode:
                    st.session_state[state_key("illustrations")] = []
                    st.session_state[state_key("illustration_error")] = None
                    try:
                        if generate_story_illustrations is None:
                            raise RuntimeError("AI cartoon illustration generation is not configured.")
                        with st.spinner("Creating AI cartoon illustrations for each story scene…"):
                            illustrations = generate_story_illustrations(plan)
                        if len(illustrations) != len(plan["scenes"]):
                            raise RuntimeError("Aurelora could not create every story illustration. Please try again.")
                        st.session_state[state_key("illustrations")] = illustrations
                    except Exception as image_exc:
                        illustration_error = _friendly_illustration_error(image_exc)
                        st.session_state[state_key("illustration_error")] = illustration_error

                messages = st.session_state.get(state_key("chat_messages"), [])
                if story_mode and illustration_error:
                    reply = (
                        f"I have created your {duration}-second story script. "
                        "The cartoon illustrations are temporarily unavailable, but your script is saved. "
                        "You can review the scenes now and retry the illustrations when image generation is available."
                    )
                elif story_mode:
                    reply = (
                        f"I have created a {duration}-second story that explains your concept. "
                        "Review the AI-generated cartoon illustrations, characters, scenes and narration below, then approve the narrated story video."
                    )
                else:
                    reply = (
                        f"I have prepared a script for a {duration}-second video. "
                        "Review the scenes below, make any edits, then approve it to create the narrated video."
                    )
                messages.append({"role": "assistant", "content": reply})
                st.session_state[state_key("chat_messages")] = messages[-10:]

                if story_mode and illustration_error:
                    st.success("Your story script is ready for review.")
                else:
                    st.success("Your story script and illustrations are ready for review." if story_mode else "Your video script is ready for review.")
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

    # If only image generation failed, let the user retry the artwork without
    # regenerating or losing the already-created story script.
    if story_mode and st.session_state.get(state_key("illustration_error")):
        st.warning(st.session_state[state_key("illustration_error")])
        st.markdown(
            "Review usage in the [Cloudflare Workers AI dashboard](https://dash.cloudflare.com/?to=/:account/workers-and-pages/ai)."
        )
        if st.button("Retry AI cartoon illustrations", key=f"{mode_prefix}_retry_illustrations_{revision}"):
            try:
                if generate_story_illustrations is None:
                    raise RuntimeError("AI cartoon illustration generation is not configured.")
                with st.spinner("Retrying the FLUX.2 Klein cartoon illustrations…"):
                    retry_images = generate_story_illustrations(plan)
                if len(retry_images) != len(plan["scenes"]):
                    raise RuntimeError("Aurelora could not create every story illustration. Please try again.")
                st.session_state[state_key("illustrations")] = retry_images
                st.session_state[state_key("illustration_error")] = None
                st.success("Your AI cartoon illustrations are ready.")
                st.rerun()
            except Exception as image_exc:
                friendly_error = _friendly_illustration_error(image_exc)
                st.session_state[state_key("illustration_error")] = friendly_error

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
            if story_mode:
                illustration_list = st.session_state.get(state_key("illustrations"), []) or []
                if index < len(illustration_list):
                    st.image(illustration_list[index], caption=f"AI-generated cartoon artwork · Scene {index + 1}", use_container_width=True)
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
    story_art_ready = bool(st.session_state.get(state_key("illustrations"), [])) if story_mode else True
    if story_mode and not story_art_ready:
        st.caption("Video approval will be available after the AI cartoon illustrations have been generated.")
    create_clicked = st.button(
        "Approve & create story video" if story_mode else "Approve & create video",
        type="primary",
        key=f"{mode_prefix}_create_{revision}_{signature}",
        disabled=(story_mode and not story_art_ready),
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
                        story_images=st.session_state.get(state_key("illustrations"), []),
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
            "Your 16:9 story video uses AI-generated cartoon illustrations, consistent character styling, animated camera movement, scene transitions, spoken narration and captions."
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


def render_story_video_maker(
    call_gemini,
    parse_json_response,
    generate_voice_audio,
    transcribe_voice_recording,
    generate_story_illustrations,
):
    """Separate AI-illustrated, story-led concept video maker."""
    _render_video_maker(
        call_gemini, parse_json_response, generate_voice_audio, transcribe_voice_recording,
        generate_story_illustrations=generate_story_illustrations,
        story_mode=True,
    )

