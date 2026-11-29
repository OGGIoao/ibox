@echo off
setlocal
set "IBOX_CODEX_PREVIEW=%~dp0..\..\build\codex-trace-preview\demo"
if exist "%IBOX_CODEX_PREVIEW%\events" (
  python "%~dp0trace.py" view --records "%IBOX_CODEX_PREVIEW%"
) else (
  python "%~dp0trace.py" demo --records "%IBOX_CODEX_PREVIEW%"
)
if errorlevel 1 pause
endlocal
