@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

rem --- Python'u bul: once py, sonra python, sonra python3
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY ( where python >nul 2>nul && set "PY=python" )
if not defined PY ( where python3 >nul 2>nul && set "PY=python3" )
if not defined PY (
  echo.
  echo [HATA] Python bulunamadi.
  echo python.org/downloads adresinden Python'u kur ve kurulumda
  echo "Add python.exe to PATH" kutusunu isaretle. Sonra bu dosyayi tekrar calistir.
  echo.
  pause
  exit /b 1
)

echo Portfoy Panelim - veriler guncelleniyor (1-2 dakika surebilir)...
%PY% "%~dp0veri_guncelle.py"
if errorlevel 1 (
  echo.
  echo [HATA] Guncelleme basarisiz. Ayrintilar: guncelle_log.txt
  echo Bu dosyanin son satirlarini Claude'a gonderebilirsin.
  echo.
  pause
  exit /b 1
)
start "" "%~dp0index.html"
endlocal
