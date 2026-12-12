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
- **Animated Story Creator:** use Magic Hour to generate AI video clips with optional narration. It requires a Magic Hour API key and account credits.
- **Free Cartoon Video Maker:** create template-driven, browser-rendered cartoon videos with two animated characters, themed story beats and captions. Video rendering happens in each visitor's browser and does not call a paid video-generation API. There is no provider video-credit counter or per-video fee. This is a lightweight cartoon animation maker, not a photorealistic or open-ended AI video diffusion model. It exports WebM where the browser supports MediaRecorder; it has no spoken audio in this first version.
- **Voice dictation:** record a short message, transcribe it with Gemini, review or edit the transcript, and then send it to Aurelora.

## Technology

- Python and Streamlit.
- Gemini Developer API using Google's google-genai SDK for Aurelora's AI chat, learning activities and voice dictation.
- Magic Hour API for the optional AI video clip workflow.
- HTML Canvas and browser MediaRecorder for the free cartoon video maker.
- GitHub and Streamlit Community Cloud.

## Run locally

1. Install Python 3.10 or later.
2. Install dependencies with python -m pip install -r requirements.txt.
3. Set GEMINI_API_KEY, or create .streamlit/secrets.toml with the Gemini key.
4. Add MAGIC_HOUR_API_KEY to enable the paid AI video clip workflow.
5. Start the app with python -m streamlit run app.py.

The Free Cartoon Video Maker does not need Gemini, Magic Hour, Ollama or any local video model. The browser renders and records the animation. Chrome or Edge on desktop are recommended for WebM recording. Device performance, browser support, and available download/storage space still apply.

## Deploy

Use app.py as the Streamlit main file. Add GEMINI_API_KEY to Streamlit app Secrets for Gemini-powered features. Add MAGIC_HOUR_API_KEY only if you want to enable the credit-based AI Animated Story Creator. Restart the app after changing dependencies or secrets.

The Free Cartoon Video Maker is client-side, so each visitor's browser renders the animation. It does not ask Streamlit Cloud to run a video diffusion model.

## Safety and privacy limitations

Aurelora can make mistakes and cannot reliably identify every instance of bullying, misinformation, distress, abuse or danger. It does not contact an adult, report content, block users or provide emergency support. For serious situations, students should tell a trusted adult immediately; if someone is in immediate danger, get an adult and contact local emergency services.

Do not enter real student names, contact details, school names, passwords, private conversations, images or other sensitive information. The free cartoon maker uses the entered story title and fictional character names only to create a local browser animation. Other Gemini-powered features are subject to Google's current Gemini API terms and data-use policies.

Chat conversations, Academy scores, activity counts and SafeSpace trends are kept only in the active Streamlit session. They are not permanently saved or shared across browsers or devices.

## Tests

Run python -m unittest -v test_prompts test_academy test_knowledge_base.

Never commit a real API key, OAuth client secret, cookie secret or local secrets file.