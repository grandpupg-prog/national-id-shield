@echo off
chcp 65001 >nul
echo Building National ID Shield EXE...
python -m pip install --upgrade pip
python -m pip install -r requirements-build.txt
python -c "from core import OcrEngine; OcrEngine()._ensure()"
python tools\restore_assets.py
python -m PyInstaller --noconfirm NationalIdShield.spec
echo.
echo Done: dist\NationalIdShield.exe
pause
