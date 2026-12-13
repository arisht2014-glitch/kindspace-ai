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


## Canva integration for Video Maker

Canva is the primary presentation-design engine when connected. Video Maker generates the slide outline and narration with Aurelora, asks Canva to create an editable presentation, and exports the Canva design as a PowerPoint (.pptx). If Canva is not connected or its generation/export API is unavailable, Video Maker automatically creates a PowerPoint backup with Aurelora's existing slide renderer. The narrated MP4 workflow remains available.

### Configure Canva

1. Create a **Private integration** in the [Canva Developer Portal](https://www.canva.dev/) for this initial Aurelora connection. Canva currently documents design generation as a preview API, and public integrations using preview APIs cannot pass public app review.
2. Enable Canva REST APIs and the scopes `design:content:write`, `design:content:read`, and `profile:read`. Aurelora checks the connected account's `design_generation` capability before attempting Canva AI generation.
3. Enable the **Design generation** capability if Canva makes it available to the integration. Canva currently documents this generation endpoint as a preview capability; availability is controlled by Canva and may not be enabled for every integration or account.
4. Add the deployed Streamlit app URL as an authorized redirect URL in the Canva Developer Portal, `https://numberguessinggame-k54yvrmdximyeymanxav2o.streamlit.app/`.
5. Add these values in Streamlit Community Cloud → App → Settings → Secrets (do not commit them to GitHub):

```toml
CANVA_CLIENT_ID = "your-canva-client-id"
CANVA_CLIENT_SECRET = "your-canva-client-secret"
CANVA_REDIRECT_URI = "https://numberguessinggame-k54yvrmdximyeymanxav2o.streamlit.app/"
```

6. Redeploy the app, open **PPT Video Creator**, and click **Connect Canva**. Authorize the requested permissions. The connection is held in the active Streamlit session; reconnect if the session expires.

The Canva design-generation API uses the user's Canva AI allowance. Canva may deny generation if the integration lacks the required capability or the user's allowance is exhausted; in either case Aurelora falls back to its built-in PowerPoint renderer. Canva's generated presentation is saved to the connected Canva account and exported as PPTX. The fallback deck uses rendered slide images and is not individually editable by text element.

## Safety and privacy limitations

Aurelora can make mistakes and cannot reliably identify every instance of bullying, misinformation, distress, abuse or danger. It does not contact an adult, report content, block users or provide emergency support. For serious situations, students should tell a trusted adult immediately; if someone is in immediate danger, get an adult and contact local emergency services.

Do not enter real student names, contact details, school names, passwords, private conversations, images or other sensitive information. The Video Maker sends its scene narration text to an external online speech service when voiceover is enabled. Other Gemini-powered features are subject to Google's current Gemini API terms and data-use policies.

Chat conversations, Academy scores, activity counts and SafeSpace trends are kept only in the active Streamlit session. They are not permanently saved or shared across browsers or devices.

## Tests

Run: python -m unittest -v test_prompts test_academy test_knowledge_base.

Never commit a real API key, OAuth client secret, cookie secret or local secrets file.