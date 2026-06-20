@echo off
REM Run a smoke test: create venv, install deps, create image+claim, run pipeline

REM Ensure python is on PATH
python -V 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo Python not found on PATH. Please install Python 3.11 and retry.
    pause
    exit /b 1
)

REM Create virtual environment
python -m venv .venv
if EXIST .venv\Scripts\activate.bat (
    call .venv\Scripts\activate.bat
) else (
    echo Failed to create or find virtualenv activation script.
)

REM Upgrade pip and install requirements
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

REM Create synthetic test data
python smoke_setup.py

REM Run pipeline
python -m code.main --claims claims.csv

REM Show outputs
if exist output.csv (
    echo ==== output.csv ====
    type output.csv
) else (
    echo output.csv not found.
)

if exist logs\log.txt (
    echo ==== logs\log.txt ====
    type logs\log.txt
) else (
    echo logs\log.txt not found.
)

pause
