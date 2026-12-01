@echo off
rem Envoltorio de arrancar.ps1: le pasa los argumentos tal cual (el modo
rem --fresh/--resume lo decide el ps1, aqui no se anade nada) y propaga el
rem codigo de salida.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0arrancar.ps1" %*
exit /b %ERRORLEVEL%
