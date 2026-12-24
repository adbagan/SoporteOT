@echo off
rem Prueba, guarda y sube los cambios; Netlify publica solo al recibirlos.
chcp 65001 >nul
cd /d "%~dp0"

echo Ejecutando las pruebas...
node --test pruebas.js netlify.test.js
if errorlevel 1 goto fallo_pruebas

git add -A
git diff --cached --quiet
if not errorlevel 1 goto subir

set "MENSAJE=Cambios en SoporteOT"
set /p "MENSAJE=Describe el cambio y pulsa Enter: "
git -c user.name=SoporteOT -c user.email=soporteot@localhost commit -q -m "%MENSAJE%"
if errorlevel 1 goto fallo_git

:subir
git push origin main
if errorlevel 1 goto fallo_git
echo.
echo LISTO. En un par de minutos se actualiza https://soporteot.netlify.app
goto fin

:fallo_pruebas
echo.
echo NO SE SUBIO NADA: fallo una prueba. Revisa el detalle de arriba.
goto fin

:fallo_git
echo.
echo NO SE PUDO SUBIR: revisa el mensaje de git de arriba.

:fin
if not defined SIN_PAUSA pause
