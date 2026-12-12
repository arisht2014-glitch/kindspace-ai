"""Aurelora's scene-by-scene animated story creator powered by Magic Hour."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
import textwrap
from pathlib import Path

import imageio_ffmpeg
import requests
import streamlit as st
from PIL import Image, ImageDraw, ImageFont
from magic_hour import Client

API_BASE = "https://api.magichour.ai"
MODEL_ID = "ltx-2.5"
RESOLUTION = "480p"
ASPECT_RATIO = "16:9"
SCENE_SECONDS = 5
DURATION_OPTIONS = (10, 15, 20, 30)


def _find_nested_secret(container, target: str) -> str | None:
    """Find a named key at the root or inside a TOML section, without displaying it."""
    try:
        items = container.items()
    except Exception:
        return None

    for key, value in items:
        if str(key).strip().casefold() == target.casefold():
            if value is not None and str(value).strip():
                return str(value).strip()

    for value in container.values():
        if hasattr(value, "items"):
            found = _find_nested_secret(value, target)
            if found:
                return found
    return None


def _api_key() -> str | None:
    # Prefer the documented top-level setting, but also accept a key placed
    # inside a TOML section such as [api_keys] or [magic_hour].
    try:
        direct = st.secrets.get("MAGIC_HOUR_API_KEY")
        if direct is not None and str(direct).strip():
            return str(direct).strip()
        nested = _find_nested_secret(st.secrets, "MAGIC_HOUR_API_KEY")
        if nested:
            return nested
    except Exception:
        pass

    # Environment variables are also supported for deployments that use them.
    env_value = os.getenv("MAGIC_HOUR_API_KEY")
    return env_value.strip() if env_value and env_value.strip() else None


def _headers(api_key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {api_key}", "Accept": "application/json"}


def _fetch_voices(api_key: str) -> list[dict[str, str]]:
    response = requests.get(
        f"{API_BASE}/v1/voices",
        headers=_headers(api_key),
        params={"limit": 100},
        timeout=25,
    )
    response.raise_for_status()
    payload = response.json()
    voices = payload.get("voices", []) if isinstance(payload, dict) else []
    return [
        {"id": str(item.get("id", "")).strip(), "name": str(item.get("name", "Voice")).strip()}
        for item in voices
        if isinstance(item, dict) and item.get("id")
    ]


def _estimate_video_credits(api_key: str, scene_count: int) -> tuple[int, int]:
    response = requests.get(
        f"{API_BASE}/v1/estimate/video",
        headers=_headers(api_key),
        params={
            "tool": "text-to-video",
            "end_seconds": SCENE_SECONDS,
            "model": MODEL_ID,
            "resolution": RESOLUTION,
            "audio": "false",
        },
        timeout=25,
    )
    response.raise_for_status()
    payload = response.json()
    per_scene = int(payload.get("estimated_credits", 0))
    if per_scene <= 0:
        raise RuntimeError("Magic Hour did not return a valid video credit estimate.")
    return per_scene, per_scene * scene_count


def _estimate_voice_credits(api_key: str, narration: str) -> int:
    response = requests.get(
        f"{API_BASE}/v1/estimate/audio",
        headers=_headers(api_key),
        params={
            "tool": "ai-voice-generator",
            "character_count": len(narration),
        },
        timeout=25,
    )
    response.raise_for_status()
    payload = response.json()
    estimate = int(payload.get("estimated_credits", 0))
    if estimate < 0:
        raise RuntimeError("Magic Hour returned an invalid narration estimate.")
    return estimate


def _scene_count(duration: int) -> int:
    if duration not in DURATION_OPTIONS:
        raise ValueError("Choose a supported story length.")
    return duration // SCENE_SECONDS


def _validate_plan(raw: object, expected_scenes: int) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("Aurelora could not create a valid story plan. Please try again.")

    title = str(raw.get("title", "Aurelora Animated Story")).strip()[:90]
    character_guide = str(raw.get("character_guide", "")).strip()[:1200]
    raw_scenes = raw.get("scenes")
    if not title or not character_guide or not isinstance(raw_scenes, list):
        raise ValueError("The story plan is missing its title, character guide or scenes.")

    scenes = []
    for item in raw_scenes[:expected_scenes]:
        if not isinstance(item, dict):
            continue
        heading = str(item.get("heading", "")).strip()[:80]
        caption = str(item.get("caption", "")).strip()[:90]
        narration = str(item.get("narration", "")).strip()[:500]
        setting = str(item.get("setting", "")).strip()[:220]
        visual_action = str(item.get("visual_action", "")).strip()[:700]
        if all((heading, caption, narration, setting, visual_action)):
            scenes.append({
                "heading": heading,
                "caption": caption,
                "narration": narration,
                "setting": setting,
                "visual_action": visual_action,
            })

    if len(scenes) != expected_scenes:
        raise ValueError(f"The story needs exactly {expected_scenes} complete scenes. Please regenerate it.")

    return {"title": title, "character_guide": character_guide, "scenes": scenes}


def _story_prompt(topic: str, duration: int, visual_style: str) -> str:
    count = _scene_count(duration)
    return (
        "You are Aurelora's short-film story writer for a student-friendly digital citizenship app. "
        "Write a cohesive, engaging, emotionally clear animated story with a beginning, problem, turning point and resolution. "
        "Use one recurring main character and, only if useful, one recurring supporting character. "
        "Describe the characters precisely so the same appearance can be repeated in every video prompt. "
        "Every scene must show a visible action, facial expression or camera movement; never create a presentation, slideshow or title-card scene. "
        "Make the narration natural when spoken aloud. Keep it age-appropriate, hopeful and non-judgmental. "
        "Do not include real names, personal details, graphic content, diagnoses or unsafe instructions. "
        f"The chosen visual style is: {visual_style}. The final story is {duration} seconds long, split into exactly {count} scenes of {SCENE_SECONDS} seconds each. "
        "Return ONLY valid JSON with these keys: title, character_guide, scenes. "
        "character_guide must describe the recurring characters' age range, face, hair, clothes, colours and proportions. "
        "Each scene must have heading, caption (maximum 10 words), narration (one or two short sentences), setting, visual_action. "
        "visual_action must explain the precise physical action, emotion and camera movement for a single continuous shot. "
        f"Story idea: {json.dumps(topic, ensure_ascii=False)}"
    )


def _video_prompt(plan: dict, scene: dict, visual_style: str, index: int, total: int) -> str:
    return (
        f"Create scene {index} of {total} in a continuous {visual_style} animated short film. "
        "This must be real moving animation, not a slide, still poster, title card, presentation or sequence of text. "
        f"RECURRING CHARACTER DESIGN — keep these exact visual details: {plan['character_guide']} "
        f"SETTING: {scene['setting']} "
        f"ACTION: {scene['visual_action']} "
        "Show natural body movement, expressive faces, believable interaction, subtle environmental motion and a clear camera move. "
        "Use cinematic composition, soft film lighting, rich colour and polished animation. "
        "Keep character clothing, hairstyle, facial features and proportions consistent with the recurring character design. "
        "One continuous shot with a clear beginning and end. No written words, subtitles, logos or watermarks."
    )[:3900]


def _caption_overlay(text: str, output_path: Path) -> None:
    width, height = 1280, 720
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((60, 570, 1220, 680), radius=24, fill=(5, 13, 32, 205))

    font_candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    ]
    font = None
    for candidate in font_candidates:
        try:
            font = ImageFont.truetype(candidate, 32)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default()

    lines = textwrap.wrap(text.strip()[:90], width=56)[:2]
    y = 598 if len(lines) == 1 else 584
    for line in lines:
        draw.text((100, y), line, font=font, fill=(255, 255, 255, 255))
        y += 42
    canvas.save(output_path, "PNG")


def _add_caption_to_clip(ffmpeg: str, clip_path: Path, caption: str, output_path: Path, overlay_path: Path) -> None:
    _caption_overlay(caption, overlay_path)
    command = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(clip_path),
        "-loop", "1", "-i", str(overlay_path),
        "-filter_complex", "[0:v]scale=1280:720[base];[base][1:v]overlay=0:0:shortest=1,format=yuv420p[v]",
        "-map", "[v]", "-an", "-t", str(SCENE_SECONDS),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
        "-movflags", "+faststart", str(output_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=240)
    if result.returncode or not output_path.exists() or output_path.stat().st_size < 5000:
        raise RuntimeError("Aurelora could not add scene captions to the generated animation.")


def _assemble_video(
    clip_paths: list[Path],
    narration_path: Path | None,
    output_path: Path,
    total_seconds: int,
) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    manifest = output_path.parent / "scene_list.txt"
    lines = []
    for path in clip_paths:
        safe_path = path.resolve().as_posix().replace("'", "'\\''")
        lines.append(f"file '{safe_path}'")
    manifest.write_text("\n".join(lines), encoding="utf-8")

    command = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(manifest),
    ]
    if narration_path is not None and narration_path.exists():
        command += [
            "-i", str(narration_path),
            "-map", "0:v:0", "-map", "1:a:0",
            "-af", "apad", "-c:a", "aac", "-b:a", "128k",
        ]
    else:
        command += ["-map", "0:v:0", "-an"]

    command += [
        "-t", str(total_seconds),
        "-vf", "fps=24,format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
        "-movflags", "+faststart", str(output_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=480)
    if result.returncode or not output_path.exists() or output_path.stat().st_size < 10000:
        raise RuntimeError("Aurelora could not assemble the final story video.")


def _friendly_error(exc: Exception) -> str:
    detail = str(exc).lower()
    if "401" in detail or "unauthorized" in detail or "invalid api key" in detail:
        return "Magic Hour rejected the API key. Check MAGIC_HOUR_API_KEY in Streamlit Secrets."
    if "403" in detail or "not available on your plan" in detail:
        return "This Magic Hour model or setting is not available on your current plan. The story script is still saved."
    if "credit" in detail or "insufficient" in detail or "402" in detail:
        return "Your Magic Hour account does not have enough credits for this generation. Check the estimate and your Magic Hour balance."
    if "timeout" in detail or "timed out" in detail:
        return "The provider took too long to finish. Your story plan is saved; try generating fewer scenes or try again later."
    return "The animated story could not be completed. Your script remains available; check the Magic Hour key, plan and credit balance, then retry."


def _generate_story_video(api_key: str, plan: dict, visual_style: str, voice: dict, language: str) -> bytes:
    client = Client(token=api_key)
    narration_text = " ".join(scene["narration"] for scene in plan["scenes"]).strip()[:4900]

    with tempfile.TemporaryDirectory(prefix="aurelora_story_") as work_dir:
        work = Path(work_dir)
        raw_dir = work / "raw"
        raw_dir.mkdir()
        raw_clips: list[Path] = []
        final_clips: list[Path] = []
        progress = st.progress(0, text="Preparing your animated story…")

        for index, scene in enumerate(plan["scenes"], start=1):
            scene_dir = raw_dir / f"scene_{index:02d}"
            scene_dir.mkdir()
            with st.status(f"Generating animated scene {index} of {len(plan['scenes'])}…", expanded=False):
                result = client.v1.text_to_video.generate(
                    end_seconds=float(SCENE_SECONDS),
                    style={"prompt": _video_prompt(plan, scene, visual_style, index, len(plan["scenes"]))},
                    aspect_ratio=ASPECT_RATIO,
                    audio=False,
                    model=MODEL_ID,
                    name=f"Aurelora - {plan['title']} - Scene {index}",
                    resolution=RESOLUTION,
                    wait_for_completion=True,
                    download_outputs=True,
                    download_directory=str(scene_dir),
                )
            downloaded = list(getattr(result, "downloaded_paths", []) or [])
            if not downloaded:
                raise RuntimeError(f"Magic Hour did not return a downloaded video for scene {index}.")
            clip = Path(downloaded[0])
            if not clip.exists():
                raise RuntimeError(f"The downloaded video for scene {index} was not found.")
            raw_clips.append(clip)
            progress.progress(index / len(plan["scenes"]), text=f"Generated scene {index} of {len(plan['scenes'])}")

        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        for index, (clip, scene) in enumerate(zip(raw_clips, plan["scenes"]), start=1):
            captioned = work / f"captioned_scene_{index:02d}.mp4"
            overlay = work / f"caption_{index:02d}.png"
            _add_caption_to_clip(ffmpeg, clip, scene["caption"], captioned, overlay)
            final_clips.append(captioned)

        narration_path = None
        narration_failed = False
        try:
            narration_dir = work / "narration"
            narration_dir.mkdir(parents=True, exist_ok=True)
            voice_result = client.v1.ai_voice_generator.generate(
                style={
                    "language": language,
                    "prompt": narration_text,
                    "speed": 1.0,
                    "voice_name": voice["id"],
                },
                name=f"Aurelora narration - {plan['title']}",
                wait_for_completion=True,
                download_outputs=True,
                download_directory=str(narration_dir),
            )
            voice_downloads = list(getattr(voice_result, "downloaded_paths", []) or [])
            if voice_downloads and Path(voice_downloads[0]).exists():
                narration_path = Path(voice_downloads[0])
            else:
                narration_failed = True
        except Exception:
            # Keep the animation deliverable even when the optional narration service fails.
            narration_path = None
            narration_failed = True

        output_path = work / "aurelora_animated_story.mp4"
        _assemble_video(final_clips, narration_path, output_path, len(plan["scenes"]) * SCENE_SECONDS)
        if narration_failed:
            st.warning("Your animated scenes and captions are ready, but Magic Hour could not create the voice narration. The MP4 will have no spoken audio; check your voice-generation credits and try again.")
        progress.progress(1.0, text="Your animated story is ready")
        return output_path.read_bytes()


def render_animated_story_creator(call_gemini, parse_json_response) -> None:
    """Render the student-facing Animated Story Creator workspace."""
    st.markdown("# 🎬 Aurelora Animated Story Creator")
    st.write("Turn an idea into a short animated story with moving scenes, narration and captions.")
    st.caption("Every scene is generated as a real 5-second AI video clip, then assembled into one MP4.")

    api_key = _api_key()
    if not api_key:
        st.warning("Aurelora cannot detect MAGIC_HOUR_API_KEY in this app's Streamlit Secrets or environment variables.")
        st.markdown("In the **Secrets** tab for this exact deployed app, paste the two key lines below at the top level (do not put them under a [section] heading):")
        st.code('GEMINI_API_KEY = "your_existing_gemini_key"\nMAGIC_HOUR_API_KEY = "your_actual_magic_hour_key"', language="toml")
        st.markdown("Then click **Save** and reboot the app. Make sure you are editing the same Streamlit app URL that displays this screen.")
        st.markdown("Create or copy your key from the [Magic Hour Developer Hub](https://magichour.ai/developer). Never paste the real key into GitHub or this chat.")
        return

    st.success("Magic Hour API key detected. Checking access to the video and voice services…")

    try:
        voices = _fetch_voices(api_key)
    except Exception:
        voices = []

    if not voices:
        st.error("Aurelora could not load Magic Hour's available narration voices. Check your API key and try again.")
        return

    voice_labels = [f"{item['name']} ({item['id']})" for item in voices]
    voice_by_label = {label: item for label, item in zip(voice_labels, voices)}

    with st.form("aurelora_animated_story_form"):
        topic = st.text_area(
            "What should the animated story be about?",
            placeholder="Example: A new student feels left out, then learns how a small act of kindness can change a day.",
            height=110,
            max_chars=1200,
        )
        c1, c2, c3 = st.columns(3)
        with c1:
            duration = st.selectbox("Story length", DURATION_OPTIONS, index=1, format_func=lambda x: f"{x} seconds")
        with c2:
            visual_style = st.selectbox(
                "Animation style",
                ["3D animated family-film cartoon", "2D colourful animated cartoon", "Anime-inspired animated short"],
                index=0,
            )
        with c3:
            language_label = st.selectbox("Narration language", ["English", "Hindi", "Marathi"], index=0)
        voice_label = st.selectbox("Narrator voice", voice_labels, index=0)
        create_script = st.form_submit_button("✨ Create my story script", type="primary", use_container_width=True)

    if create_script:
        if not topic.strip():
            st.warning("Please describe your story idea first.")
        else:
            try:
                with st.spinner("Aurelora is writing your story and planning each animated scene…"):
                    raw = call_gemini(_story_prompt(topic.strip(), int(duration), visual_style), json_mode=True)
                    plan = _validate_plan(parse_json_response(raw), _scene_count(int(duration)))
                st.session_state["aur_story_plan"] = plan
                st.session_state["aur_story_revision"] = int(st.session_state.get("aur_story_revision", 0)) + 1
                st.session_state["aur_story_settings"] = {
                    "duration": int(duration),
                    "visual_style": visual_style,
                    "language": language_label.lower(),
                    "voice_label": voice_label,
                }
                st.session_state.pop("aur_story_estimate", None)
                st.session_state.pop("aur_story_estimate_signature", None)
                st.session_state.pop("aur_story_confirm_cost", None)
                st.session_state.pop("aur_story_video", None)
                st.success("Your story script is ready. Review and edit the scenes before generating video.")
            except Exception:
                st.error("Aurelora could not create the story script. Please try a shorter or clearer idea.")

    plan = st.session_state.get("aur_story_plan")
    settings = st.session_state.get("aur_story_settings")
    if not plan or not settings:
        st.markdown("### Your animated story will include")
        st.markdown("A recurring character guide, a beginning-to-end story, individually animated scenes, voice narration, scene captions and a downloadable MP4.")
        st.info("Start with a 10–15 second test to check the animation style and credit usage before creating longer stories.")
        return

    st.divider()
    st.subheader("1. Review the story and character")
    revision = int(st.session_state.get("aur_story_revision", 1))
    edited_title = st.text_input("Story title", value=plan["title"], key=f"aur_story_title_edit_{revision}")
    edited_character = st.text_area("Recurring character design — repeated in every scene", value=plan["character_guide"], height=105, key=f"aur_story_character_edit_{revision}")
    edited_scenes = []
    for index, scene in enumerate(plan["scenes"]):
        with st.expander(f"Scene {index + 1}: {scene['heading']}", expanded=(index == 0)):
            heading = st.text_input("Scene heading", value=scene["heading"], key=f"aur_story_heading_{revision}_{index}")
            caption = st.text_input("Short on-screen caption", value=scene["caption"], max_chars=90, key=f"aur_story_caption_{revision}_{index}")
            setting = st.text_area("Setting", value=scene["setting"], height=70, key=f"aur_story_setting_{revision}_{index}")
            action = st.text_area("What the characters do (animation and camera action)", value=scene["visual_action"], height=100, key=f"aur_story_action_{revision}_{index}")
            narration = st.text_area("Narration", value=scene["narration"], height=85, key=f"aur_story_narration_{revision}_{index}")
            edited_scenes.append({
                "heading": heading.strip(),
                "caption": caption.strip(),
                "setting": setting.strip(),
                "visual_action": action.strip(),
                "narration": narration.strip(),
            })

    edited_plan = {"title": edited_title.strip(), "character_guide": edited_character.strip(), "scenes": edited_scenes}
    voice = voice_by_label.get(settings.get("voice_label"), voices[0])
    narration_text = " ".join(scene["narration"] for scene in edited_scenes).strip()[:4900]
    signature_payload = {
        "plan": edited_plan,
        "duration": settings["duration"],
        "style": settings["visual_style"],
        "language": settings["language"],
        "voice": voice["id"],
        "model": MODEL_ID,
        "resolution": RESOLUTION,
    }
    signature = hashlib.sha256(json.dumps(signature_payload, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]

    st.divider()
    st.subheader("2. Estimate credits before creating")
    st.caption("This quote does not generate media or spend credits. Magic Hour will charge only after you approve generation.")
    if st.button("Estimate generation credits", key="aur_story_estimate_button", use_container_width=True):
        if not edited_plan["title"] or not edited_plan["character_guide"] or any(not s["heading"] or not s["caption"] or not s["visual_action"] or not s["narration"] for s in edited_scenes):
            st.error("Complete the title, character guide and all scene fields before estimating.")
        else:
            try:
                per_scene, video_total = _estimate_video_credits(api_key, len(edited_scenes))
                voice_total = _estimate_voice_credits(api_key, narration_text)
                estimate = {"per_scene": per_scene, "video_total": video_total, "voice_total": voice_total, "total": video_total + voice_total}
                st.session_state["aur_story_estimate"] = estimate
                st.session_state["aur_story_estimate_signature"] = signature
                st.session_state["aur_story_confirm_cost"] = False
            except Exception:
                st.session_state.pop("aur_story_estimate", None)
                st.session_state.pop("aur_story_estimate_signature", None)
                st.error("Magic Hour could not quote this request. Check the API key and try again; no media has been generated.")

    estimate = st.session_state.get("aur_story_estimate")
    estimate_signature = st.session_state.get("aur_story_estimate_signature")
    if estimate and estimate_signature == signature:
        metric_col1, metric_col2, metric_col3 = st.columns(3)
        metric_col1.metric("Animated clips", f"{len(edited_scenes)} × 5 sec")
        metric_col2.metric("Video credits", f"{estimate['video_total']:,}")
        metric_col3.metric("Narration credits", f"{estimate['voice_total']:,}")
        st.markdown(f"**Estimated total: {estimate['total']:,} Magic Hour credits**")
        st.warning("This is a provider estimate, not a balance check. Your Magic Hour account must have enough credits and plan access. Generation starts only when you press the button below.")
        confirm = st.checkbox("I understand that generating these scenes and narration will use Magic Hour credits.", key="aur_story_confirm_cost")
        if st.button("🎬 Generate animated story", type="primary", use_container_width=True, disabled=not confirm):
            try:
                with st.spinner("Aurelora is animating the scenes and assembling your short film. Each scene is a separate provider job…"):
                    video_bytes = _generate_story_video(api_key, edited_plan, settings["visual_style"], voice, settings["language"])
                safe_title = re.sub(r"[^A-Za-z0-9_-]+", "_", edited_plan["title"]).strip("_")[:60] or "aurelora_story"
                st.session_state["aur_story_video"] = video_bytes
                st.session_state["aur_story_video_name"] = safe_title
                st.session_state["aur_story_video_signature"] = signature
                st.success("Your animated story is ready!")
            except Exception as exc:
                st.error(_friendly_error(exc))
    elif estimate:
        st.info("Your script or settings have changed. Estimate credits again before generating.")

    if st.session_state.get("aur_story_video") and st.session_state.get("aur_story_video_signature") == signature:
        st.divider()
        st.subheader("3. Preview your animated story")
        st.video(st.session_state["aur_story_video"], format="video/mp4")
        st.download_button(
            "⬇️ Download animated story (MP4)",
            data=st.session_state["aur_story_video"],
            file_name=st.session_state.get("aur_story_video_name", "aurelora_story") + ".mp4",
            mime="video/mp4",
            type="primary",
            use_container_width=True,
        )
        st.caption("Aurelora generated separate moving scenes, added captions, joined them into one film and generated narration where the voice service was available.")

    st.caption("Character consistency note: the same character guide is repeated in every LTX 2.5 scene prompt. Text-only generation can still vary character details slightly between clips; exact reference-image locking requires a reference-capable model and plan.")
