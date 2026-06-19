@echo off
call venv\Scripts\activate 2>nul || (
    echo Virtual environment not found. Run setup_env.bat first.
    pause
    exit /b 1
)

if not exist assets\main\abstract1.png (
    echo Generating sample images...
    python create_assets.py
)

echo Starting Puzzle Game...
python main.py
