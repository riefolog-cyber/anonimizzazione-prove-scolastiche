@echo off
setlocal
cd /d "%~dp0"
title Anonimizzatore prove - uso facile

rem Tesseract (OCR immagini): aggiunto al PATH anche se non configurato in Windows
if exist "C:\Program Files\Tesseract-OCR\tesseract.exe" set "PATH=C:\Program Files\Tesseract-OCR;%PATH%"

rem Poppler (PDF con testo o scansionati), se installato in queste cartelle
for /d %%D in ("C:\Program Files\poppler*" "C:\tools\poppler*" "%~dp0poppler*") do (
    if exist "%%D\Library\bin\pdftotext.exe" set "PATH=%%D\Library\bin;%PATH%"
)

where python >nul 2>nul
if errorlevel 1 goto senza_python
goto avvia

:senza_python
echo.
echo Python non trovato. Installa Python 3 da https://www.python.org
echo e spunta "Add to PATH" durante l'installazione, poi riprova.
echo.
pause
exit /b 1

:avvia
python gui_lotto.py
if errorlevel 1 goto errore
exit /b 0

:errore
echo.
echo La finestra si e' chiusa con un errore: riporta il messaggio qui sopra.
echo.
pause
exit /b 1
