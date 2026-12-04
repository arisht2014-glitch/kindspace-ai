# KindSpace AI — Starter Project

A small Streamlit prototype for the SparkX Junior Generative AI Theme J2: Digital Safety & Emotional Wellbeing.

## Included features

- Check a message for possible cyberbullying, hurtful language, distress signals, and claims needing verification.
- Rewrite text in a kinder and more respectful way.
- Suggest a safe, non-escalating reply.
- Create a short digital-citizenship kindness story.
- No student accounts, chat database, or persistent conversation history.

## Free starter stack

- Python + Streamlit for the web application.
- Gemini Developer API via Google AI Studio for text generation (free tier subject to eligibility, quotas, availability, and terms).
- GitHub for source code.
- Streamlit Community Cloud for hosting.

## Files

- `app.py` — complete app code.
- `requirements.txt` — Python packages installed by Streamlit Cloud.
- `.gitignore` — prevents secret files from being committed.
- `.streamlit/secrets.toml.example` — safe template; rename to `secrets.toml` only for local use.

## Run locally (optional)

1. Install Python 3.10 or later.
2. Open a terminal in this project folder.
3. Run `python -m pip install -r requirements.txt`.
4. Make a copy of `.streamlit/secrets.toml.example` named `.streamlit/secrets.toml`.
5. Put your Gemini API key in that file.
6. Run `streamlit run app.py`.

## Deploy

1. Create a GitHub repository and upload `app.py`, `requirements.txt`, and `.gitignore`.
2. Do **not** upload `.streamlit/secrets.toml`; upload only the example file if you want.
3. Sign in to Streamlit Community Cloud with GitHub and create an app from the repository. Set the main file path to `app.py`.
4. In deployment's Advanced settings / Secrets, add:

   `GEMINI_API_KEY = "your_real_key_here"`

5. Deploy and open the generated `*.streamlit.app` URL.

## Safety and privacy limitations

This is a classroom demonstration prototype, not a production safeguarding system. It is not a therapist, emergency service, or reliable detector of all bullying, misinformation, or distress. Human judgement and adult support remain essential. Do not submit real student names, contact details, private conversations, images, or other sensitive information.

Google's Gemini API free tier currently states that submitted content may be used to improve Google products. Review the current terms and pricing before using the app with any real student information. `store=False` requests that the interaction not be stored as an Interaction resource, but this does not override provider terms or guarantee that no service logs exist.

The app's eight-request cap is per browser session only. It is not a security-grade rate limiter; do not publish this unrestricted demo for general public use.
