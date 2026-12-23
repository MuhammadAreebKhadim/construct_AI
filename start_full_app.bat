@echo off
echo.
echo ================================================================
echo   ConstructAI - Full Stack Application Startup
echo ================================================================
echo.

cd /d %~dp0

REM Check if model is downloaded
if not exist "backend\models\construction-site-safety-hazards\buildvision-hazards-v0.3.pt" (
    echo ⚠️  Model weights not found!
    echo Downloading model weights...
    cd backend
    call ..\..\.venv\Scripts\activate.bat
    python download_model_auto.py
    cd ..
)

echo.
echo Starting Backend Server...
echo ================================================================
start "ConstructAI Backend" cmd /k "cd backend && ..\.venv\Scripts\activate.bat && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"

timeout /t 5 /nobreak > nul

echo.
echo Starting Frontend Development Server...
echo ================================================================
start "ConstructAI Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo ================================================================
echo   ✅ ConstructAI Application Started!
echo ================================================================
echo.
echo   Backend API:  http://localhost:8000
echo   API Docs:     http://localhost:8000/docs
echo   Frontend:     http://localhost:5173
echo.
echo   Wait 10-15 seconds for both servers to fully start
echo   Then open: http://localhost:5173
echo.
echo   Press Ctrl+C in each window to stop servers
echo ================================================================
echo.

pause
