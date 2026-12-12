@echo off
setlocal
title HypeLens AI - One Click Launcher
cd /d "%~dp0"
echo ======================================
echo        HypeLens AI Launcher
echo ======================================
where py >nul 2>nul
if errorlevel 1 (echo Python launcher not found. Install Python 3.11 or 3.12 and retry.& pause & exit /b 1)
where npm >nul 2>nul
if errorlevel 1 (echo Node.js/npm not found. Install Node.js LTS and retry.& pause & exit /b 1)
if not exist "backend\.env" (
  copy "backend\.env.example" "backend\.env" >nul
  echo Created backend\.env. Edit it to set SECRET_KEY and TESSERACT_CMD if needed.
)
if not exist "backend\.venv\Scripts\python.exe" (
  echo Creating Python virtual environment...
  py -3 -m venv backend\.venv
  if errorlevel 1 (echo Failed creating venv.& pause & exit /b 1)
)
echo Installing or checking backend packages...
backend\.venv\Scripts\python.exe -m pip install --upgrade pip
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if errorlevel 1 (echo Backend dependency installation failed.& pause & exit /b 1)
if not exist "frontend\node_modules" (
  echo Installing frontend packages...
  pushd frontend
  call npm install
  if errorlevel 1 (popd & echo npm install failed.& pause & exit /b 1)
  popd
)
echo Building frontend assets...
pushd frontend
call npm run build
if errorlevel 1 (popd & echo Frontend build failed.& pause & exit /b 1)
popd
echo.
echo HypeLens AI is starting. Open Microsoft Edge at http://127.0.0.1:5000
echo Keep this window open while using the app.
backend\.venv\Scripts\python.exe backend\run.py
pause
