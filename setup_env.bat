@echo off
echo === Puzzle Game Setup ===
echo.

echo [1/3] Creating virtual environment...
python -m venv venv
if errorlevel 1 (
    echo ERROR: Failed to create venv. Is Python installed?
    pause & exit /b 1
)

echo [2/3] Installing dependencies...
call venv\Scripts\activate
python -m pip install --upgrade pip --quiet
pip install pygame-ce Pillow
if errorlevel 1 (
    echo ERROR: Install failed.
    pause & exit /b 1
)

echo [3/3] Checking imports...
python -c "import pygame; from PIL import Image; print('pygame-ce', pygame.__version__, '+ Pillow OK')"
if errorlevel 1 (
    echo ERROR: Import check failed.
    pause & exit /b 1
)

echo.
echo Setup complete!  Run:  run.bat
pause
