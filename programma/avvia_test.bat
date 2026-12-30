@echo off
setlocal EnableExtensions EnableDelayedExpansion
set "PYTHONDONTWRITEBYTECODE=1"
cd /d "%~dp0"
title Test del prototipo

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
rem Stato degli strumenti opzionali: serve a capire gli eventuali test saltati.
%PY% -c "import importlib.util as u; print('Strumenti opzionali -> cryptography:', 'presente' if u.find_spec('cryptography') else 'assente', '| Pillow:', 'presente' if u.find_spec('PIL') else 'assente', '| ruff:', 'presente' if u.find_spec('ruff') else 'assente')"
echo.
%PY% -m unittest test_prototipo test_gui -v
if errorlevel 1 goto falliti
echo.
echo Tutti i test sono passati.
echo Se qualche test risulta "skipped", installa gli strumenti con:
echo    python -m pip install -r requirements-dev.txt
echo.
rem Analisi statica: solo se ruff e' installato (nessuna dipendenza obbligatoria).
%PY% -c "import importlib.util as u; raise SystemExit(0 if u.find_spec('ruff') else 1)"
if errorlevel 1 goto ruff_assente
echo == Analisi statica (ruff, configurazione in pyproject.toml) ==
%PY% -m ruff check --no-cache .
if errorlevel 1 goto falliti
goto dopo_verifiche

:ruff_assente
echo ruff non installato: analisi statica saltata.
echo Per installarlo: python -m pip install -r requirements-dev.txt

:dopo_verifiche
echo.
echo Per test, analisi statica e installazione guidata: verifiche_sviluppo.bat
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
