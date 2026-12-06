# KindSpace AI — Student Digital Safety Learning Prototype

KindSpace is a Streamlit learning prototype for digital citizenship and online wellbeing. It helps students practise respectful communication and think through safe next steps. It is not a counselling, emergency, moderation, or safeguarding service.

## Features
- **Check a message:** consider possible bullying, exclusion, hurtful language, threats, distress signals, and claims that may need checking.
- **Rewrite it kindly:** express a reasonable point more respectfully.
- **Help me reply safely:** practise a calm response and know when to stop, block/report, or ask a trusted adult.
- **Create a kindness mini-story:** learn through a short, fictional story.
- **Voice dictation:** record a short message, transcribe it with Gemini, review or edit the transcript, and then send it to KindSpace.

Voice dictation is built directly into the chat composer using Streamlit's microphone icon (`st.chat_input(accept_audio=True)`) and the Gemini Interactions API. The browser asks for microphone permission. Users record from the microphone icon; the app transcribes the recording and places the transcript directly into the same message box for review and editing. The transcript is not sent as a chat message until the user presses Send. The app requests `store=False` for the transcription interaction and does not add the raw audio recording to chat history. Transcript text then passes through the app's existing email, phone-number, and @username redaction before it is added to the conversation. This redaction does not detect every identifier, so do not speak real names, school names, addresses, passwords, or other sensitive information. The `store=False` option requests that the interaction not be stored as an Interactions resource; it does not override Google's terms or guarantee that no service logs exist. Audio and transcript processing remains subject to Google's current Gemini API terms and data-use policies.

The application does not create student accounts or persist chat history. The existing eight-request per-session demo limit remains in place.

## Technology
- Python and Streamlit (1.52.0 or later for audio-enabled `st.chat_input`)
- Gemini Developer API using Google's google-genai SDK (2.3.0 or later for the Interactions API)
- GitHub and Streamlit Community Cloud

## Run locally
1. Install Python 3.10 or later.
2. Install dependencies with `python -m pip install -r requirements.txt`.
3. Set `GEMINI_API_KEY`, or create `.streamlit/secrets.toml` containing:
   ```toml
   GEMINI_API_KEY = "your_real_key_here"
   ```
4. Start the app with `streamlit run app.py`.

Never commit a real API key or local secrets file.

## Tests
Run `python -m unittest -v test_prompts`.

## AI response and safety design
Task-specific instructions live in `kindspace_core.py`, separately from the Streamlit interface. Student text is length-checked, JSON-quoted, and explicitly treated as untrusted content rather than instructions. The model is asked to use cautious language, avoid unsupported assumptions, and prioritise trusted-adult support for urgent safety concerns.

The Gemini client is cached for reuse during Streamlit reruns. Each model request has a bounded timeout. Provider errors are not displayed verbatim.

## Deploy
Use `app.py` as the Streamlit main file and add `GEMINI_API_KEY` in Streamlit app secrets, then restart the app after changing dependencies or secrets.

## Safety and privacy limitations
KindSpace can make mistakes and cannot reliably identify every instance of bullying, misinformation, distress, abuse, or danger. It does not contact an adult, report content, block users, or provide emergency support. For serious situations, students should tell a trusted adult immediately; if someone is in immediate danger, get an adult and contact local emergency services.

Do not enter real student names, contact details, school names, passwords, private conversations, images, or other sensitive information. Review Google's current Gemini API terms and data-use policies before using the app with real student information. The `store=False` setting requests that an interaction not be stored as an Interaction resource; it does not override provider terms or guarantee that no service logs exist.

The eight-request cap is per browser session only, not a security-grade rate limiter. This is a classroom/demo prototype, not a production safeguarding system.