@echo off
setlocal
cd /d "%~dp0"
set "COURSE_ENV=.env"
if exist "data\env-path.txt" set /p COURSE_ENV=<"data\env-path.txt"
uv run --locked python -m pm_agent.classroom
if errorlevel 1 goto failure
start "" "%CD%\logs\Historie.html"
if not exist "%COURSE_ENV%" (
  echo KI-Zugang fehlt. Die Historie ist offline verfuegbar.
  goto failure
)
uv run --locked --env-file "%COURSE_ENV:\=/%" streamlit run app.py --server.address localhost --server.port 8518 --server.headless false
if errorlevel 1 goto failure
exit /b 0
:failure
pause
exit /b 1
