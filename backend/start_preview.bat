@echo off
echo.
echo ================================================================
echo   ConstructAI PPE Detection - Web Preview
echo ================================================================
echo.

cd /d %~dp0

echo Checking Python virtual environment...
if exist "..\..\.venv\Scripts\activate.bat" (
    call ..\.venv\Scripts\activate.bat
    echo Virtual environment activated!
) else (
    echo Warning: Virtual environment not found at .venv
    echo Using system Python...
)

echo.
echo Checking model weights...
if exist "models\construction-site-safety-hazards" (
    echo Model weights found! ✓
) else (
    echo Model weights NOT found!
    echo.
    echo Downloading model weights now...
    python download_model.py
    if errorlevel 1 (
        echo.
        echo ERROR: Failed to download model weights
        echo Please check your internet connection and try again.
        pause
        exit /b 1
    )
)

echo.
echo ================================================================
echo   Starting Web Preview Server...
echo ================================================================
echo.
echo   Open your browser and navigate to:
echo   http://localhost:8001
echo.
echo   Press Ctrl+C to stop the server
echo ================================================================
echo.

python preview_web.py

pause
