# KindSpace AI — Student Digital Safety Learning Prototype

KindSpace AI is the GitHub project and repository name. The app interface is branded as Aurelora AI. It is a Streamlit learning prototype for digital citizenship and online wellbeing. It helps students practise respectful communication and think through safe next steps. It is not a counselling, emergency, moderation or safeguarding service.

## Features

- **Cyberbullying Detector:** assess possible targeting patterns, distinguish a single disagreement from repeated behaviour, and suggest safer next steps.
- **Emotional Awareness AI:** identify possible feeling words, reflect on what may be contributing, and consider practical coping and support options. It does not diagnose.
- **Digital Citizenship Academy:** five short lessons with knowledge checks and AI-generated five-question practice quizzes.
- **SafeSpace Dashboard:** show privacy-preserving session totals, safety-check trends, lesson completion and quiz progress.
- **Check a message:** consider possible bullying, exclusion, hurtful language, threats, distress signals and claims that may need checking.
- **Rewrite it kindly:** express a reasonable point more respectfully.
- **Help me reply safely:** practise a calm response and know when to stop, block/report or ask a trusted adult.
- **Create a kindness mini-story:** learn through a short, fictional story.
- **Video Maker:** create short, template-driven 2.5D storybook cartoon videos with layered backgrounds, shaded characters, character movement, captions and optional spoken narration. Video frames render in the visitor's browser and do not use a paid video-generation API or video-provider credits. Narration is generated with the edge-tts package using Microsoft's online speech service and is mixed into the browser recording. The speech service is external, has no API key in this project, and may apply usage limits or change availability. The initial export is WebM with Opus audio where the browser supports it; it is not photorealistic AI video.
- **Voice dictation:** record a short message, transcribe it with Gemini, review or edit the transcript, and then send it to Aurelora.

## Technology

- Python and Streamlit.
- Gemini Developer API using Google's google-genai SDK for Aurelora's AI chat, learning activities and voice dictation.
- HTML Canvas and browser MediaRecorder for the Video Maker.
- edge-tts for optional neural narration. Narration text is sent to Microsoft's online speech service; do not include private or identifying information.
- GitHub and Streamlit Community Cloud.

## Run locally

1. Install Python 3.10 or later.
2. Install dependencies with: python -m pip install -r requirements.txt.
3. Set GEMINI_API_KEY, or create .streamlit/secrets.toml with the Gemini key.
4. Start the app with: python -m streamlit run app.py.

The Video Maker does not need Ollama, a local video model, a Magic Hour key or a paid video-generation API. Each visitor's browser renders and records the cartoon. For spoken narration, the Streamlit server needs outbound internet access to Microsoft's online speech service. Chrome and Edge desktop are recommended for WebM recording with audio.

## Deploy

Use app.py as the Streamlit main file. Add GEMINI_API_KEY to Streamlit app Secrets for Gemini-powered chat, learning and voice-dictation features. Video animation runs client-side; spoken narration uses the edge-tts online speech service. No Magic Hour secret is required.

## Safety and privacy limitations

Aurelora can make mistakes and cannot reliably identify every instance of bullying, misinformation, distress, abuse or danger. It does not contact an adult, report content, block users or provide emergency support. For serious situations, students should tell a trusted adult immediately; if someone is in immediate danger, get an adult and contact local emergency services.

Do not enter real student names, contact details, school names, passwords, private conversations, images or other sensitive information. The Video Maker sends its scene narration text to an external online speech service when voiceover is enabled. Other Gemini-powered features are subject to Google's current Gemini API terms and data-use policies.

Chat conversations, Academy scores, activity counts and SafeSpace trends are kept only in the active Streamlit session. They are not permanently saved or shared across browsers or devices.

## Tests

Run: python -m unittest -v test_prompts test_academy test_knowledge_base.

Never commit a real API key, OAuth client secret, cookie secret or local secrets file.