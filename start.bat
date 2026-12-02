@echo off
setlocal
set ROOT_DIR=%~dp0

if not exist "%ROOT_DIR%backend\.env" copy "%ROOT_DIR%backend\.env.example" "%ROOT_DIR%backend\.env"
if not exist "%ROOT_DIR%frontend\.env" copy "%ROOT_DIR%frontend\.env.example" "%ROOT_DIR%frontend\.env"

if not exist "%ROOT_DIR%backend\.venv" (
  echo Creating Python virtual environment...
  python -m venv "%ROOT_DIR%backend\.venv"
  "%ROOT_DIR%backend\.venv\Scripts\pip.exe" install -r "%ROOT_DIR%backend\requirements.txt"
)

if not exist "%ROOT_DIR%frontend\node_modules" (
  echo Installing frontend dependencies...
  pushd "%ROOT_DIR%frontend"
  call npm install
  popd
)

echo Starting GitPulse Backend (http://127.0.0.1:8000)...
start "GitPulse Backend" cmd /k "cd /d "%ROOT_DIR%backend" && .venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload"

echo Starting GitPulse Frontend (http://127.0.0.1:5173)...
start "GitPulse Frontend" cmd /k "cd /d "%ROOT_DIR%frontend" && npm run dev"

echo GitPulse is starting! Open http://127.0.0.1:5173
