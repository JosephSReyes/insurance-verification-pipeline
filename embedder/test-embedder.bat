@echo off
REM Test Embedder Script
REM Processes PreParser output and runs test queries

echo =========================================
echo Embedder Test Script
echo =========================================
echo.

REM Define the input file path
set INPUT_FILE=C:\Path\To\PreParser\outputs\SAMPLE_PATIENT_BCBSTX_FB_2025-12-16_22-30-51\results.jsonl

echo Step 1: Processing PreParser output...
echo Input: %INPUT_FILE%
echo.

REM Run the embedder
python main.py --input "%INPUT_FILE%"

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: Embedder failed with exit code %ERRORLEVEL%
    echo.
    pause
    exit /b %ERRORLEVEL%
)

echo.
echo =========================================
echo Step 2: Running test queries...
echo =========================================
echo.

REM Run test queries
python test_queries.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: Test queries failed with exit code %ERRORLEVEL%
    echo.
    pause
    exit /b %ERRORLEVEL%
)

echo.
echo =========================================
echo Test complete!
echo =========================================
echo.
pause
