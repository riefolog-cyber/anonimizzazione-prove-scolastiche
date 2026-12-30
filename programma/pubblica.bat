@echo off
setlocal
set "PYTHONDONTWRITEBYTECODE=1"
cd /d "%~dp0"
title Pubblica su GitHub (test + commit + push)

where git >nul 2>nul
if errorlevel 1 goto senza_git

rem Interprete: verifica che funzioni davvero (l'alias di Microsoft Store "python"
rem esiste ma non esegue Python).
set "PY="
python --version >nul 2>nul
if not errorlevel 1 set "PY=python"
if defined PY goto python_ok
py -3 --version >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY goto senza_python

:python_ok
echo Esecuzione dei test...
%PY% -m unittest test_prototipo test_gui
if errorlevel 1 goto test_falliti

echo.
echo Copia di sicurezza zip del progetto (cartella archivi)...
set "ARCHIVIO="
for /f "usebackq delims=" %%a in (`%PY% crea_archivio.py --percorso`) do set "ARCHIVIO=%%a"
if not defined ARCHIVIO goto archivio_fallito

echo.
echo Salvataggio e pubblicazione...
for /f "usebackq delims=" %%v in (`%PY% -c "import comuni; print(comuni.VERSIONE)"`) do set "VERSIONE=%%v"
if not defined VERSIONE goto versione_non_letta
git add -A
rem Se non c'e' nulla di nuovo (es. modifiche gia' committate) il commit si salta:
rem il controllo serve a non fermare la pubblicazione di un albero gia' pulito.
git diff --cached --quiet
if not errorlevel 1 goto nessuna_modifica
git commit -m "Versione %VERSIONE%"
if errorlevel 1 goto commit_fallito
goto tag
:nessuna_modifica
echo Nessuna modifica da salvare: commit saltato.
:tag
rem Il tag si crea solo se manca: ripetere la pubblicazione non deve fallire.
git rev-parse -q --verify "refs/tags/v%VERSIONE%" >nul 2>nul
if not errorlevel 1 goto tag_presente
git tag "v%VERSIONE%"
if errorlevel 1 goto tag_fallito
goto spingi
:tag_presente
echo Tag v%VERSIONE% gia' presente: non lo ricreo.
:spingi
git push
if errorlevel 1 goto push_fallito
git push --tags
if errorlevel 1 goto push_fallito
echo.
echo Pubblicazione completata.
echo   Versione: v%VERSIONE%
echo   Tag:      v%VERSIONE%
echo   Copia di sicurezza: %ARCHIVIO%
echo.
echo Controlla il repository su GitHub.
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

:archivio_fallito
echo.
echo Creazione dell'archivio non riuscita: pubblicazione annullata.
echo.
pause
exit /b 1

:commit_fallito
echo.
echo Commit non riuscito: pubblicazione annullata.
echo.
pause
exit /b 1

:tag_fallito
echo.
echo Creazione del tag non riuscita (tag gia' esistente?): pubblicazione annullata.
echo.
pause
exit /b 1

:push_fallito
echo.
echo Push non riuscito: controlla la connessione e riprova.
echo.
pause
exit /b 1
