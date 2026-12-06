# KindSpace AI — Google Sign-in setup

KindSpace uses Streamlit's built-in OpenID Connect (OIDC) authentication. The app does not collect or store user passwords.

## 1. Create a Google OAuth client

1. Open the [Google Cloud Console](https://console.cloud.google.com/).
2. Select or create a Google Cloud project.
3. Configure the OAuth consent screen. During testing, add the Google accounts that should be allowed to sign in as test users.
4. Open **APIs & Services → Credentials → Create Credentials → OAuth client ID**.
5. Choose **Web application**.
6. Add the KindSpace app URL as an authorised JavaScript origin:
   `https://numberguessinggame-k54yvrmdximyeymanxav2o.streamlit.app`
7. Add this authorised redirect URI:
   `https://numberguessinggame-k54yvrmdximyeymanxav2o.streamlit.app/oauth2callback`
8. For local development, also add:
   `http://localhost:8501/oauth2callback`
9. Copy the generated OAuth client ID and client secret.

Google may require the OAuth consent screen to be published or the user to be included in the test-user list, depending on the app's publishing status.

## 2. Add authentication settings to Streamlit Cloud

In the Streamlit Community Cloud dashboard:

1. Open the KindSpace app.
2. Open **Settings → Secrets**.
3. Keep the existing Gemini key and add the OIDC configuration below.
4. Replace every placeholder with your own credentials. Never commit actual secrets to GitHub.

```toml
GEMINI_API_KEY = "your-existing-gemini-api-key"

[auth]
redirect_uri = "https://numberguessinggame-k54yvrmdximyeymanxav2o.streamlit.app/oauth2callback"
cookie_secret = "replace-with-a-long-random-secret"
client_id = "your-google-oauth-client-id"
client_secret = "your-google-oauth-client-secret"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

Generate a strong cookie secret locally with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Do not reuse the Gemini API key as the cookie secret.

After saving the secrets, allow the app to restart. Visitors should see **Continue with Google** before they can access KindSpace.

## 3. Local development

For local development, change only the redirect URI in your local `.streamlit/secrets.toml` to:

```toml
redirect_uri = "http://localhost:8501/oauth2callback"
```

Keep the same client ID, client secret, server metadata URL, and a strong cookie secret. Start the app with:

```bash
streamlit run app.py
```

## 4. Important account and data limitations

- Google OIDC authenticates identity. It does not by itself implement roles, school permissions, or account-based database storage.
- Chat conversations, learning progress, and SafeSpace analytics are still stored in the active Streamlit session only. Logging in does not yet make these records persistent or available on another device.
- The app displays the signed-in Google name/email and provides a logout button.
- Google sign-in does not make KindSpace a production safeguarding service. Keep the existing privacy and safety notices.
- For persistent personal history or school-wide aggregate reporting, add a database with per-user access controls and row-level security before storing student information.
