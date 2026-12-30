@echo off
setlocal EnableExtensions EnableDelayedExpansion
set "PYTHONDONTWRITEBYTECODE=1"
cd /d "%~dp0"
title Copia di sicurezza del progetto (zip)

rem Interprete: verifica che funzioni davvero (l'alias di Microsoft Store "python"
rem esiste ma non esegue Python).
set "PY="
python --version >nul 2>nul
if not errorlevel 1 set "PY=python"
if defined PY goto avvia
py -3 --version >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY goto senza_python

:avvia
%PY% crea_archivio.py
if errorlevel 1 goto errore
echo.
echo Lo zip e' nella cartella "archivi": copialo dove vuoi come copia di sicurezza.
echo.
pause
exit /b 0

:errore
echo.
echo Creazione non riuscita: leggi il messaggio sopra.
echo.
pause
exit /b 1

:senza_python
echo.
echo Python non trovato. Installa Python 3 da https://www.python.org
echo e spunta "Add to PATH" durante l'installazione, poi riprova.
echo.
pause
exit /b 1
