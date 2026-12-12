# KindSpace AI — Student Digital Safety Learning Prototype

KindSpace AI is the GitHub project and repository name. The app interface is branded as Aurelora AI. It is a Streamlit learning prototype for digital citizenship and online wellbeing. It helps students practise respectful communication and think through safe next steps. It is not a counselling, emergency, moderation or safeguarding service.

## Features

- **Cyberbullying Detector:** assess possible targeting patterns, distinguish a single disagreement from repeated behaviour, and suggest safer next steps. AI risk indicators are not verified findings.
- **Emotional Awareness AI:** identify possible feeling words, reflect on what may be contributing, and consider practical coping and support options. It does not diagnose.
- **Digital Citizenship Academy:** five short lessons with knowledge checks and AI-generated five-question practice quizzes.
- **SafeSpace Dashboard:** show privacy-preserving session totals, safety-check trends, lesson completion and quiz progress.
- **Check a message:** consider possible bullying, exclusion, hurtful language, threats, distress signals and claims that may need checking.
- **Rewrite it kindly:** express a reasonable point more respectfully.
- **Help me reply safely:** practise a calm response and know when to stop, block/report or ask a trusted adult.
- **Create a kindness mini-story:** learn through a short, fictional story.
- **Animated Story Creator:** use a local Ollama model (Qwen3:4B, Qwen2.5:3B or Llama 3.2) to write a scene-by-scene story, then render recurring procedural 3D cartoon characters and environments in the browser. Record and download a captioned WebM video. No per-video AI credits or external video-generation API are used. This first version has no spoken-audio track.
- **Voice dictation:** record a short message, transcribe it with Gemini, review or edit the transcript, and then send it to Aurelora.

## Technology

- Python and Streamlit.
- Ollama local API for story writing and structured scene plans.
- Three.js in the browser for procedural 3D character animation and WebM recording.
- Gemini Developer API for the other AI chat, learning and voice-dictation features. Gemini is optional for the local Animated Story Creator.
- GitHub and Streamlit Community Cloud.

## Run locally on Windows

1. Install Python 3.10 or later and install Ollama from https://ollama.com/download.
2. Pull at least one local model. Recommended command: ollama pull qwen3:4b. The app also supports qwen2.5:3b and llama3.2:latest.
3. Open the Aurelora project folder in Command Prompt.
4. Install dependencies by running: python -m pip install -r requirements.txt.
5. Open the Ollama desktop app, then run: python -m streamlit run app.py. You can also double-click START_AURELORA_LOCAL.bat.
6. The Animated Story Creator works locally without a Gemini key. Add GEMINI_API_KEY in .streamlit/secrets.toml only if you also want the other Gemini-powered chat, learning and voice-dictation features.

The story-writing request goes to your local Ollama server at http://127.0.0.1:11434. The 3D renderer downloads Three.js from its CDN when opened, so the browser needs an internet connection for the animation preview.

## Deployment

Use app.py as the Streamlit main file. Other Gemini-powered features require GEMINI_API_KEY in Streamlit Secrets. The local Animated Story Creator cannot reach Ollama running on a user's PC from Streamlit Community Cloud. Run Aurelora locally on the same computer as Ollama to use the no-credit story creator. The existing cloud deployment can remain available for other features.

## Safety and privacy limitations

Aurelora can make mistakes and cannot reliably identify every instance of bullying, misinformation, distress, abuse or danger. It does not contact an adult, report content, block users or provide emergency support. For serious situations, students should tell a trusted adult immediately; if someone is in immediate danger, get an adult and contact local emergency services.

Do not enter real student names, contact details, school names, passwords, private conversations, images or other sensitive information. The local story creator sends its story prompt to Ollama on the same computer. The browser loads the Three.js library from a public CDN. Other Gemini-powered features are subject to Google's current Gemini API terms and data-use policies.

Chat conversations, Academy scores, activity counts and SafeSpace trends are kept only in the active Streamlit session. They are not permanently saved or shared across browsers or devices.

## Tests

Run: python -m unittest -v test_prompts test_academy test_knowledge_base.

Never commit a real API key, OAuth client secret, cookie secret or local secrets file.
