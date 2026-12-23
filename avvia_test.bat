@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
title Test del prototipo

set "PY=python"
where python >nul 2>nul
if not errorlevel 1 goto avvia
where py >nul 2>nul
if errorlevel 1 goto senza_python
set "PY=py -3"

:avvia
%PY% -m unittest test_prototipo test_gui -v
if errorlevel 1 goto falliti
echo.
echo Tutti i test sono passati.
echo.
pause
exit /b 0

:senza_python
echo Python non trovato nel PATH.
echo.
pause
exit /b 1

:falliti
echo.
echo Alcuni test NON sono passati: leggi i messaggi sopra.
echo.
pause
exit /b 1
