@echo off
setlocal
cd /d "%~dp0"
title Storm Notebook
if exist ".\program\portable.flag" cd /d ".\program"
if exist ".\runtime\python.exe" (
    ".\runtime\python.exe" -E -B -X utf8 app.py
) else (
    where.exe py.exe >nul 2>nul
    if errorlevel 1 (
        python.exe -E -B -X utf8 app.py
    ) else (
        py -3.13 -E -B -X utf8 app.py
    )
)
if errorlevel 1 pause
