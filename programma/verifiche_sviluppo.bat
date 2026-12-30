@echo off
setlocal EnableExtensions EnableDelayedExpansion
set "PYTHONDONTWRITEBYTECODE=1"
cd /d "%~dp0"
title Verifiche di sviluppo (strumenti, test, ruff)

rem Interprete: verifica che funzioni davvero (l'alias di Microsoft Store "python"
rem esiste ma non esegue Python).
set "PY="
python --version >nul 2>nul
if not errorlevel 1 set "PY=python"
if defined PY goto strumenti
py -3 --version >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY goto senza_python

:strumenti
%PY% -c "import importlib.util as u, sys; mancanti=[n for n,m in (('ruff','ruff'),('cryptography','cryptography'),('Pillow','PIL')) if not u.find_spec(m)]; print('Strumenti di sviluppo mancanti:', ', '.join(mancanti) if mancanti else 'nessuno'); sys.exit(1 if mancanti else 0)"
if not errorlevel 1 goto esegui
echo.
set /p "SCELTA=Installare ora gli strumenti mancanti con 'pip install -r requirements-dev.txt'? [S/N] "
if /i not "!SCELTA!"=="S" goto avviso
%PY% -m pip install -r requirements-dev.txt
if errorlevel 1 goto pip_fallito

:esegui
echo.
echo == Test automatici ==
%PY% -m unittest test_prototipo test_gui
if errorlevel 1 goto falliti
echo.
echo == Analisi statica (ruff, configurazione in pyproject.toml) ==
%PY% -m ruff check --no-cache .
if errorlevel 1 goto falliti
echo.
echo == Smoke test della finestra reale (la finestra compare per circa un secondo) ==
%PY% -m unittest test_smoke_gui -v
if errorlevel 1 goto falliti
echo.
echo Verifiche completate: test, analisi statica e smoke test superati.
echo.
pause
exit /b 0

:avviso
echo Proseguo con gli strumenti disponibili: alcuni test potrebbero essere saltati.
goto esegui

:senza_python
echo Python non trovato nel PATH.
echo.
pause
exit /b 1

:pip_fallito
echo Installazione non riuscita: controlla la connessione e riprova.
echo.
pause
exit /b 1

:falliti
echo.
echo Alcune verifiche NON sono passate: leggi i messaggi sopra.
echo.
pause
exit /b 1
