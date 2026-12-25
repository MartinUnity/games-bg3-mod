@echo off
setlocal

if not defined LOCALAPPDATA (
    echo LOCALAPPDATA is not set.
    pause
    exit /b 1
)

set "PAK=%~dp0ChaosReinforcements.pak"
set "MODS=%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Mods"

if not exist "%PAK%" (
    echo Could not find "%PAK%".
    pause
    exit /b 1
)

if not exist "%MODS%" mkdir "%MODS%"
copy /y "%PAK%" "%MODS%\ChaosReinforcements.pak" >nul
if errorlevel 1 (
    echo Could not copy the pak to "%MODS%".
    pause
    exit /b 1
)

echo.
echo Chaos Reinforcements.pak copied to:
echo   %MODS%
echo.
echo Start BG3 and enable "Chaos Reinforcements" in the Mods menu.
echo Fully restart BG3 after installing or updating.
pause
