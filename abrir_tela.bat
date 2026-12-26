@echo off
cd /d "%~dp0"
start "" http://127.0.0.1:8821
uv run --group tela streamlit run tela/app.py
pause
