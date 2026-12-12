@echo off
cd /d "%~dp0"
echo Starting Aurelora AI locally...
echo Make sure the Ollama desktop app is running first.
python -m streamlit run app.py
if errorlevel 1 pause
