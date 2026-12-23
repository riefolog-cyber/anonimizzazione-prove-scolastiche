@echo off
setlocal
cd /d "%~dp0"
title Pubblica su GitHub (test + commit + push)

where git >nul 2>nul
if errorlevel 1 goto senza_git
where python >nul 2>nul
if errorlevel 1 goto senza_python

echo Esecuzione dei test...
python -m unittest test_prototipo test_gui
if errorlevel 1 goto test_falliti

echo.
echo Salvataggio e pubblicazione...
for /f "usebackq delims=" %%v in (`python -c "import comuni; print(comuni.VERSIONE)"`) do set "VERSIONE=%%v"
if not defined VERSIONE goto versione_non_letta
git add -A
git commit -m "Versione %VERSIONE%"
git tag "v%VERSIONE%"
git push
git push --tags
echo.
echo Pubblicazione completata: controlla il repository su GitHub.
echo.
pause
exit /b 0

:senza_git
echo.
echo Git non trovato nel PATH. Installa Git for Windows e riprova.
echo.
pause
exit /b 1

:senza_python
echo.
echo Python non trovato nel PATH.
echo.
pause
exit /b 1

:versione_non_letta
echo.
echo Versione non letta da comuni.py: pubblicazione annullata.
echo.
pause
exit /b 1

:test_falliti
echo.
echo Alcuni test NON sono passati: pubblicazione annullata, leggi i messaggi sopra.
echo.
pause
exit /b 1
