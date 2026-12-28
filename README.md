[English](README.md) | [Русский](README.ru.md)

# OverlayChat-Installer

Source code of the Windows setup & uninstall wizard for **[OverlayChat](https://github.com/serezanet2/OverlayChat)**, built with **PyQt6** and **PyQt-Fluent-Widgets**.

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6.svg)
![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB.svg)

---

## Features

- **Modern Fluent UI:** Frameless dark-themed wizard with page & progress bar animations (`PyQt-Fluent-Widgets`).
- **Bilingual Interface:** Built-in **Russian / English** language switcher.
- **Version & Build Status Detection:** Reads `version.txt` (`Version = "x.y.z"`) to automatically detect and display whether the bundled build is a **Release** (`x.y.0`) or a **Preview** (`x.y.1+`) with an appropriate notice.
- **GNU GPLv3 Step:** Displays the GPLv3 license terms before installation.
- **Shortcuts & Autostart:** Lets users pick the install folder (`%LOCALAPPDATA%\Programs\OverlayChat` by default) and optionally creates Desktop, Start Menu, and Windows Startup shortcuts via Windows COM (`IShellLinkW`).
- **Built-in Uninstaller:** Re-running the installer when `OverlayChat.exe` is already installed switches directly to uninstall mode, cleanly removing the files and shortcuts.

---

## Project Structure

```text
OverlayChat-Installer/
├── installer.py       # Setup & uninstall wizard
├── build.bat          # Build script (bundles OverlayChat.exe + version.txt + icon.ico)
├── icon.ico           # Installer icon
├── requirements.txt   # Python dependencies
├── .gitignore
├── LICENSE            # GNU GPLv3 license
├── README.md
└── README.ru.md
```

---

## Running & Building

> Note: This repository contains source code only (no Releases). Prebuilt installers are published in **[serezanet2/OverlayChat/releases](https://github.com/serezanet2/OverlayChat/releases)**.

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run from Source

```bash
python installer.py
```

### Build `.exe` (PyInstaller)

Place `OverlayChat.exe` and `version.txt` (`Version = "1.0.0"`) next to `installer.py` (or use `build.bat` together with `src/` from the main repository):

```bash
pip install pyinstaller
python -m PyInstaller --noconsole --onefile --icon=icon.ico --add-data "OverlayChat.exe;." --add-data "version.txt;." --add-data "icon.ico;." --name=OverlayChat-Installer installer.py
```

---

## License

This project is licensed under the **GNU General Public License v3.0 (GPLv3)** — see the [LICENSE](LICENSE) file for details.
