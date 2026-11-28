@echo off
rem Dedicated workbench Edge; use an existing interpreter via WB_PYTHON or PATH.
if defined WB_PYTHON (set "PY=%WB_PYTHON%") else (set "PY=python")
"%PY%" -X utf8 "%~dp0start_workbench.py" %*
exit /b %errorlevel%
