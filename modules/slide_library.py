"""Curated, topic-matched GitHub learning slides for Aurelora videos.

The app retrieves public educational source decks, extracts slide titles and
teaching points, and feeds those points into the video script and presentation.
It retains source links and licences and filters sensitive material for a
student audience.
"""
import re
import requests
import streamlit as st

GITHUB_HEADERS = {"User-Agent": "Aurelora-AI-Educational-Video-Creator/1.0"}

RESOURCES = [
    {
        "id": "digital_civility",
        "title": "Introduction to Digital Civility",
        "description": "Positive online communities, empathy, online identity, cyberbullying and upstander behaviour.",
        "url": "https://github.com/Roblox/creator-docs/blob/main/content/en-us/education/resources/intro-to-digital-civility.md",
        "raw_url": "https://raw.githubusercontent.com/Roblox/creator-docs/main/content/en-us/education/resources/intro-to-digital-civility.md",
        "license": "CC BY 4.0",
        "attribution": "Roblox Creator Documentation — Intro to digital civility (CC BY 4.0)",
        "keywords": ["digital citizenship", "digital civility", "cyberbullying", "bullying", "kindness", "online kindness", "upstander", "bystander", "online behaviour", "online behavior", "online safety", "internet safety", "gaming", "social media", "privacy", "online identity", "positive community", "empathy", "respect online", "digital footprint", "feelings", "emotional awareness", "emotional intelligence", "friendship", "respect", "wellbeing", "well-being"],
        "format": "markdown",
    },
    {
        "id": "harassment",
        "title": "Harassment and Hate Speech — Teaching Slides",
        "description": "Recognising online harassment and understanding constructive user and platform responses.",
        "url": "https://github.com/trust-safety-teaching-consortium/TeachingTrustSafety/tree/main/Consortium_Harassment_and_Hate_Speech",
        "raw_url": "https://raw.githubusercontent.com/trust-safety-teaching-consortium/TeachingTrustSafety/main/Consortium_Harassment_and_Hate_Speech/presentation.tex",
        "license": "CC0 1.0",
        "attribution": "Trust & Safety Teaching Consortium — Harassment and Hate Speech (CC0 1.0)",
        "keywords": ["cyberbullying", "bullying", "harassment", "hate speech", "online abuse", "hurtful messages", "online conflict", "report bullying", "kindness", "safe reply"],
        "format": "tex",
    },
    {
        "id": "moderation",
        "title": "Content Moderation — Teaching Slides",
        "description": "Community rules, moderation, reporting and balancing safety with participation.",
        "url": "https://github.com/trust-safety-teaching-consortium/TeachingTrustSafety/tree/main/Consortium_Content_Moderation",
        "raw_url": "https://raw.githubusercontent.com/trust-safety-teaching-consortium/TeachingTrustSafety/main/Consortium_Content_Moderation/presentation.tex",
        "license": "CC0 1.0",
        "attribution": "Trust & Safety Teaching Consortium — Content Moderation (CC0 1.0)",
        "keywords": ["content moderation", "report", "reporting", "safe space", "community rules", "platform safety", "online safety", "screenshot checker", "safe community", "safespace", "safe space dashboard", "digital wellbeing"],
        "format": "tex",
    },
    {
        "id": "information",
        "title": "Information Environment — Teaching Slides",
        "description": "Misinformation, disinformation, media literacy and checking claims before sharing.",
        "url": "https://github.com/trust-safety-teaching-consortium/TeachingTrustSafety/tree/main/Consortium_Information_Environment",
        "raw_url": "https://raw.githubusercontent.com/trust-safety-teaching-consortium/TeachingTrustSafety/main/Consortium_Information_Environment/presentation.tex",
        "license": "CC0 1.0",
        "attribution": "Trust & Safety Teaching Consortium — Information Environment (CC0 1.0)",
        "keywords": ["misinformation", "disinformation", "fake news", "media literacy", "rumours", "rumors", "fact check", "fact-check", "online information", "deepfake", "screenshot", "meme", "digital literacy", "ai generated content"],
        "format": "tex",
    },
]

AURELORA_OVERVIEW_TERMS = (
    "aurelora", "kindspace", "app features", "features of the app",
    "digital wellbeing app", "digital well-being app", "student safety app",
)

_UNSUITABLE = re.compile(
    r"\b(sexual|suicide|self[- ]harm|exploitation|grooming|stalking|"
    r"physical threats?|violent|terrorism|radicali[sz]ation|explicit|"
    r"pornograph|doxxing|blackmail)\b",
    re.IGNORECASE,
)


@st.cache_data(ttl=21600, show_spinner=False)
def _download_source(url):
    response = requests.get(url, headers=GITHUB_HEADERS, timeout=15)
    response.raise_for_status()
    if len(response.content) > 800_000:
        raise ValueError("Source file is larger than the learning-library limit.")
    return response.text


def _normalise(text):
    return re.sub(r"\s+", " ", str(text or "").lower()).strip()


def _clean_text(text):
    text = re.sub(r"https?://\S+", "", str(text))
    text = re.sub(r"\\[A-Za-z]+\*?(?:\[[^\]]*\])?", " ", text)
    text = re.sub(r"\\[{}%$&#_]", " ", text)
    text = re.sub(r"[{}$]", " ", text)
    text = re.sub(r"[%&_]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip(" \t\r\n•-")


def _extract_tex_slides(raw, limit=12):
    """Extract actual frame headings and teaching points from a Beamer source deck."""
    document = raw.split(r"\begin{document}", 1)[-1]
    frames = re.split(r"\\begin\{frame\}(?:\[[^\]]*\])?", document)
    slides = []
    for frame in frames:
        frame = re.split(r"\\note(?:\[[^\]]*\])?\s*\{", frame, maxsplit=1)[0]
        if _UNSUITABLE.search(frame):
            continue
        title_match = re.match(r"\s*\{([^}]*)\}", frame)
        title = _clean_text(title_match.group(1)) if title_match else ""
        body = frame[title_match.end():] if title_match else frame
        body = re.sub(r"\\item\b", "\n• ", body)
        body = re.sub(r"\\(?:begin|end)\{[^}]+\}", "\n", body)
        body = re.sub(r"\\[A-Za-z]+\*?(?:\[[^\]]*\])?", " ", body)
        body = re.sub(r"\\[{}%$&#_]", " ", body)
        body = re.sub(r"\{([^{}]*)\}", r"\1", body)
        body = re.sub(r"[{}$]", " ", body)
        body = re.sub(r"https?://\S+", "", body)
        body = re.sub(r"[%&_]", " ", body)
        points = []
        for line in body.splitlines():
            line = _clean_text(line)
            if not line or re.search(r"includegraphics|vspace|hspace|centering|titlepage|author|institute|date", line, re.I):
                continue
            if len(line) >= 18:
                points.append(line[:300])
        if title or points:
            slides.append({"title": (title or "Learning point")[:100], "points": points[:5]})
        if len(slides) >= limit:
            break
    return slides


def _extract_markdown_slides(raw, limit=12):
    """Turn lesson headings and lists into slide-sized learning reference units."""
    slides = []
    current_title = "Introduction"
    current_points = []

    def flush():
        nonlocal current_title, current_points
        if current_points:
            slides.append({"title": current_title[:100], "points": current_points[:5]})
        current_points = []

    for raw_line in raw.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        heading = re.match(r"^#{1,4}\s+(.+)", line)
        if heading:
            flush()
            current_title = re.sub(r"[*_]", "", heading.group(1)).strip()
            continue
        line = re.sub(r"^\s*[-*0-9.)]+\s*", "", line)
        line = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", line)
        line = line.replace(chr(96), "").replace("*", "").replace("_", "")
        line = re.sub(r"https?://\S+", "", line).strip()
        if len(line) >= 25:
            current_points.append(line[:300])
    flush()
    return slides[:limit]


def get_relevant_learning_sources(topic):
    """Return matched source decks, extracted slide units, context and fetch failures."""
    topic_text = _normalise(topic)
    selected_ids = []
    if any(term in topic_text for term in AURELORA_OVERVIEW_TERMS):
        selected_ids.extend(["digital_civility", "harassment", "moderation", "information"])

    feature_rules = [
        (("cyberbullying", "bullying", "harassment", "hurtful message", "hate speech", "safe reply", "reply safely"), ("digital_civility", "harassment")),
        (("digital citizen", "digital civility", "kindness", "empathy", "friendship", "respect online", "feelings", "emotional awareness", "emotional intelligence", "wellbeing", "well-being"), ("digital_civility",)),
        (("safe space", "safespace", "report", "moderation", "community rules", "online safety", "privacy", "platform safety"), ("moderation", "digital_civility")),
        (("fake news", "misinformation", "disinformation", "fact check", "fact-check", "deepfake", "screenshot", "meme", "media literacy"), ("information",)),
    ]
    for triggers, resource_ids in feature_rules:
        if any(trigger in topic_text for trigger in triggers):
            selected_ids.extend(resource_ids)

    # The source library should still contribute useful reference material for
    # broad student-learning topics that do not match a narrow keyword.
    if not selected_ids:
        selected_ids.extend(["digital_civility", "moderation"])

    selected_ids = list(dict.fromkeys(selected_ids))[:4]
    resources_by_id = {item["id"]: item for item in RESOURCES}
    selected = [resources_by_id[item_id] for item_id in selected_ids if item_id in resources_by_id]

    contexts, sources, reference_slides, failures = [], [], [], []
    for item in selected:
        try:
            raw = _download_source(item["raw_url"])
            extracted = _extract_tex_slides(raw) if item["format"] == "tex" else _extract_markdown_slides(raw)
            if not extracted:
                raise ValueError("No suitable teaching slides could be extracted.")
            rendered = []
            for slide in extracted[:8]:
                point_text = "\n".join("• " + point for point in slide["points"])
                rendered.append("SLIDE: " + slide["title"] + ("\n" + point_text if point_text else ""))
                reference_slides.append({
                    "source_id": item["id"],
                    "source_title": item["title"],
                    "title": slide["title"],
                    "points": slide["points"],
                    "url": item["url"],
                    "license": item["license"],
                    "attribution": item["attribution"],
                })
            contexts.append(
                "SOURCE DECK: " + item["title"] + "\nLICENSE: " + item["license"] + "\n"
                "EXTRACTED SLIDES:\n" + "\n\n".join(rendered)
            )
            sources.append({
                "id": item["id"],
                "title": item["title"],
                "url": item["url"],
                "license": item["license"],
                "attribution": item["attribution"],
                "slides_extracted": len(extracted),
            })
        except Exception as exc:
            failures.append({"title": item["title"], "error": str(exc)[:200]})

    reference_slides = reference_slides[:16]
    return {
        "context": "\n\n---\n\n".join(contexts)[:11000],
        "sources": sources,
        "reference_slides": reference_slides,
        "failures": failures,
        "matched_resources": [item["title"] for item in selected],
    }


def render_library_panel():
    """Show the curated topic library and explain how it is used."""
    with st.expander("📚 GitHub learning slide library — connected", expanded=False):
        st.write(
            "Aurelora matches each video topic to relevant public teaching decks, "
            "extracts their actual slide headings and learning points, and uses them "
            "to shape the new Aurelora presentation and narration."
        )
        for item in RESOURCES:
            st.markdown(f"**[{item['title']}]({item['url']})**")
            st.caption(f"{item['description']} · {item['license']}")
        st.caption(
            "CC0 teaching decks are freely reusable. Digital Civility material is CC BY 4.0 "
            "and is attributed in the generated presentation/video."
        )
