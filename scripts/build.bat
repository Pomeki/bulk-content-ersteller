@echo off
setlocal

REM Build Windows Executable with PyInstaller
if not exist dist mkdir dist

pyinstaller --noconsole --clean --name BulkContentErsteller ^
  --add-data ".env.example;." ^
  app/main.py

echo Build abgeschlossen. Artefakte in the dist/ und build/ Ordnern.
endlocal

