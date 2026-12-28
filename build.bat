@echo off
cd /d "%~dp0"
python -c "import re, pathlib; m=re.search(r'^APP_VERSION\s*=\s*[\x22\x27]([^\x22\x27]+)[\x22\x27]', pathlib.Path('src/main.py').read_text('utf-8'), re.M); v=m.group(1) if m else '1.0.0'; pathlib.Path('version.txt').write_text(f'Version = \x22{v}\x22\n', 'utf-8')" || goto :end
python -m PyInstaller --noconsole --onefile --icon=icon.ico --add-data "icon.ico;." --paths=src --name=OverlayChat src/main.py || goto :end
python -m PyInstaller --noconsole --onefile --icon=icon.ico --add-data "dist/OverlayChat.exe;." --add-data "version.txt;." --add-data "icon.ico;." --name=OverlayChat-Installer installer.py
:end
pause