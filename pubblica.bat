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
git add -A
git commit -m "Versione 0.33.0: restyling interfaccia, letture limitate, sicurezza XML/feedback e stati prove in blocco"
git tag v0.33.0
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

:test_falliti
echo.
echo Alcuni test NON sono passati: pubblicazione annullata, leggi i messaggi sopra.
echo.
pause
exit /b 1
