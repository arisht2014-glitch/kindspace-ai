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
- **3D Storybook Video Maker:** turn a written story idea into two short AI-generated cinematic 3D video scenes using Lightricks LTX-2.5 on its official Hugging Face ZeroGPU Space. The second scene can use the first scene's final frame as an image reference to help maintain character appearance. LTX-2.5 generates synchronized sound with the video, and Aurelora combines the clips into a downloadable MP4. This is a genuine hosted AI video-generation workflow, replacing the previous browser-drawn 2.5D animation. The free Hugging Face quota is small and shared GPU capacity may queue or reject requests; generation is not unlimited or guaranteed to be free forever.
- **Voice dictation:** record a short message, transcribe it with Gemini, review or edit the transcript, and then send it to Aurelora.

## Technology

- Python and Streamlit.
- Gemini Developer API using Google's google-genai SDK for Aurelora's chat, story planning, learning activities and voice dictation.
- Lightricks LTX-2.5 hosted Space, accessed through the Gradio Python Client, for video and synchronized audio generation.
- imageio-ffmpeg for extracting a scene reference frame and combining MP4 clips.
- GitHub and Streamlit Community Cloud.

## Run locally

1. Install Python 3.10 or later.
2. Install dependencies with: `python -m pip install -r requirements.txt`.
3. Set `GEMINI_API_KEY`, or create `.streamlit/secrets.toml` with the Gemini key.
4. Start the app with: `python -m streamlit run app.py`.

## Configure AI video generation

1. Create a free account at [Hugging Face](https://huggingface.co/).
2. Open [Lightricks/LTX-2.5-Diffusers](https://huggingface.co/Lightricks/LTX-2.5-Diffusers) and accept its gated model conditions if Hugging Face requests them.
3. Create a Hugging Face **Read** access token at [Hugging Face tokens](https://huggingface.co/settings/tokens).
4. Paste the token into Aurelora's Video Maker password field when generating a story. The token is used to authenticate with the official LTX-2.5 Space and is not written into the repository.

An app owner may instead configure `HF_TOKEN` in Streamlit Secrets. In that setup, all visitors use the same account's daily GPU quota. For independent usage, let each visitor provide their own token. Never commit a real token to GitHub.

Hugging Face currently lists 5 minutes of ZeroGPU usage per 24 hours for free accounts. Aurelora limits each story to two 3-second scenes to make the small allowance more practical, but actual quota usage depends on GPU reservation and queue conditions. It may be enough for one story or less. This is not unlimited free generation.

## Deploy

Use `app.py` as the Streamlit main file. Add `GEMINI_API_KEY` to Streamlit Secrets for Gemini-powered features. Add `HF_TOKEN` only when you deliberately want every visitor to share one Hugging Face account's video quota; otherwise each visitor should enter their own Hugging Face read token in Video Maker.

## Safety and privacy limitations

Aurelora can make mistakes and cannot reliably identify every instance of bullying, misinformation, distress, abuse or danger. It does not contact an adult, report content, block users or provide emergency support. For serious situations, students should tell a trusted adult immediately; if someone is in immediate danger, get an adult and contact local emergency services.

Do not enter real student names, contact details, school names, passwords, private conversations, images or other sensitive information. Story prompts and character descriptions are sent to the Gemini API for story planning, and the prompts and optional reference frame are sent to Hugging Face's LTX-2.5 Space for video generation. Review the current terms of those services before use.

Chat conversations, Academy scores, activity counts and SafeSpace trends are kept only in the active Streamlit session. They are not permanently saved or shared across browsers or devices.

## Tests

Run: `python -m unittest -v test_prompts test_academy test_knowledge_base`.

Never commit a real API key, Hugging Face token, OAuth client secret, cookie secret or local secrets file.
