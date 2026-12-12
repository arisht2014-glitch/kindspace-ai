"""Aurelora's free LTX-2.5 AI 3D Storybook generator."""
from __future__ import annotations

import json
import os
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg
import streamlit as st
from google import genai
from google.genai import types
from gradio_client import Client, handle_file

SPACE = "Lightricks/LTX-2.5"
SPACE_URL = "https://huggingface.co/spaces/Lightricks/LTX-2.5"
TOKEN_URL = "https://huggingface.co/settings/tokens"
MODEL_ACCESS_URL = "https://huggingface.co/Lightricks/LTX-2.5-Diffusers"
THEMES = ("Kindness", "Friendship", "Online safety", "Cyberbullying awareness", "Teamwork", "Confidence")


def _gemini_story_plan(idea: str, theme: str, hero: str, friend: str, looks: str, model: str | None = None) -> dict:
    key = st.secrets.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not configured.")
    prompt = f"""
Write a warm family-friendly cinematic 3D storybook short film.
Idea: {idea}
Theme: {theme}
Main character: {hero}
Friend: {friend}
Exact character designs to preserve: {looks}

Create exactly two connected scenes, each 3 seconds. Scene 1 introduces a small challenge.
Scene 2 continues from that moment and resolves it positively. Each shot needs one clear visible
physical action, expressive faces and body language, a cinematic camera move, a detailed setting,
lighting, and brief natural dialogue or audio cues. Keep faces, hair, clothing, colours and proportions
identical in both shots. Style: polished dimensional 3D animated film, richly modelled environments,
detailed hair and fabric, natural shadows, soft global illumination, depth of field. No flat drawings,
no subtitles, no written words, no logos. Keep it suitable for children.

Return only JSON:
{{
 "title":"short title","logline":"one-sentence summary",
 "scenes":[
  {{"heading":"scene heading","story_beat":"what happens","video_prompt":"complete cinematic visual prompt","dialogue_and_audio":"brief dialogue and sound cues"}},
  {{"heading":"scene heading","story_beat":"what happens","video_prompt":"complete cinematic visual prompt","dialogue_and_audio":"brief dialogue and sound cues"}}
 ]
}}
"""
    response = genai.Client(api_key=key).models.generate_content(
        model=model or os.getenv("AURELORA_TEXT_MODEL", "gemini-3.5-flash-lite"),
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.65, max_output_tokens=2000),
    )
    raw = (response.text or "").strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1].removesuffix("```").strip()
    story = json.loads(raw)
    if not isinstance(story.get("scenes"), list) or len(story["scenes"]) != 2:
        raise ValueError("The story planner did not return exactly two scenes.")
    if any(not s.get("video_prompt") for s in story["scenes"]):
        raise ValueError("A scene is missing its video prompt.")
    story["title"] = str(story.get("title") or "Aurelora Storybook")
    story["logline"] = str(story.get("logline") or idea)
    story["characters"] = {"hero": hero, "friend": friend, "looks": looks}
    return story



def _story_plan(idea: str, theme: str, hero: str, friend: str, looks: str) -> dict:
    """Use Gemini when available, but never block story creation during a Gemini outage."""
    errors = []
    configured_model = os.getenv("AURELORA_TEXT_MODEL", "gemini-3.5-flash-lite")
    fallback_model = os.getenv("AURELORA_TEXT_FALLBACK_MODEL", "gemini-3.8-flash")
    for model in dict.fromkeys([configured_model, fallback_model]):
        try:
            plan = _gemini_story_plan(idea, theme, hero, friend, looks, model=model)
            plan["planning_mode"] = "gemini"
            plan["planner_model"] = model
            return plan
        except Exception as exc:
            errors.append(f"{model}: {type(exc).__name__}: {str(exc)[:180]}")

    # This fallback keeps the free video generator usable even when text API access fails.
    style = (
            "Premium cinematic 3D animated storybook film, dimensional stylized characters, expressive faces, "
            "detailed hair and clothing, richly modelled 3D environment, soft global illumination, natural shadows, "
            "cinematic camera movement and natural body animation. No flat illustration, no text or subtitles."
        )
        identity = (
            f"Keep the same two recurring characters in every scene: {hero} and {friend}. "
            f"Preserve their exact visual appearance: {looks}."
        )
        opening = (
            f"Story premise: {idea}. {hero} and {friend} appear in the same scene. "
            "Show a small challenge or emotional moment beginning, with a clear visible reaction."
        )
        ending = (
            f"Continue the story: {hero} and {friend} work together and reach a positive outcome. "
            "Show visible movement, a natural interaction, expressive smiles and a warm ending."
        )
        plan = {
            "title": idea.strip()[:70] or f"A {theme.lower()} story",
            "logline": idea.strip(),
            "scenes": [
                {
                    "heading": "The beginning",
                    "story_beat": opening,
                    "video_prompt": f"{style} {identity} Opening wide shot. {opening} Gentle camera dolly-in.",
                    "dialogue_and_audio": f'{hero}: "Let us see what we can do." Soft environmental ambience.',
                },
                {
                    "heading": "A happy ending",
                    "story_beat": ending,
                    "video_prompt": f"{style} {identity} Continue directly from the preceding moment with identical characters. {ending} Finish on a cinematic two-shot.",
                    "dialogue_and_audio": f'{friend}: "We did it together!" Gentle uplifting sound and natural ambience.',
                },
            ],
            "characters": {"hero": hero, "friend": friend, "looks": looks},
            "planning_mode": "local_fallback",
            "planner_note": " | ".join(errors),
        }
        return plan

def _local_video(value) -> Path:
    if isinstance(value, dict):
        value = value.get("path") or value.get("name")
    if isinstance(value, (str, Path)) and Path(value).is_file():
        return Path(value)
    raise RuntimeError("The LTX Space did not return a local video file.")


def _make_video(story: dict, token: str) -> bytes:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    client = Client(SPACE, token=token, verbose=False, httpx_kwargs={"timeout": 900.0})
    seed = random.randint(1, 2_000_000_000)
    clips = []

    with tempfile.TemporaryDirectory(prefix="aurelora_ltx_") as tmp:
        folder = Path(tmp)
        reference = None
        for index, scene in enumerate(story["scenes"], 1):
            chars = story["characters"]
            prompt = (
                "Cinematic high-quality 3D animated storybook movie, fully dimensional stylized 3D characters, "
                "expressive faces, detailed hair and fabric, natural body movement, beautifully rendered 3D "
                "environment, soft global illumination, cinematic shadows and depth of field. "
                f"Story: {story['title']}. Characters: {chars['hero']} and {chars['friend']}. "
                f"Keep their exact appearance: {chars['looks']}. Scene {index} of 2. "
                f"{scene['video_prompt']} Audio/dialogue: {scene.get('dialogue_and_audio', '')}. "
                "Create matching synchronized speech, ambience and sound effects. No text, subtitles or logos."
            )
            if reference:
                prompt += (
                    " Continue directly from the provided previous-scene final frame. Preserve the exact "
                    "same characters and visual style, and move the story forward without redesigning anyone."
                )
            result = client.predict(
                prompt,
                handle_file(str(reference)) if reference else None,
                512, 896, 3.0, seed, "conv", False, False, False,
                api_name="/run",
            )
            output = result[0] if isinstance(result, (tuple, list)) else result
            clip = folder / f"scene_{index:02d}.mp4"
            shutil.copy2(_local_video(output), clip)
            clips.append(clip)

            if index == 1:
                frame = folder / "scene_01_final.jpg"
                extracted = subprocess.run(
                    [ffmpeg, "-y", "-sseof", "-0.15", "-i", str(clip), "-frames:v", "1", "-q:v", "2", str(frame)],
                    capture_output=True, text=True, timeout=60,
                )
                if extracted.returncode or not frame.is_file() or frame.stat().st_size < 1000:
                    raise RuntimeError("Could not prepare the first scene's final frame for character continuity.")
                reference = frame

        listing = folder / "clips.txt"
        listing.write_text("\n".join(f"file '{p.as_posix()}'" for p in clips), encoding="utf-8")
        final = folder / "aurelora_3d_storybook.mp4"
        joined = subprocess.run(
            [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(final)],
            capture_output=True, text=True, timeout=240,
        )
        if joined.returncode or not final.is_file() or final.stat().st_size < 10000:
            raise RuntimeError("Could not combine the generated AI scenes into a single MP4.")
        return final.read_bytes()


def render_video_maker() -> None:
    st.markdown("# 🎬 Aurelora 3D Storybook")
    st.write("Create a short cinematic 3D animated story with moving characters, connected scenes and generated audio.")
    st.caption("AI video engine: Lightricks LTX-2.5 on the official Hugging Face ZeroGPU Space.")

    with st.expander("Free usage and setup", expanded=True):
        st.info(
            "Hugging Face currently includes 5 minutes of ZeroGPU usage per 24 hours for free accounts. "
            "Aurelora creates two 3-second AI scenes to keep generation short. Depending on GPU reservation "
            "and queues, one story may use most or all of the daily allowance. It is not unlimited."
        )
        st.markdown(f"[Open LTX-2.5]({SPACE_URL}) · [Create a free read token]({TOKEN_URL})")
        st.caption("Accept the gated model conditions first if requested: " + MODEL_ACCESS_URL)

    with st.form("aurelora_ltx_story_form"):
        idea = st.text_area("Describe your story", placeholder="A shy new student arrives at school. Two classmates invite them to play and help them feel welcome.", height=100, max_chars=1200)
        theme = st.selectbox("Theme", THEMES)
        left, right = st.columns(2)
        with left:
            hero = st.text_input("Main character", "Ari", max_chars=40)
        with right:
            friend = st.text_input("Second character", "Mira", max_chars=40)
        looks = st.text_area(
            "Character appearance (kept consistent)",
            "Ari: young child, warm brown skin, short wavy dark hair, teal hoodie, navy trousers and white trainers. "
            "Mira: young child, medium brown skin, long dark hair tied back, violet jacket, light trousers and red shoes.",
            height=90, max_chars=800,
        )
        create = st.form_submit_button("✨ Write my story", type="primary", use_container_width=True)

    if create:
        if not all((idea.strip(), hero.strip(), friend.strip(), looks.strip())):
            st.warning("Enter a story idea, both character names and their appearance.")
        else:
            try:
                with st.spinner("Writing the story and planning the shots..."):
                    st.session_state["aurelora_ltx_story"] = _story_plan(idea.strip(), theme, hero.strip(), friend.strip(), looks.strip())
                st.session_state.pop("aurelora_ltx_video", None)
                if st.session_state["aurelora_ltx_story"].get("planning_mode") == "local_fallback":
                    st.warning("Gemini's story service is unavailable. Aurelora created a local two-scene plan, so you can still try AI video generation.")
                    with st.expander("Story-planning diagnostic"):
                        st.code(st.session_state["aurelora_ltx_story"].get("planner_note", "No extra details."))
                else:
                    st.success("Your AI-written story is ready. Review the scenes below.")
            except Exception as exc:
                st.error(f"Could not create the story plan: {type(exc).__name__}: {str(exc)[:300]}")

    story = st.session_state.get("aurelora_ltx_story")
    if not story:
        st.markdown("### From your idea to a mini animated film")
        st.write("Aurelora writes the story. LTX-2.5 generates the moving characters, cinematic environments and synchronized sound.")
        return

    st.divider()
    st.subheader(story["title"])
    st.write(story["logline"])
    for i, scene in enumerate(story["scenes"], 1):
        with st.expander(f"Scene {i}: {scene.get('heading', 'Story scene')}"):
            st.write(scene.get("story_beat", ""))
            st.caption(scene.get("dialogue_and_audio", ""))

    video = st.session_state.get("aurelora_ltx_video")
    if video:
        st.video(video, format="video/mp4")
        st.download_butt
