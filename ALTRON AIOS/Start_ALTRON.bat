@echo off
title ALTRON System Terminal
color 0b

echo ==================================================
echo             SYSTEM BOOT: ALTRON ENGINE
echo ==================================================
echo.
echo Initializing core systems...

:: This line runs your main Python file
py main.py

:: If the app crashes, this stops the window from instantly closing so you can read the error
pause