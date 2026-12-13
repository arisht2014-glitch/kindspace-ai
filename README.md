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


## Canva integration for Video Creator

Canva is the required presentation engine for Video Creator. Aurelora writes the lesson outline and narration, Canva generates the editable presentation, and Aurelora exports every Canva page and embeds those actual pages into the narrated MP4. If Canva cannot create or export the complete presentation, Aurelora shows the error instead of silently substituting its own slides.

### One-time Canva setup and persistent background connection

Canva must be authorized once by the account owner. To keep it connected across Streamlit restarts and browser sessions, Aurelora stores the rotating refresh token encrypted in a private Supabase table. Access and refresh tokens are never sent to the browser.

1. Complete the Canva Developer Portal setup above and save the matching `CANVA_CLIENT_SECRET` in Streamlit Secrets.

2. Create a Supabase project at [Supabase](https://supabase.com/dashboard). Copy its Project URL and a server-only Secret API key from Project Settings → API Keys. Use a Secret key (`sb_secret_...`) or the legacy `service_role` key. It must stay server-side; it bypasses Row Level Security. [Supabase API key guidance](https://supabase.com/docs/guides/getting-started/api-keys)

3. In the Supabase SQL Editor, run the complete migration:
   `supabase/migrations/20261213_canva_oauth_vault.sql`
   This creates one encrypted-token row with RLS enabled and no access for the public or authenticated client roles. Only the server-side service role can use it.

4. Generate a Fernet encryption key on a trusted computer with:
   `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
   Keep the generated value private. Do not send it in chat or commit it to GitHub.

5. In Streamlit Community Cloud → Aurelora → **Manage app → Settings → Secrets**, add these alongside the existing Canva secret:

```toml
CANVA_CLIENT_SECRET = "your-canva-client-secret"
SUPABASE_URL = "https://your-project-ref.supabase.co"
SUPABASE_SECRET_KEY = "your-server-only-supabase-secret-key"
CANVA_TOKEN_ENCRYPTION_KEY = "your-private-fernet-key"
```

6. Refresh Aurelora. The **Connect Canva** button appears only until the first authorization is complete. After approval, Aurelora saves the encrypted refresh token in Supabase, hides the button, and refreshes Canva authorization in the background. If access is revoked or the refresh token becomes invalid, one new authorization is required.

**Important shared-account warning:** Aurelora currently has no user login. A permanent Canva connection is therefore an app-wide shared Canva account. Anyone who can access Video Creator may use that Canva account and its AI allowance. Restrict access to the app or add user authentication and per-user limits before making this public.

The Design Generation API requires the connected Canva user to have the `design_generation` capability (the user's Canva AI and Magic Design eligibility and team permissions determine this) and uses the user's Canva AI allowance. A successful connection alone does not guarantee that Canva will permit design generation. [Capabilities reference](https://www.canva.dev/docs/apps/rest-apis/reference/users/get-user-capabilities/) · [Generation API requirements](https://www.canva.dev/docs/apps/rest-apis/reference/generations/create-design-generation-job/)

## Safety and privacy limitations

Aurelora can make mistakes and cannot reliably identify every instance of bullying, misinformation, distress, abuse or danger. It does not contact an adult, report content, block users or provide emergency support. For serious situations, students should tell a trusted adult immediately; if someone is in immediate danger, get an adult and contact local emergency services.

Do not enter real student names, contact details, school names, passwords, private conversations, images or other sensitive information. The Video Maker sends its scene narration text to an external online speech service when voiceover is enabled. Other Gemini-powered features are subject to Google's current Gemini API terms and data-use policies.

Chat conversations, Academy scores, activity counts and SafeSpace trends are kept only in the active Streamlit session. They are not permanently saved or shared across browsers or devices.

## Tests

Run: python -m unittest -v test_prompts test_academy test_knowledge_base.

Never commit a real API key, OAuth client secret, cookie secret or local secrets file.