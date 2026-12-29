@echo off
setlocal EnableExtensions EnableDelayedExpansion
set "PYTHONDONTWRITEBYTECODE=1"
rem I file del programma (codice, dati demo, guide) stanno nella cartella "programma"
rem accanto a questo .bat: si entra li' per avviare la finestra.
cd /d "%~dp0programma"
title Anonimizzatore prove - uso facile

rem Tesseract (OCR immagini): aggiunto al PATH anche se non configurato in Windows
if exist "C:\Program Files\Tesseract-OCR\tesseract.exe" set "PATH=C:\Program Files\Tesseract-OCR;!PATH!"

rem Poppler (PDF con testo o scansionati), se installato in queste cartelle
for /d %%D in ("C:\Program Files\poppler*" "C:\tools\poppler*" "%~dp0poppler*" "%~dp0..\poppler*") do (
    if exist "%%D\Library\bin\pdftotext.exe" set "PATH=%%D\Library\bin;!PATH!"
)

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
%PY% gui_lotto.py
if errorlevel 1 goto errore
exit /b 0

:errore
echo.
echo La finestra si e' chiusa con un errore: riporta il messaggio qui sopra.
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
