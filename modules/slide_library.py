"""Curated GitHub learning-slide references for Aurelora's educational video creator."""
import re
import requests
import streamlit as st

GITHUB_HEADERS = {"User-Agent": "Aurelora-AI-Educational-Video-Creator/1.0"}
RESOURCES = [
    {
        "id": "digital_civility",
        "title": "Introduction to Digital Civility",
        "description": "Digital citizenship, positive online communities, cyberbullying response and upstander behaviour.",
        "url": "https://github.com/Roblox/creator-docs/blob/main/content/en-us/education/resources/intro-to-digital-civility.md",
        "raw_url": "https://raw.githubusercontent.com/Roblox/creator-docs/main/content/en-us/education/resources/intro-to-digital-civility.md",
        "license": "CC BY 4.0",
        "attribution": "Roblox Creator Documentation — Intro to digital civility (CC BY 4.0)",
        "keywords": ["digital citizenship", "digital civility", "cyberbullying", "bullying", "kindness", "online kindness", "upstander", "bystander", "online behaviour", "online behavior", "online safety", "internet safety", "gaming", "social media", "privacy", "online identity", "positive community", "empathy", "respect online", "digital footprint"],
        "format": "markdown",
    },
    {
        "id": "harassment",
        "title": "Harassment and Hate Speech — Teaching Slides",
        "description": "Understanding online harassment, its impact, and practical platform/user response frameworks.",
        "url": "https://github.com/trust-safety-teaching-consortium/TeachingTrustSafety/tree/main/Consortium_Harassment_and_Hate_Speech",
        "raw_url": "https://raw.githubusercontent.com/trust-safety-teaching-consortium/TeachingTrustSafety/main/Consortium_Harassment_and_Hate_Speech/presentation.tex",
        "license": "CC0 1.0",
        "attribution": "Trust & Safety Teaching Consortium — Harassment and Hate Speech (CC0 1.0)",
        "keywords": ["cyberbullying", "bullying", "harassment", "hate speech", "online abuse", "hurtful messages", "online conflict", "report bullying"],
        "format": "tex",
    },
    {
        "id": "moderation",
        "title": "Content Moderation — Teaching Slides",
        "description": "How online communities set expectations, handle reports and balance safety with participation.",
        "url": "https://github.com/trust-safety-teaching-consortium/TeachingTrustSafety/tree/main/Consortium_Content_Moderation",
        "raw_url": "https://raw.githubusercontent.com/trust-safety-teaching-consortium/TeachingTrustSafety/main/Consortium_Content_Moderation/presentation.tex",
        "license": "CC0 1.0",
        "attribution": "Trust & Safety Teaching Consortium — Content Moderation (CC0 1.0)",
        "keywords": ["content moderation", "report", "reporting", "safe space", "community rules", "platform safety", "online safety", "screenshot checker", "safe community"],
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
        "keywords": ["misinformation", "disinformation", "fake news", "media literacy", "rumours", "rumors", "fact check", "fact-check", "online information", "deepfake"],
        "format": "tex",
    },
]

_UNSUITABLE = re.compile(
    r"\b(sexual|suicide|self[- ]harm|exploitation|grooming|stalking|"
    r"physical threats?|violent|terrorism|radicali[sz]ation|explicit|"
    r"pornograph|doxxing|blackmail)\b",
    re.IGNORECASE,
)


@st.cache_data(ttl=86400, show_spinner=False)
def _download_source(url):
    response = requests.get(url, headers=GITHUB_HEADERS, timeout=12)
    response.raise_for_status()
    if len(response.content) > 800_000:
        raise ValueError("Source file is larger than the learning-library limit.")
    return response.text


def _clean_markdown(raw, limit=2600):
    text = re.sub(r"(?m)^#{1,6}\s*", "", raw)
    text = re.sub(r"(?m)^\s*[-*]\s*", "• ", text)
    text = re.sub(r"\!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = text.replace(chr(96), "")
    text = re.sub(r"\n{3,}", "\n\n", text)
    keep = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.lower().startswith(("download", "related articles", "on this page")):
            continue
        keep.append(line[:500])
    return "\n".join(keep)[:limit]


def _clean_tex_slides(raw, limit=3600):
    """Extract slide headings/bullets, excluding speaker notes and sensitive frames."""
    raw = raw.split(r"\begin{document}", 1)[-1]
    frames = re.split(r"\\begin\{frame\}(?:\[[^\]]*\])?", raw)
    extracted = []
    for frame in frames:
        frame = re.split(r"\\note(?:\[[^\]]*\])?\s*\{", frame, maxsplit=1)[0]
        if _UNSUITABLE.search(frame):
            continue
        title_match = re.match(r"\s*\{([^}]*)\}", frame)
        title = title_match.group(1).strip() if title_match else ""
        body = frame[title_match.end():] if title_match else frame
        body = re.sub(r"\\item\b", "\n• ", body)
        body = re.sub(r"\\(?:begin|end)\{[^}]+\}", " ", body)
        body = re.sub(r"\\[A-Za-z]+\*?(?:\[[^\]]*\])?", " ", body)
        body = re.sub(r"\\[{}%$&#_]", " ", body)
        body = re.sub(r"\{([^{}]*)\}", r"\1", body)
        body = re.sub(r"[{}$]", " ", body)
        body = re.sub(r"https?://\S+", "", body)
        body = re.sub(r"[%&_]", " ", body)
        lines = []
        for line in body.splitlines():
            line = re.sub(r"\s+", " ", line).strip()
            if not line or re.search(r"includegraphics|vspace|hspace|centering|titlepage", line, re.I):
                continue
            lines.append(line[:350])
        block = ("SLIDE: " + title + "\n" if title else "") + "\n".join(lines)
        if len(block.strip()) > 18:
            extracted.append(block.strip())
    return "\n\n".join(extracted)[:limit]


def get_relevant_learning_sources(topic):
    """Fetch matching GitHub resources and return extracted context plus attribution."""
    topic_text = str(topic or "").lower()
    selected = [
        item for item in RESOURCES
        if any(keyword in topic_text for keyword in item["keywords"])
    ]
    if not selected and any(word in topic_text for word in ("aurelora", "kindspace", "online", "digital", "safety", "student", "school")):
        selected = [RESOURCES[0]]

    contexts, sources, failures = [], [], []
    for item in selected[:3]:
        try:
            raw = _download_source(item["raw_url"])
            extracted = _clean_tex_slides(raw) if item["format"] == "tex" else _clean_markdown(raw)
            if not extracted.strip():
                raise ValueError("No suitable student-facing text was extracted.")
            contexts.append(
                f"SOURCE: {item['title']}\nLICENSE: {item['license']}\n"
                f"LEARNING MATERIAL (adapt ideas; do not copy slides verbatim):\n{extracted}"
            )
            sources.append({
                "title": item["title"],
                "url": item["url"],
                "license": item["license"],
                "attribution": item["attribution"],
            })
        except Exception:
            failures.append(item["title"])

    return {
        "context": "\n\n---\n\n".join(contexts)[:8500],
        "sources": sources,
        "failures": failures,
    }


def render_library_panel():
    """Show the curated GitHub slide/source library and its reuse terms."""
    with st.expander("📚 Aurelora topic slide library (GitHub)", expanded=False):
        st.caption(
            "Aurelora matches relevant educational material to your video topic. "
            "It creates new Aurelora slides and narration rather than copying third-party decks."
        )
        for item in RESOURCES:
            st.markdown(f"**[{item['title']}]({item['url']})**")
            st.caption(f"{item['description']}  ·  Reuse label: {item['license']}")
        st.caption(
            "Sources: Trust & Safety Teaching Consortium (CC0 1.0; attribution retained) "
            "and Roblox Creator Documentation (CC BY 4.0). Sensitive slide frames are excluded."
        )
