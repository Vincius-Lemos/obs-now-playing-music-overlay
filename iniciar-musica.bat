@echo off
cd /d "%~dp0"
python -c "import winsdk" 2>nul || python -m pip install winsdk
python music_bridge.py
pause
