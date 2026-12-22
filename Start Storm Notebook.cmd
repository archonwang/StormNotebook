@echo off
setlocal
cd /d "%~dp0"
title Storm Notebook
if exist ".\program\portable.flag" cd /d ".\program"
set "entry=src\backend\launcher.py"
if exist ".\portable.flag" set "entry=launcher.py"
if exist ".\runtime\python.exe" (
    ".\runtime\python.exe" -E -B -X utf8 "%entry%"
) else (
    where.exe py.exe >nul 2>nul
    if errorlevel 1 (
        python.exe -E -B -X utf8 "%entry%"
    ) else (
        py -3.13 -E -B -X utf8 "%entry%"
    )
)
if errorlevel 1 pause
