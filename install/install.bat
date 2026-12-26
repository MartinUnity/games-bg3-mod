@echo off
setlocal
rem Install Chaos Reinforcements on Windows:
rem copy the variant pak sitting next to this script into the BG3 Mods folder.
rem Usage: install.bat [core|extended]
rem   No argument: installs the pak next to this script (exactly one must be
rem   present). If BOTH variant paks are present, pass core or extended.
rem Installs under the pak's own name and removes the OTHER variant's pak from
rem Mods if present (both variants share one mod UUID - never install both).

if not defined LOCALAPPDATA (
    echo LOCALAPPDATA is not set.
    pause
    exit /b 1
)

set "HERE=%~dp0"
set "VARIANT=%~1"

if "%VARIANT%"=="" (
    if exist "%HERE%ChaosReinforcements-Extended.pak" (
        if exist "%HERE%ChaosReinforcements.pak" (
            echo Both variant paks are next to this script - pass core or extended:
            echo   install.bat core      ^(ChaosReinforcements.pak^)
            echo   install.bat extended  ^(ChaosReinforcements-Extended.pak^)
            pause
            exit /b 2
        )
        set "VARIANT=extended"
    ) else (
        set "VARIANT=core"
    )
)

if "%VARIANT%"=="extended" (
    set "PAK_NAME=ChaosReinforcements-Extended.pak"
    set "OTHER=ChaosReinforcements.pak"
) else if "%VARIANT%"=="core" (
    set "PAK_NAME=ChaosReinforcements.pak"
    set "OTHER=ChaosReinforcements-Extended.pak"
) else (
    echo usage: install.bat [core^|extended]
    pause
    exit /b 2
)

set "PAK=%HERE%%PAK_NAME%"
set "MODS=%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Mods"

if not exist "%PAK%" (
    echo Could not find "%PAK%".
    pause
    exit /b 1
)

if not exist "%MODS%" mkdir "%MODS%"

rem Both variants share one mod UUID - never have both installed at once.
if exist "%MODS%\%OTHER%" (
    del "%MODS%\%OTHER%"
    echo Removed the other variant from Mods: %OTHER% (same mod UUID - one at a time).
)
copy /y "%PAK%" "%MODS%\%PAK_NAME%" >nul
if errorlevel 1 (
    echo Could not copy the pak to "%MODS%".
    pause
    exit /b 1
)

echo.
echo %PAK_NAME% (%VARIANT%) copied to:
echo   %MODS%
echo.
echo Start BG3 and enable "Chaos Reinforcements" in the Mods menu.
echo Fully restart BG3 after installing or updating.
echo Only one variant at a time - re-run the other variant's installer to swap.
pause
