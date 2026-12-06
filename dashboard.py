import os
import re
import time
import urllib.request
import pandas as pd
import streamlit as st

st.set_page_config(page_title="App Sidecar Dashboard", layout="wide")

APP_URL = "https://numberguessinggame-k54yvrmdximyeymanxav2o.streamlit.app/"
LOG_FILE = "app.log"  # Point this to any log/CSV/SQLite file your app already outputs

st.title("External Telemetry & App Dashboard")

# --- 1. Live Health & Latency Check ---
def check_app_status(url):
    start = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            latency_ms = round((time.time() - start) * 1000, 1)
            return resp.status == 200, resp.status, latency_ms
    except Exception as e:
        return False, str(e), None

is_up, status_info, latency = check_app_status(APP_URL)

col1, col2, col3 = st.columns(3)
col1.metric("App Status", "Online" if is_up else "Offline")
col2.metric("Response Latency", f"{latency} ms" if latency else "N/A")
col3.metric("HTTP / Error Info", str(status_info))

st.divider()

# --- 2. External Log / Data Reader (Zero Code Change) ---
st.subheader("External Activity & Logs")

if os.path.exists(LOG_FILE):
    with open(LOG_FILE, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    st.write(f"Total recorded log lines: **{len(lines)}**")

    # Example: extract numeric guesses or scores if present in logs
    numbers = [int(n) for line in lines for n in re.findall(r"\b\d+\b", line)]
    if numbers:
        df = pd.DataFrame({"Logged Values": numbers})
        st.line_chart(df)

    st.text_area("Recent Log Output", "".join(lines[-25:]), height=200)
else:
    st.info(
        f"No local `{LOG_FILE}` found. If your app writes to a CSV, JSON, or SQLite file, "
        "update `LOG_FILE` at the top of `dashboard.py` to visualize it automatically."
    )

st.divider()

# --- 3. Side-by-Side Live App View ---
st.subheader("Live App Preview")
st.components.v1.iframe(APP_URL, height=600, scrolling=True)
